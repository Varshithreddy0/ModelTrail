import os
import pytest
from fastapi.testclient import TestClient
import pandas as pd
from backend.app.main import app
from backend.app.db.session import engine, Base
import backend.app.db.session
import backend.app.models.dataset

client = TestClient(app)

# Create a sample CSV for testing
TEST_CSV = "test_data.csv"
TEST_PARQUET = "test_data.parquet"

@pytest.fixture(scope="module", autouse=True)
def setup_test_data(tmp_path_factory):
    # Isolated MLflow SQLite tracking store for dataset tests
    db_file = tmp_path_factory.mktemp("mlflow_ds") / "datasets_mlflow.db"
    os.environ["MLFLOW_TRACKING_URI"] = f"sqlite:///{db_file.as_posix()}"

    # Setup test data
    df = pd.DataFrame({
        "id": [1, 2, 3, 4, 5, 5], # duplicate row 5
        "name": ["A", "B", "C", "D", "E", "E"],
        "age": [20, 25, 30, None, 40, 40],
        "constant_col": [1, 1, 1, 1, 1, 1],
        "target": [0, 1, 0, 1, 0, 0]
    })
    df.to_csv(TEST_CSV, index=False)
    df.to_parquet(TEST_PARQUET, index=False)

    # No create_all/drop_all to avoid dropping real dev database tables!
    yield

    # Teardown local test files
    if os.path.exists(TEST_CSV):
        os.remove(TEST_CSV)
    if os.path.exists(TEST_PARQUET):
        os.remove(TEST_PARQUET)

    db = next(backend.app.db.session.get_db())
    # Find test datasets by filename
    test_datasets = db.query(backend.app.models.dataset.Dataset).filter(
        backend.app.models.dataset.Dataset.original_filename.in_(["test_data.csv", "test_data.parquet"])
    ).all()

    if test_datasets:
        dataset_ids = [ds.id for ds in test_datasets]
        # Find experiments whose dataset_id belongs to those datasets
        from backend.app.models.experiment import Experiment
        test_experiments = db.query(Experiment).filter(
            Experiment.dataset_id.in_(dataset_ids)
        ).all()

        # Delete experiments first to respect foreign key constraint
        for exp in test_experiments:
            db.delete(exp)

        for ds in test_datasets:
            if os.path.exists(ds.storage_path):
                os.remove(ds.storage_path)
            db.delete(ds)

        db.commit()

def test_upload_csv():
    with open(TEST_CSV, "rb") as f:
        response = client.post("/api/datasets/", files={"file": ("test_data.csv", f, "text/csv")})
    assert response.status_code == 200
    data = response.json()
    assert data["original_filename"] == "test_data.csv"
    assert data["file_format"] == "csv"
    assert data["row_count"] == 6
    assert data["column_count"] == 5
    assert "target" in data["detected_columns"]

    # Save ID for other tests
    pytest.dataset_id = data["id"]

def test_upload_parquet():
    with open(TEST_PARQUET, "rb") as f:
        response = client.post("/api/datasets/", files={"file": ("test_data.parquet", f, "application/octet-stream")})
    assert response.status_code == 200
    assert response.json()["file_format"] == "parquet"

def test_upload_invalid_format():
    with open(TEST_CSV, "rb") as f:
        response = client.post("/api/datasets/", files={"file": ("test_data.txt", f, "text/plain")})
    assert response.status_code == 415

def test_get_dataset():
    response = client.get(f"/api/datasets/{pytest.dataset_id}")
    assert response.status_code == 200
    assert response.json()["id"] == pytest.dataset_id

def test_get_dataset_profile():
    response = client.get(f"/api/datasets/{pytest.dataset_id}/profile")
    assert response.status_code == 200
    data = response.json()["profile_data"]
    assert "age" in data
    assert data["age"]["null_count"] == 1

def test_get_dataset_quality():
    response = client.get(f"/api/datasets/{pytest.dataset_id}/quality")
    assert response.status_code == 200
    data = response.json()["quality_data"]
    assert data["duplicate_rows"] == 1
    assert "constant_col" in data["constant_columns"]

def test_analyze_dataset():
    response = client.post(
        f"/api/datasets/{pytest.dataset_id}/analyze",
        json={"target_column": "target"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["target_column"] == "target"

    # Leakage
    warnings = data["leakage_warnings"]["warnings"]
    assert isinstance(warnings, list)

    # Quality should contain class imbalance check now
    assert "class_imbalance" in data["quality_data"]

def test_train_dataset():
    response = client.post(
        f"/api/datasets/{pytest.dataset_id}/train",
        json={"target_column": "target"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "experiment_id" in data
    assert data["task_type"] == "classification"
    assert "Accuracy" in data["metrics"]

    # Save experiment id
    pytest.experiment_id = data["experiment_id"]

def test_pipeline_artifact():
    from backend.app.services.ml.artifacts import load_model_artifact
    from sklearn.pipeline import Pipeline
    import backend.app.db.session
    from backend.app.models.experiment import Experiment

    db = next(backend.app.db.session.get_db())
    exp = db.query(Experiment).filter(Experiment.id == pytest.experiment_id).first()

    assert exp is not None
    assert exp.status == "completed"
    assert exp.model_path is not None

    # Load artifact
    pipeline = load_model_artifact(exp.model_path)

    # Verify it is a sklearn Pipeline
    assert isinstance(pipeline, Pipeline)
    assert "preprocessor" in pipeline.named_steps
    assert "model" in pipeline.named_steps

    # Test predicting with a raw dataframe (including an unknown category)
    raw_df = pd.DataFrame({
        "id": [6],
        "name": ["UNKNOWN_CATEGORY"],
        "age": [50],
        "constant_col": [1]
    })

    # The pipeline should handle the unknown category without crashing and return a prediction
    pred = pipeline.predict(raw_df)
    assert len(pred) == 1

def test_mlflow_fault_isolation(monkeypatch):
    """
    Integration test proving MLflow fault isolation:
    Simulates MLflow failure during start_run or logging, and verifies:
    1. Training API call still succeeds with HTTP 200 OK.
    2. Local model artifact is still saved to disk.
    3. PostgreSQL experiment status becomes completed.
    4. Metrics remain stored in PostgreSQL.
    """
    from backend.app.services.experiments import mlflow_tracker
    import backend.app.db.session
    from backend.app.models.experiment import Experiment
    from backend.app.services.ml.artifacts import load_model_artifact

    # Simulate an MLflow failure
    def mock_failing_start_run(*args, **kwargs):
        raise RuntimeError("Simulated MLflow Server Connection Error")

    monkeypatch.setattr(mlflow_tracker, "start_run", mock_failing_start_run)

    response = client.post(
        f"/api/datasets/{pytest.dataset_id}/train",
        json={"target_column": "target"}
    )

    # 1. API still returns successful response
    assert response.status_code == 200
    res_data = response.json()
    assert "experiment_id" in res_data

    exp_id = res_data["experiment_id"]
    db = next(backend.app.db.session.get_db())
    exp = db.query(Experiment).filter(Experiment.id == exp_id).first()

    # 2. PostgreSQL experiment status becomes completed & metrics stored
    assert exp is not None
    assert exp.status == "completed"
    assert exp.metrics is not None
    assert "Accuracy" in exp.metrics
    assert exp.model_path is not None

    # 3. Local model artifact is still saved and readable
    loaded_pipeline = load_model_artifact(exp.model_path)
    assert loaded_pipeline is not None

def test_training_failure_cleans_up_artifact(monkeypatch):
    """
    Regression test ensuring that if database finalization fails after
    physical artifact creation, the physical .joblib file is deleted.
    """
    from backend.app.services.experiments import tracker
    import backend.app.db.session
    from backend.app.models.experiment import Experiment
    from backend.app.core.config import settings
    import os
    from pathlib import Path

    # 1. Create a dummy unrelated artifact to ensure we don't blindly delete things
    dummy_path = Path(settings.ROOT_DIR) / "data" / "models" / "dummy_unrelated.joblib"
    dummy_path.parent.mkdir(parents=True, exist_ok=True)
    with open(dummy_path, "wb") as f:
        f.write(b"dummy")

    assert dummy_path.exists()

    # 2. Mock tracker.complete_experiment to fail AFTER the artifact has been created
    def mock_failing_complete_experiment(db, experiment, metrics, model_path):
        # Verify the physical file was actually created by the training step before we raise
        actual_artifact = Path(settings.ROOT_DIR) / model_path
        assert actual_artifact.exists()

        # Save the path on the mock so we can assert it was deleted later
        mock_failing_complete_experiment.failed_model_path = model_path

        raise RuntimeError("Simulated Database Finalization Error")

    monkeypatch.setattr(tracker, "complete_experiment", mock_failing_complete_experiment)

    # 3. Call the train endpoint
    response = client.post(
        f"/api/datasets/{pytest.dataset_id}/train",
        json={"target_column": "target"}
    )

    # 4. Verify API returns 500 error
    assert response.status_code == 500
    assert "Simulated Database Finalization Error" in response.json()["detail"]

    # 5. Verify the generated model artifact was deleted
    failed_model_path = getattr(mock_failing_complete_experiment, "failed_model_path", None)
    assert failed_model_path is not None
    actual_failed_artifact = Path(settings.ROOT_DIR) / failed_model_path
    assert not actual_failed_artifact.exists()

    # 6. Verify the unrelated existing dummy artifact was NOT deleted
    assert dummy_path.exists()

    # 7. Verify the database experiment state is consistent (marked as failed)
    db = next(backend.app.db.session.get_db())
    exp = db.query(Experiment).filter(
        Experiment.dataset_id == pytest.dataset_id
    ).order_by(Experiment.created_at.desc()).first()

    assert exp is not None
    assert exp.status == "failed"
    assert "Simulated Database Finalization Error" in exp.error_message

    # Clean up dummy
    os.remove(dummy_path)

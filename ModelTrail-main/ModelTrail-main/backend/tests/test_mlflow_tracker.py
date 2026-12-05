import os
import pytest
import mlflow
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge

from backend.app.services.experiments import mlflow_tracker

@pytest.fixture(autouse=True)
def setup_tmp_sqlite_mlflow(tmp_path, monkeypatch):
    """
    Sets MLFLOW_TRACKING_URI to an isolated temporary SQLite database for test isolation.
    """
    db_file = tmp_path / "mlflow.db"
    tracking_uri = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("MLFLOW_TRACKING_URI", tracking_uri)

    yield tracking_uri

    # Ensure no active runs remain after test execution
    while mlflow.active_run():
        mlflow.end_run()

def test_mlflow_config_fallback(monkeypatch):
    """
    Verifies that get_tracking_uri falls back to sqlite:///mlflow.db when env variable is unset/empty.
    """
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    uri = mlflow_tracker.get_tracking_uri()
    assert uri == "sqlite:///mlflow.db"

def test_start_run_and_get_run_id(setup_tmp_sqlite_mlflow):
    run = mlflow_tracker.start_run(experiment_name="TestExperiment", run_name="test_run_01")
    assert run is not None
    run_id = mlflow_tracker.get_run_id(run)
    assert run_id is not None
    assert isinstance(run_id, str)
    assert len(run_id) > 0
    mlflow_tracker.end_run(status="FINISHED")
    assert mlflow.active_run() is None

def test_log_parameters_metrics_tags(setup_tmp_sqlite_mlflow):
    run = mlflow_tracker.start_run(experiment_name="TestExperiment", run_name="test_run_02")
    run_id = run.info.run_id

    params = {
        "model": "RandomForest",
        "n_estimators": 100,
        "task_type": "regression"
    }
    metrics = {
        "MSE": 21.04,
        "RMSE": 4.58,
        "R2": 0.43
    }
    tags = {
        "project": "ModelTrail",
        "dataset_id": "test-uuid-123"
    }

    mlflow_tracker.log_parameters(params)
    mlflow_tracker.log_metrics(metrics)
    mlflow_tracker.set_tags(tags)
    mlflow_tracker.end_run(status="FINISHED")

    client = mlflow.tracking.MlflowClient()
    fetched_run = client.get_run(run_id)

    assert fetched_run.data.params["model"] == "RandomForest"
    assert fetched_run.data.params["n_estimators"] == "100"
    assert fetched_run.data.metrics["MSE"] == pytest.approx(21.04, abs=1e-2)
    assert fetched_run.data.metrics["RMSE"] == pytest.approx(4.58, abs=1e-2)
    assert fetched_run.data.tags["project"] == "ModelTrail"
    assert fetched_run.data.tags["dataset_id"] == "test-uuid-123"

def test_log_model(setup_tmp_sqlite_mlflow):
    run = mlflow_tracker.start_run(experiment_name="TestExperiment", run_name="test_model_run")

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("regressor", Ridge())
    ])
    pipeline.fit([[1.0], [2.0], [3.0]], [10.0, 20.0, 30.0])

    model_info = mlflow_tracker.log_model(pipeline, artifact_path="model")
    assert model_info is not None
    mlflow_tracker.end_run(status="FINISHED")

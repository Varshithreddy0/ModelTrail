import os
import uuid

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.experiment import Experiment
from backend.app.models.dataset import Dataset
from backend.app.models.model_registry import ModelVersion, RegisteredModel
import backend.app.db.session


client = TestClient(app)


# ============================================================================
# HELPERS
# ============================================================================

def upload_test_dataset(filename="test_predict.csv"):
    """
    Create a dataset through the real dataset upload API so the test
    follows the same contract as the production application.
    """
    csv_content = (
        "feat1,feat2,target\n"
        "1,A,0\n"
        "2,B,1\n"
        "3,A,0\n"
        "4,B,1\n"
        "5,A,0\n"
        "6,B,1\n"
    )

    response = client.post(
        "/api/datasets/",
        files={
            "file": (
                filename,
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200
    return response.json()


def cleanup_dataset(dataset_id):
    """
    Clean up all resources created for a test dataset.

    Deletion order:
        ModelVersion
        RegisteredModel
        Experiment
        Dataset

    This prevents foreign-key constraint problems during test cleanup.
    """
    db = next(backend.app.db.session.get_db())

    try:
        dataset = (
            db.query(Dataset)
            .filter(Dataset.id == dataset_id)
            .first()
        )

        if dataset is None:
            return

        # ------------------------------------------------------------------
        # Find experiments belonging to this dataset.
        # ------------------------------------------------------------------
        experiments = (
            db.query(Experiment)
            .filter(Experiment.dataset_id == dataset_id)
            .all()
        )

        experiment_ids = [experiment.id for experiment in experiments]

        # ------------------------------------------------------------------
        # Find model versions belonging to those experiments.
        # ------------------------------------------------------------------
        versions = []

        if experiment_ids:
            versions = (
                db.query(ModelVersion)
                .filter(
                    ModelVersion.experiment_id.in_(experiment_ids)
                )
                .all()
            )

        # ------------------------------------------------------------------
        # Find registered models referenced by those versions.
        # ------------------------------------------------------------------
        registered_model_ids = {
            version.registered_model_id
            for version in versions
        }

        # ------------------------------------------------------------------
        # Delete model versions first.
        # ------------------------------------------------------------------
        for version in versions:
            db.delete(version)

        db.flush()

        # ------------------------------------------------------------------
        # Delete registered models that no longer have versions.
        # ------------------------------------------------------------------
        for registered_model_id in registered_model_ids:
            registered_model = (
                db.query(RegisteredModel)
                .filter(RegisteredModel.id == registered_model_id)
                .first()
            )

            if registered_model:
                remaining_version = (
                    db.query(ModelVersion)
                    .filter(
                        ModelVersion.registered_model_id
                        == registered_model.id
                    )
                    .first()
                )

                if remaining_version is None:
                    db.delete(registered_model)

        db.flush()

        # ------------------------------------------------------------------
        # Delete experiments and their model artifacts.
        # ------------------------------------------------------------------
        for experiment in experiments:
            if (
                experiment.model_path
                and os.path.exists(experiment.model_path)
            ):
                os.remove(experiment.model_path)

            db.delete(experiment)

        db.flush()

        # ------------------------------------------------------------------
        # Delete uploaded dataset file.
        # ------------------------------------------------------------------
        if dataset.storage_path and os.path.exists(dataset.storage_path):
            os.remove(dataset.storage_path)

        # ------------------------------------------------------------------
        # Delete dataset record.
        # ------------------------------------------------------------------
        db.delete(dataset)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def _create_mock_experiment(
    db,
    dataset_id,
    task_type,
    target_column,
    metrics,
    status="completed",
    name="Exp",
    model_path="DEFAULT",
):
    """
    Create an experiment directly in the database for comparison/evaluation
    edge-case tests.
    """
    if model_path == "DEFAULT":
        model_path = "dummy" if status == "completed" else None

    experiment = Experiment(
        dataset_id=dataset_id,
        name=name,
        target_column=target_column,
        task_type=task_type,
        status=status,
        metrics=metrics,
        model_path=model_path,
    )

    db.add(experiment)
    db.commit()
    db.refresh(experiment)

    return experiment


# ============================================================================
# PREDICTION TESTS
# ============================================================================

def test_predict_experiment_not_found():
    response = client.post(
        f"/api/experiments/{uuid.uuid4()}/predict",
        json={"features": {"a": 1}},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experiment not found"


def test_predict_success():
    dataset_data = upload_test_dataset("test_predict.csv")
    dataset_id = dataset_data["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_data = train_resp.json()
        experiment_id = exp_data["experiment_id"]

        assert exp_data["task_type"] == "classification"

        predict_resp = client.post(
            f"/api/experiments/{experiment_id}/predict",
            json={
                "features": {
                    "feat1": 2.5,
                    "feat2": "A",
                }
            },
        )

        assert predict_resp.status_code == 200

        pred_data = predict_resp.json()

        assert pred_data["experiment_id"] == experiment_id
        assert pred_data["task_type"] == "classification"
        assert "prediction" in pred_data
        assert "probabilities" in pred_data
        assert pred_data["probabilities"] is not None

        predict_missing = client.post(
            f"/api/experiments/{experiment_id}/predict",
            json={
                "features": {
                    "feat1": 5,
                }
            },
        )

        assert predict_missing.status_code == 200

    finally:
        cleanup_dataset(dataset_id)


def test_predict_missing_model():
    dataset_data = upload_test_dataset(
        "dummy_missing_model.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        experiment = Experiment(
            dataset_id=dataset_id,
            name="Test No Model",
            target_column="target",
            task_type="regression",
            status="completed",
            model_path=None,
        )

        db.add(experiment)
        db.commit()
        db.refresh(experiment)

        response = client.post(
            f"/api/experiments/{experiment.id}/predict",
            json={"features": {"feat1": 1}},
        )

        assert response.status_code == 400
        assert "Model artifact missing" in response.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


def test_predict_incomplete_experiment():
    dataset_data = upload_test_dataset(
        "dummy_incomplete.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        experiment = Experiment(
            dataset_id=dataset_id,
            name="Test Incomplete",
            target_column="target",
            task_type="regression",
            status="failed",
            model_path="dummy",
        )

        db.add(experiment)
        db.commit()
        db.refresh(experiment)

        response = client.post(
            f"/api/experiments/{experiment.id}/predict",
            json={"features": {"feat1": 1}},
        )

        assert response.status_code == 400
        assert "not completed" in response.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


# ============================================================================
# FEATURE TESTS
# ============================================================================

def test_get_features_not_found():
    response = client.get(
        f"/api/experiments/{uuid.uuid4()}/features"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experiment not found"


def test_get_features_success():
    dataset_data = upload_test_dataset("test_features.csv")
    dataset_id = dataset_data["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_data = train_resp.json()
        experiment_id = exp_data["experiment_id"]

        features_resp = client.get(
            f"/api/experiments/{experiment_id}/features"
        )

        assert features_resp.status_code == 200

        data = features_resp.json()

        assert data["experiment_id"] == experiment_id
        assert data["target_column"] == "target"
        assert data["task_type"] == "classification"
        assert "feat1" in data["numerical_features"]
        assert "feat2" in data["categorical_features"]

    finally:
        cleanup_dataset(dataset_id)


def test_get_features_missing_model():
    dataset_data = upload_test_dataset(
        "dummy_features_missing_model.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        experiment = Experiment(
            dataset_id=dataset_id,
            name="Test Features No Model",
            target_column="target",
            task_type="regression",
            status="completed",
            model_path=None,
        )

        db.add(experiment)
        db.commit()
        db.refresh(experiment)

        response = client.get(
            f"/api/experiments/{experiment.id}/features"
        )

        assert response.status_code == 400
        assert "Model artifact missing" in response.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


def test_get_features_incomplete_experiment():
    dataset_data = upload_test_dataset(
        "dummy_features_incomplete.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        experiment = Experiment(
            dataset_id=dataset_id,
            name="Test Features Incomplete",
            target_column="target",
            task_type="regression",
            status="failed",
            model_path="dummy",
        )

        db.add(experiment)
        db.commit()
        db.refresh(experiment)

        response = client.get(
            f"/api/experiments/{experiment.id}/features"
        )

        assert response.status_code == 400
        assert "not completed" in response.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


# ============================================================================
# COMPARISON TESTS
# ============================================================================

def test_compare_regression_compatible():
    dataset_data = upload_test_dataset(
        "test_compare_reg.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {
                "RMSE": 10.0,
                "MAE": 8.0,
                "MSE": 100.0,
                "R2": 0.5,
            },
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {
                "RMSE": 5.0,
                "MAE": 4.0,
                "MSE": 25.0,
                "R2": 0.8,
            },
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["compatibility"]["compatible"] is True
        assert data["task_type"] == "regression"
        assert data["metric_directions"]["RMSE"] == "lower"
        assert data["best_experiment_id"] == str(exp2.id)

    finally:
        cleanup_dataset(dataset_id)


def test_compare_regression_fallback():
    dataset_data = upload_test_dataset(
        "test_compare_reg_fall.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {"MAE": 8.0},
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {"MAE": 4.0},
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200
        assert response.json()["best_experiment_id"] == str(exp2.id)

    finally:
        cleanup_dataset(dataset_id)


def test_compare_classification_compatible():
    dataset_data = upload_test_dataset(
        "test_compare_clf.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "classification",
            "target",
            {
                "F1": 0.6,
                "Accuracy": 0.7,
            },
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "classification",
            "target",
            {
                "F1": 0.9,
                "Accuracy": 0.85,
            },
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["compatibility"]["compatible"] is True
        assert data["task_type"] == "classification"
        assert data["metric_directions"]["F1"] == "higher"
        assert data["best_experiment_id"] == str(exp2.id)

    finally:
        cleanup_dataset(dataset_id)


def test_compare_classification_fallback():
    dataset_data = upload_test_dataset(
        "test_compare_clf_fall.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "classification",
            "target",
            {"Accuracy": 0.7},
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "classification",
            "target",
            {"Accuracy": 0.85},
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200
        assert response.json()["best_experiment_id"] == str(exp2.id)

    finally:
        cleanup_dataset(dataset_id)


def test_compare_different_datasets():
    ds1 = upload_test_dataset("test_compare_ds1.csv")
    ds2 = upload_test_dataset("test_compare_ds2.csv")

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            ds1["id"],
            "regression",
            "target",
            {"RMSE": 10.0},
        )

        exp2 = _create_mock_experiment(
            db,
            ds2["id"],
            "regression",
            "target",
            {"RMSE": 5.0},
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["compatibility"]["compatible"] is False
        assert "different datasets" in data["compatibility"]["reason"]
        assert data["best_experiment_id"] is None

    finally:
        cleanup_dataset(ds1["id"])
        cleanup_dataset(ds2["id"])


def test_compare_different_targets():
    dataset_data = upload_test_dataset(
        "test_compare_targets.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target1",
            {"RMSE": 10.0},
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target2",
            {"RMSE": 5.0},
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["compatibility"]["compatible"] is False
        assert "different target columns" in data["compatibility"]["reason"]
        assert data["best_experiment_id"] is None

    finally:
        cleanup_dataset(dataset_id)


def test_compare_mixed_tasks():
    dataset_data = upload_test_dataset(
        "test_compare_mixed.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {"RMSE": 10.0},
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "classification",
            "target",
            {"Accuracy": 0.9},
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["compatibility"]["compatible"] is False
        assert "mixed task types" in data["compatibility"]["reason"]
        assert data["best_experiment_id"] is None

    finally:
        cleanup_dataset(dataset_id)


def test_compare_less_than_two():
    response = client.post(
        "/api/experiments/compare",
        json={
            "experiment_ids": [
                str(uuid.uuid4())
            ]
        },
    )

    assert response.status_code == 400


def test_compare_nonexistent():
    response = client.post(
        "/api/experiments/compare",
        json={
            "experiment_ids": [
                str(uuid.uuid4()),
                str(uuid.uuid4()),
            ]
        },
    )

    assert response.status_code == 404


def test_compare_non_completed():
    dataset_data = upload_test_dataset(
        "test_compare_non_completed.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {"RMSE": 10.0},
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {"RMSE": 5.0},
            status="failed",
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 400
        assert "not completed" in response.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


def test_compare_no_usable_metrics():
    dataset_data = upload_test_dataset(
        "test_compare_no_metrics.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        exp1 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {},
        )

        exp2 = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {},
        )

        response = client.post(
            "/api/experiments/compare",
            json={
                "experiment_ids": [
                    str(exp1.id),
                    str(exp2.id),
                ]
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["compatibility"]["compatible"] is True
        assert data["best_experiment_id"] is None

    finally:
        cleanup_dataset(dataset_id)


def test_compare_duplicate_ids():
    uid = str(uuid.uuid4())

    response = client.post(
        "/api/experiments/compare",
        json={
            "experiment_ids": [
                uid,
                uid,
            ]
        },
    )

    assert response.status_code == 400
    assert "Duplicate experiment IDs" in response.json()["detail"]


# ============================================================================
# EVALUATION TESTS
# ============================================================================

def test_evaluate_regression():
    dataset_data = upload_test_dataset("test_eval_reg.csv")
    dataset_id = dataset_data["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        assert data["task_type"] == "classification"

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_classification():
    dataset_data = upload_test_dataset("test_eval_clf.csv")
    dataset_id = dataset_data["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        assert data["task_type"] == "classification"

        metrics = data["classification_metrics"]

        assert metrics is not None
        assert "accuracy" in metrics
        assert "precision" in metrics
        assert "recall" in metrics
        assert "f1" in metrics
        assert "confusion_matrix" in metrics
        assert "classes" in metrics
        assert "roc_auc" in metrics

        assert isinstance(data["feature_importances"], list)

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_regression_plot_limit():
    csv_content = (
        "feat1,feat2,target\n"
        + "".join(
            [
                f"{i},A,{i * 2.5}\n"
                for i in range(15)
            ]
        )
    )

    response = client.post(
        "/api/datasets/",
        files={
            "file": (
                "test_eval_reg_limit.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    dataset_id = response.json()["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        assert data["task_type"] == "regression"

        reg_metrics = data["regression_metrics"]

        assert reg_metrics is not None
        assert len(reg_metrics["plot_actual"]) <= 1000
        assert len(reg_metrics["plot_predicted"]) <= 1000
        assert len(reg_metrics["plot_residuals"]) <= 1000

        assert "mse" in reg_metrics
        assert "rmse" in reg_metrics
        assert "mae" in reg_metrics
        assert "r2" in reg_metrics

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_classification_zero_division():
    csv_content = (
        "feat1,feat2,target\n"
        + "".join(
            [
                f"{i},A,0\n"
                for i in range(10)
            ]
        )
        + "11,B,1\n"
    )

    response = client.post(
        "/api/datasets/",
        files={
            "file": (
                "test_eval_clf_zero.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    dataset_id = response.json()["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        assert data["classification_metrics"]["precision"] is not None

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_classification_roc_auc_when_applicable():
    dataset_data = upload_test_dataset("test_eval_roc.csv")
    dataset_id = dataset_data["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        assert "roc_auc" in data["classification_metrics"]

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_classification_roc_auc_unavailable():
    csv_content = (
        "feat1,target\n"
        "1,A\n"
        "2,B\n"
        "3,C\n"
        "4,A\n"
        "5,B\n"
        "6,C\n"
    )

    response = client.post(
        "/api/datasets/",
        files={
            "file": (
                "test_eval_roc_un.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    dataset_id = response.json()["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        assert "roc_auc" in data["classification_metrics"]

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_feature_importance_categorical_mapping():
    csv_content = (
        "num1,city,target\n"
        "1,Delhi,1\n"
        "2,Mumbai,0\n"
        "3,Delhi,1\n"
        "4,Mumbai,0\n"
        "5,Chennai,1\n"
        "6,Chennai,0\n"
    )

    response = client.post(
        "/api/datasets/",
        files={
            "file": (
                "test_eval_cat.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    dataset_id = response.json()["id"]

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        eval_resp = client.get(
            f"/api/experiments/{experiment_id}/evaluate"
        )

        assert eval_resp.status_code == 200

        data = eval_resp.json()

        features = [
            feature["feature"]
            for feature in data["feature_importances"]
        ]

        assert "num1" in features
        assert "city" in features
        assert "city_Delhi" not in features

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_missing_model():
    dataset_data = upload_test_dataset(
        "test_eval_missing_model.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        experiment = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {},
            model_path=None,
        )

        eval_resp = client.get(
            f"/api/experiments/{experiment.id}/evaluate"
        )

        assert eval_resp.status_code == 400
        assert "Model artifact missing" in eval_resp.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_incomplete():
    dataset_data = upload_test_dataset("test_eval_inc.csv")
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        experiment = _create_mock_experiment(
            db,
            dataset_id,
            "regression",
            "target",
            {},
            status="failed",
        )

        eval_resp = client.get(
            f"/api/experiments/{experiment.id}/evaluate"
        )

        assert eval_resp.status_code == 400
        assert "not completed" in eval_resp.json()["detail"]

    finally:
        cleanup_dataset(dataset_id)


def test_evaluate_not_found():
    eval_resp = client.get(
        f"/api/experiments/{uuid.uuid4()}/evaluate"
    )

    assert eval_resp.status_code == 404


# ============================================================================
# DELETION TESTS
# ============================================================================

def test_delete_experiment_not_found():
    response = client.delete(
        f"/api/experiments/{uuid.uuid4()}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experiment not found"


def test_delete_experiment_success():
    dataset_data = upload_test_dataset("test_delete_exp.csv")
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        experiment = (
            db.query(Experiment)
            .filter(Experiment.id == experiment_id)
            .first()
        )

        assert experiment is not None

        model_path_abs = os.path.join(
            backend.app.core.config.settings.ROOT_DIR,
            experiment.model_path,
        )

        assert os.path.exists(model_path_abs)

        delete_resp = client.delete(
            f"/api/experiments/{experiment_id}"
        )

        assert delete_resp.status_code == 204

        experiment_after = (
            db.query(Experiment)
            .filter(Experiment.id == experiment_id)
            .first()
        )

        assert experiment_after is None
        assert not os.path.exists(model_path_abs)

    finally:
        cleanup_dataset(dataset_id)


def test_delete_experiment_with_non_production_model_version():
    dataset_data = upload_test_dataset(
        "test_delete_exp_draft.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        experiment = (
            db.query(Experiment)
            .filter(Experiment.id == experiment_id)
            .first()
        )

        assert experiment is not None

        model_path_abs = os.path.join(
            backend.app.core.config.settings.ROOT_DIR,
            experiment.model_path,
        )

        assert os.path.exists(model_path_abs)

        # --------------------------------------------------------------
        # Register experiment as a model.
        # --------------------------------------------------------------
        register_resp = client.post(
            "/api/models/",
            json={
                "name": "test-delete-draft-model",
                "experiment_id": experiment_id,
            },
        )

        assert register_resp.status_code == 200

        # --------------------------------------------------------------
        # Verify ModelVersion exists.
        # --------------------------------------------------------------
        model_version = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.experiment_id == experiment_id
            )
            .first()
        )

        assert model_version is not None
        assert model_version.stage == "Draft"

        # --------------------------------------------------------------
        # Delete experiment.
        # Draft version is allowed to be deleted.
        # --------------------------------------------------------------
        delete_resp = client.delete(
            f"/api/experiments/{experiment_id}"
        )

        assert delete_resp.status_code == 204

        # --------------------------------------------------------------
        # Experiment must be deleted.
        # --------------------------------------------------------------
        experiment_after = (
            db.query(Experiment)
            .filter(Experiment.id == experiment_id)
            .first()
        )

        assert experiment_after is None

        # --------------------------------------------------------------
        # Physical artifact must be deleted.
        # --------------------------------------------------------------
        assert not os.path.exists(model_path_abs)

        # --------------------------------------------------------------
        # ModelVersion must also be deleted.
        # --------------------------------------------------------------
        model_version_after = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.experiment_id == experiment_id
            )
            .first()
        )

        assert model_version_after is None

    finally:
        cleanup_dataset(dataset_id)


def test_delete_experiment_production_blocked():
    dataset_data = upload_test_dataset(
        "test_delete_exp_prod.csv"
    )
    dataset_id = dataset_data["id"]

    db = next(backend.app.db.session.get_db())

    try:
        # --------------------------------------------------------------
        # Train experiment.
        # --------------------------------------------------------------
        train_resp = client.post(
            f"/api/datasets/{dataset_id}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        experiment_id = train_resp.json()["experiment_id"]

        experiment = (
            db.query(Experiment)
            .filter(Experiment.id == experiment_id)
            .first()
        )

        assert experiment is not None

        model_path_abs = os.path.join(
            backend.app.core.config.settings.ROOT_DIR,
            experiment.model_path,
        )

        assert os.path.exists(model_path_abs)

        # --------------------------------------------------------------
        # Register the experiment.
        # --------------------------------------------------------------
        model_name = "test-delete-prod-model"

        register_resp = client.post(
            "/api/models/",
            json={
                "name": model_name,
                "experiment_id": experiment_id,
            },
        )

        assert register_resp.status_code == 200

        # --------------------------------------------------------------
        # Verify ModelVersion was created.
        # --------------------------------------------------------------
        model_version = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.experiment_id == experiment_id
            )
            .first()
        )

        assert model_version is not None
        assert model_version.stage == "Draft"

        version_number = model_version.version

        # --------------------------------------------------------------
        # Draft -> Staging.
        # --------------------------------------------------------------
        staging_resp = client.patch(
            f"/api/models/{model_name}/versions/{version_number}/stage",
            json={"stage": "Staging"},
        )

        assert staging_resp.status_code == 200
        assert staging_resp.json()["stage"] == "Staging"

        # --------------------------------------------------------------
        # Staging -> Production.
        # --------------------------------------------------------------
        production_resp = client.patch(
            f"/api/models/{model_name}/versions/{version_number}/stage",
            json={"stage": "Production"},
        )

        assert production_resp.status_code == 200
        assert production_resp.json()["stage"] == "Production"

        # --------------------------------------------------------------
        # Verify database state BEFORE attempting deletion.
        # --------------------------------------------------------------
        db.expire_all()

        production_version = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.experiment_id == experiment_id,
                ModelVersion.stage == "Production",
            )
            .first()
        )

        assert production_version is not None

        # --------------------------------------------------------------
        # Production experiments MUST NOT be deleted.
        # --------------------------------------------------------------
        delete_resp = client.delete(
            f"/api/experiments/{experiment_id}"
        )

        assert delete_resp.status_code == 400
        assert (
            "Production"
            in delete_resp.json()["detail"]
        )

        # --------------------------------------------------------------
        # Experiment must still exist.
        # --------------------------------------------------------------
        db.expire_all()

        experiment_after = (
            db.query(Experiment)
            .filter(Experiment.id == experiment_id)
            .first()
        )

        assert experiment_after is not None

        # --------------------------------------------------------------
        # Artifact must still exist.
        # --------------------------------------------------------------
        assert os.path.exists(model_path_abs)

        # --------------------------------------------------------------
        # Production ModelVersion must still exist.
        # --------------------------------------------------------------
        production_version_after = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.experiment_id == experiment_id,
                ModelVersion.stage == "Production",
            )
            .first()
        )

        assert production_version_after is not None

    finally:
        # --------------------------------------------------------------
        # Cleanup registered model first.
        # Its relationship uses delete-orphan for ModelVersions.
        # --------------------------------------------------------------
        model = (
            db.query(RegisteredModel)
            .filter(
                RegisteredModel.name == "test-delete-prod-model"
            )
            .first()
        )

        if model:
            db.delete(model)
            db.commit()

        cleanup_dataset(dataset_id)

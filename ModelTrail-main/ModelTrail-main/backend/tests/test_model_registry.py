import os

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.experiment import Experiment
from backend.app.models.dataset import Dataset
from backend.app.models.model_registry import RegisteredModel, ModelVersion
from backend.app.services.ml import artifacts
import backend.app.db.session


client = TestClient(app)


def upload_test_dataset(filename="test_registry.csv"):
    csv_content = (
        "feat1,feat2,target\n"
        "1,A,10\n"
        "2,B,20\n"
        "3,A,30\n"
        "4,B,40\n"
        "5,A,50\n"
        "6,B,60\n"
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
    Clean up everything created by a model-registry test.

    Deletion order:
        ModelVersion
        RegisteredModel
        Experiment
        Dataset
    """

    db = next(backend.app.db.session.get_db())

    try:
        dataset = (
            db.query(Dataset)
            .filter(Dataset.id == dataset_id)
            .first()
        )

        if not dataset:
            return

        # ---------------------------------------------------------
        # 1. Find experiments belonging to this dataset
        # ---------------------------------------------------------
        experiments = (
            db.query(Experiment)
            .filter(Experiment.dataset_id == dataset_id)
            .all()
        )

        experiment_ids = [experiment.id for experiment in experiments]

        # ---------------------------------------------------------
        # 2. Find ModelVersions belonging to those experiments
        # ---------------------------------------------------------
        versions = []

        if experiment_ids:
            versions = (
                db.query(ModelVersion)
                .filter(ModelVersion.experiment_id.in_(experiment_ids))
                .all()
            )

        # ---------------------------------------------------------
        # 3. Remember which RegisteredModels are linked
        #    to these ModelVersions
        # ---------------------------------------------------------
        registered_model_ids = {
            version.registered_model_id
            for version in versions
        }

        # ---------------------------------------------------------
        # 4. Delete ModelVersions first
        # ---------------------------------------------------------
        for version in versions:
            db.delete(version)

        db.flush()

        # ---------------------------------------------------------
        # 5. Delete RegisteredModels that no longer have versions
        # ---------------------------------------------------------
        for registered_model_id in registered_model_ids:
            registered_model = (
                db.query(RegisteredModel)
                .filter(RegisteredModel.id == registered_model_id)
                .first()
            )

            if registered_model:
                remaining_versions = (
                    db.query(ModelVersion)
                    .filter(
                        ModelVersion.registered_model_id
                        == registered_model.id
                    )
                    .first()
                )

                if not remaining_versions:
                    db.delete(registered_model)

        db.flush()

        # ---------------------------------------------------------
        # 6. Delete Experiments and their model artifacts
        # ---------------------------------------------------------
        for experiment in experiments:
            if experiment.model_path:
                artifacts.remove_model_artifact(experiment.model_path)

            db.delete(experiment)

        db.flush()

        # ---------------------------------------------------------
        # 7. Delete uploaded dataset file
        # ---------------------------------------------------------
        if dataset.storage_path and os.path.exists(dataset.storage_path):
            os.remove(dataset.storage_path)

        # ---------------------------------------------------------
        # 8. Delete Dataset record
        # ---------------------------------------------------------
        db.delete(dataset)

        # ---------------------------------------------------------
        # 9. Commit all cleanup operations
        # ---------------------------------------------------------
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def test_register_model_success():
    ds = upload_test_dataset("test_reg_succ.csv")

    try:
        train_resp = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_id = train_resp.json()["experiment_id"]

        reg_resp = client.post(
            "/api/models/",
            json={
                "name": "sales-forecast-model",
                "experiment_id": exp_id,
                "description": "Sales prediction model",
                "version_description": "Initial regression model",
            },
        )

        assert reg_resp.status_code == 200

        data = reg_resp.json()

        assert data["name"] == "sales-forecast-model"
        assert data["task_type"] == "regression"
        assert data["latest_version"] == 1
        assert data["production_version"] is None
        assert len(data["versions"]) == 1
        assert data["versions"][0]["version"] == 1
        assert data["versions"][0]["stage"] == "Draft"

    finally:
        cleanup_dataset(ds["id"])


def test_register_model_name_validation():
    ds = upload_test_dataset("test_reg_val.csv")

    try:
        train_resp = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_id = train_resp.json()["experiment_id"]

        # Too short name
        resp = client.post(
            "/api/models/",
            json={
                "name": "ab",
                "experiment_id": exp_id,
            },
        )

        assert resp.status_code == 422

        # Invalid characters
        resp2 = client.post(
            "/api/models/",
            json={
                "name": "test@model!",
                "experiment_id": exp_id,
            },
        )

        assert resp2.status_code == 422

    finally:
        cleanup_dataset(ds["id"])


def test_register_duplicate_experiment_prevention():
    ds = upload_test_dataset("test_reg_dup.csv")

    try:
        train_resp = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_id = train_resp.json()["experiment_id"]

        # First registration
        resp1 = client.post(
            "/api/models/",
            json={
                "name": "dup-prevention-model",
                "experiment_id": exp_id,
            },
        )

        assert resp1.status_code == 200

        # Duplicate registration attempt
        resp2 = client.post(
            "/api/models/",
            json={
                "name": "dup-prevention-model",
                "experiment_id": exp_id,
            },
        )

        assert resp2.status_code == 400
        assert "already registered" in resp2.json()["detail"]

    finally:
        cleanup_dataset(ds["id"])


def test_version_incrementing():
    ds = upload_test_dataset("test_reg_ver_inc.csv")

    try:
        # Train experiment 1
        t1 = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert t1.status_code == 200

        exp1_id = t1.json()["experiment_id"]

        # Train experiment 2
        t2 = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert t2.status_code == 200

        exp2_id = t2.json()["experiment_id"]

        # Register exp1 -> v1
        r1 = client.post(
            "/api/models/",
            json={
                "name": "version-test-model",
                "experiment_id": exp1_id,
            },
        )

        assert r1.status_code == 200
        assert r1.json()["latest_version"] == 1

        # Register exp2 -> v2
        r2 = client.post(
            "/api/models/",
            json={
                "name": "version-test-model",
                "experiment_id": exp2_id,
            },
        )

        assert r2.status_code == 200
        assert r2.json()["latest_version"] == 2
        assert len(r2.json()["versions"]) == 2

    finally:
        cleanup_dataset(ds["id"])


def test_lifecycle_stage_transitions():
    ds = upload_test_dataset("test_reg_lifecycle.csv")

    model_name = "lifecycle-stage-model"

    try:
        train_resp = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_id = train_resp.json()["experiment_id"]

        reg_resp = client.post(
            "/api/models/",
            json={
                "name": model_name,
                "experiment_id": exp_id,
            },
        )

        assert reg_resp.status_code == 200

        # ---------------------------------------------------------
        # Draft -> Staging
        # ---------------------------------------------------------
        s1 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Staging"},
        )

        assert s1.status_code == 200
        assert s1.json()["stage"] == "Staging"

        # ---------------------------------------------------------
        # Staging -> Production
        # ---------------------------------------------------------
        s2 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Production"},
        )

        assert s2.status_code == 200
        assert s2.json()["stage"] == "Production"

        # ---------------------------------------------------------
        # Production -> Archived
        # ---------------------------------------------------------
        s3 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Archived"},
        )

        assert s3.status_code == 200
        assert s3.json()["stage"] == "Archived"

        # ---------------------------------------------------------
        # Archived -> Production directly MUST FAIL
        # ---------------------------------------------------------
        s4 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Production"},
        )

        assert s4.status_code == 400
        assert "must transition to 'Staging' first" in s4.json()["detail"]

        # ---------------------------------------------------------
        # Archived -> Staging MUST SUCCEED
        # ---------------------------------------------------------
        s5 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Staging"},
        )

        assert s5.status_code == 200
        assert s5.json()["stage"] == "Staging"

    finally:
        cleanup_dataset(ds["id"])


def test_production_promotion_demotes_previous_to_archived():
    ds = upload_test_dataset("test_reg_demote.csv")

    model_name = "demote-test-model"

    try:
        # ---------------------------------------------------------
        # Train experiment 1
        # ---------------------------------------------------------
        t1 = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert t1.status_code == 200

        exp1_id = t1.json()["experiment_id"]

        # ---------------------------------------------------------
        # Train experiment 2
        # ---------------------------------------------------------
        t2 = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert t2.status_code == 200

        exp2_id = t2.json()["experiment_id"]

        # ---------------------------------------------------------
        # Register both experiments
        # ---------------------------------------------------------
        r1 = client.post(
            "/api/models/",
            json={
                "name": model_name,
                "experiment_id": exp1_id,
            },
        )

        assert r1.status_code == 200

        r2 = client.post(
            "/api/models/",
            json={
                "name": model_name,
                "experiment_id": exp2_id,
            },
        )

        assert r2.status_code == 200

        # ---------------------------------------------------------
        # Promote v1:
        # Draft -> Staging -> Production
        # ---------------------------------------------------------
        s1 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Staging"},
        )

        assert s1.status_code == 200

        p1 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Production"},
        )

        assert p1.status_code == 200
        assert p1.json()["stage"] == "Production"

        # ---------------------------------------------------------
        # Promote v2:
        # Draft -> Staging -> Production
        # ---------------------------------------------------------
        s2 = client.patch(
            f"/api/models/{model_name}/versions/2/stage",
            json={"stage": "Staging"},
        )

        assert s2.status_code == 200

        p2 = client.patch(
            f"/api/models/{model_name}/versions/2/stage",
            json={"stage": "Production"},
        )

        assert p2.status_code == 200
        assert p2.json()["stage"] == "Production"

        # ---------------------------------------------------------
        # Check model details:
        # v1 should now be Archived
        # v2 should be Production
        # ---------------------------------------------------------
        m_details = client.get(
            f"/api/models/{model_name}"
        )

        assert m_details.status_code == 200

        data = m_details.json()

        assert data["production_version"] == 2

        for version in data["versions"]:
            if version["version"] == 1:
                assert version["stage"] == "Archived"

            elif version["version"] == 2:
                assert version["stage"] == "Production"

    finally:
        cleanup_dataset(ds["id"])


def test_production_prediction_serving():
    ds = upload_test_dataset("test_reg_pred.csv")

    model_name = "predict-service-model"

    try:
        train_resp = client.post(
            f"/api/datasets/{ds['id']}/train",
            json={"target_column": "target"},
        )

        assert train_resp.status_code == 200

        exp_id = train_resp.json()["experiment_id"]

        reg_resp = client.post(
            "/api/models/",
            json={
                "name": model_name,
                "experiment_id": exp_id,
            },
        )

        assert reg_resp.status_code == 200

        # ---------------------------------------------------------
        # Prediction before Production stage should fail
        # ---------------------------------------------------------
        no_prod_resp = client.post(
            f"/api/models/{model_name}/predict",
            json={
                "features": {
                    "feat1": 3.0,
                    "feat2": "A",
                }
            },
        )

        assert no_prod_resp.status_code == 400
        assert "No active Production version" in no_prod_resp.json()["detail"]

        # ---------------------------------------------------------
        # Promote v1:
        # Draft -> Staging -> Production
        # ---------------------------------------------------------
        s1 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Staging"},
        )

        assert s1.status_code == 200

        s2 = client.patch(
            f"/api/models/{model_name}/versions/1/stage",
            json={"stage": "Production"},
        )

        assert s2.status_code == 200

        # ---------------------------------------------------------
        # Prediction after Production stage should succeed
        # ---------------------------------------------------------
        pred_resp = client.post(
            f"/api/models/{model_name}/predict",
            json={
                "features": {
                    "feat1": 3.0,
                    "feat2": "A",
                }
            },
        )

        assert pred_resp.status_code == 200

        pred_data = pred_resp.json()

        assert pred_data["model_name"] == model_name
        assert pred_data["version"] == 1
        assert pred_data["task_type"] == "regression"
        assert "prediction" in pred_data

    finally:
        cleanup_dataset(ds["id"])

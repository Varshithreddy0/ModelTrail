import os
from typing import Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from backend.app.models.experiment import Experiment
from backend.app.models.model_registry import RegisteredModel, ModelVersion
from backend.app.schemas.model_registry import RegisterModelRequest
from backend.app.services.ml.artifacts import load_model_artifact
from backend.app.services.ml.predictor import generate_prediction


ALLOWED_TRANSITIONS = {
    "Draft": {"Staging", "Archived"},
    "Staging": {"Production", "Archived", "Draft"},
    "Production": {"Archived", "Staging"},
    "Archived": {"Staging"},
}


def register_model_from_experiment(db: Session, request: RegisterModelRequest) -> Tuple[RegisteredModel, ModelVersion]:
    """
    Registers a completed experiment under a named model in the Model Registry.
    """
    # 1. Fetch experiment and validate status
    experiment = db.query(Experiment).filter(Experiment.id == request.experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail=f"Experiment {request.experiment_id} not found")

    if experiment.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot register experiment with status '{experiment.status}'. Only completed experiments can be registered."
        )

    if not experiment.model_path:
        raise HTTPException(status_code=400, detail="Experiment model artifact missing")

    # 2. Check if RegisteredModel exists
    registered_model = db.query(RegisteredModel).filter(RegisteredModel.name == request.name).first()

    if registered_model:
        # Validate task type compatibility
        if registered_model.task_type != experiment.task_type:
            raise HTTPException(
                status_code=400,
                detail=f"Registered model '{request.name}' has task type '{registered_model.task_type}', but experiment has task type '{experiment.task_type}'."
            )

        # Prevent duplicate registration of the same experiment for this model
        existing_version = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.registered_model_id == registered_model.id,
                ModelVersion.experiment_id == experiment.id,
            )
            .first()
        )
        if existing_version:
            raise HTTPException(
                status_code=400,
                detail=f"Experiment {experiment.id} is already registered under model '{request.name}' as version {existing_version.version}."
            )

        # Calculate next version
        max_version = max((v.version for v in registered_model.versions), default=0)
        new_version_num = max_version + 1
        if request.description and not registered_model.description:
            registered_model.description = request.description
    else:
        # Create new RegisteredModel
        registered_model = RegisteredModel(
            name=request.name,
            description=request.description,
            task_type=experiment.task_type,
        )
        db.add(registered_model)
        db.flush()
        new_version_num = 1

    # 3. Create ModelVersion
    model_version = ModelVersion(
        registered_model_id=registered_model.id,
        experiment_id=experiment.id,
        version=new_version_num,
        stage="Draft",
        description=request.version_description,
        mlflow_run_id=None,
        metrics_summary=experiment.metrics,
    )
    db.add(model_version)
    db.commit()
    db.refresh(registered_model)
    db.refresh(model_version)

    return registered_model, model_version


def update_model_version_stage(
    db: Session, model_name: str, version_number: int, new_stage: str
) -> ModelVersion:
    """
    Updates the lifecycle stage of a specific model version following strict transition rules.
    """
    registered_model = db.query(RegisteredModel).filter(RegisteredModel.name == model_name).first()
    if not registered_model:
        raise HTTPException(status_code=404, detail=f"Registered model '{model_name}' not found")

    model_version = (
        db.query(ModelVersion)
        .filter(
            ModelVersion.registered_model_id == registered_model.id,
            ModelVersion.version == version_number,
        )
        .first()
    )
    if not model_version:
        raise HTTPException(
            status_code=404,
            detail=f"Version {version_number} not found for model '{model_name}'"
        )

    current_stage = model_version.stage
    if current_stage == new_stage:
        return model_version

    allowed = ALLOWED_TRANSITIONS.get(current_stage, set())
    if new_stage not in allowed:
        if current_stage == "Archived" and new_stage == "Production":
            detail_msg = f"Cannot transition model version directly from 'Archived' to 'Production'. It must transition to 'Staging' first."
        else:
            detail_msg = f"Invalid stage transition from '{current_stage}' to '{new_stage}'. Allowed transitions from '{current_stage}' are: {', '.join(sorted(allowed))}."
        raise HTTPException(status_code=400, detail=detail_msg)

    # If promoting to Production, automatically demote any current Production version to Archived
    if new_stage == "Production":
        current_prod_versions = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.registered_model_id == registered_model.id,
                ModelVersion.stage == "Production",
                ModelVersion.id != model_version.id,
            )
            .all()
        )
        for prev_prod in current_prod_versions:
            prev_prod.stage = "Archived"

    model_version.stage = new_stage
    db.commit()
    db.refresh(model_version)
    return model_version


def predict_with_production_model(
    db: Session, model_name: str, features: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Serves predictions using the currently active Production version of a registered model.
    """
    registered_model = db.query(RegisteredModel).filter(RegisteredModel.name == model_name).first()
    if not registered_model:
        raise HTTPException(status_code=404, detail=f"Registered model '{model_name}' not found")

    prod_version = (
        db.query(ModelVersion)
        .filter(
            ModelVersion.registered_model_id == registered_model.id,
            ModelVersion.stage == "Production",
        )
        .first()
    )

    if not prod_version:
        raise HTTPException(
            status_code=400,
            detail=f"No active Production version found for model '{model_name}'."
        )

    experiment = prod_version.experiment
    if not experiment or not experiment.model_path:
        raise HTTPException(
            status_code=400,
            detail=f"Model artifact missing for Production version {prod_version.version} of '{model_name}'."
        )

    try:
        pipeline = load_model_artifact(experiment.model_path)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load model artifact for '{model_name}' v{prod_version.version}: {str(e)}"
        )

    try:
        prediction, probabilities = generate_prediction(pipeline, features, experiment.task_type)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Inference failed: {str(e)}")

    return {
        "model_name": registered_model.name,
        "version": prod_version.version,
        "task_type": experiment.task_type,
        "prediction": prediction,
        "probabilities": probabilities,
    }

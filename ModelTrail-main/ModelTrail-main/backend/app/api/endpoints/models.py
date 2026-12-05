from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.model_registry import RegisteredModel, ModelVersion
from backend.app.schemas.model_registry import (
    RegisterModelRequest,
    UpdateModelStageRequest,
    RegisteredModelResponse,
    ModelVersionResponse,
    ModelPredictRequest,
    ModelPredictResponse,
)
from backend.app.services.models.registry import (
    register_model_from_experiment,
    update_model_version_stage,
    predict_with_production_model,
)

router = APIRouter()


def _format_registered_model_response(model: RegisteredModel) -> RegisteredModelResponse:
    sorted_versions = sorted(model.versions, key=lambda v: v.version, reverse=True)
    latest_ver = sorted_versions[0].version if sorted_versions else None
    prod_ver = next((v.version for v in sorted_versions if v.stage == "Production"), None)

    return RegisteredModelResponse(
        id=model.id,
        name=model.name,
        description=model.description,
        task_type=model.task_type,
        created_at=model.created_at,
        updated_at=model.updated_at,
        versions=[ModelVersionResponse.model_validate(v) for v in sorted_versions],
        latest_version=latest_ver,
        production_version=prod_ver,
    )


@router.post("/", response_model=RegisteredModelResponse)
def register_model(request: RegisterModelRequest, db: Session = Depends(get_db)):
    """Register a completed experiment under a named model in the Model Registry."""
    registered_model, _ = register_model_from_experiment(db, request)
    return _format_registered_model_response(registered_model)


@router.get("/", response_model=List[RegisteredModelResponse])
def list_registered_models(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all registered models."""
    models = (
        db.query(RegisteredModel)
        .order_by(RegisteredModel.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [_format_registered_model_response(m) for m in models]


@router.get("/{model_name}", response_model=RegisteredModelResponse)
def get_registered_model(model_name: str, db: Session = Depends(get_db)):
    """Get details and version history of a specific registered model."""
    model = db.query(RegisteredModel).filter(RegisteredModel.name == model_name).first()
    if not model:
        raise HTTPException(status_code=404, detail=f"Registered model '{model_name}' not found")
    return _format_registered_model_response(model)


@router.patch("/{model_name}/versions/{version}/stage", response_model=ModelVersionResponse)
def update_version_stage(
    model_name: str,
    version: int,
    request: UpdateModelStageRequest,
    db: Session = Depends(get_db),
):
    """Update the stage of a specific model version."""
    updated_version = update_model_version_stage(db, model_name, version, request.stage)
    return ModelVersionResponse.model_validate(updated_version)


@router.post("/{model_name}/predict", response_model=ModelPredictResponse)
def predict_production_model(
    model_name: str,
    request: ModelPredictRequest,
    db: Session = Depends(get_db),
):
    """Serve predictions using the active Production version of a registered model."""
    result = predict_with_production_model(db, model_name, request.features)
    return ModelPredictResponse(**result)

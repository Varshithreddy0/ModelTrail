import re
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict, field_validator


class RegisterModelRequest(BaseModel):
    name: str
    experiment_id: uuid.UUID
    description: Optional[str] = None
    version_description: Optional[str] = None

    @field_validator("name")

    def validate_name(cls, v: str) -> str:
        name = v.strip()
        if len(name) < 3 or len(name) > 64:
            raise ValueError("Model name must be between 3 and 64 characters long.")
        if not re.match(r"^[a-zA-Z0-9][a-zA-Z0-9_\-]*$", name):
            raise ValueError(
                "Model name must start with an alphanumeric character and contain only letters, numbers, underscores, or hyphens."
            )
        return name


class UpdateModelStageRequest(BaseModel):
    stage: str

    @field_validator("stage")

    def validate_stage(cls, v: str) -> str:
        valid_stages = {"Draft", "Staging", "Production", "Archived"}
        if v not in valid_stages:
            raise ValueError(f"Invalid stage '{v}'. Must be one of: {', '.join(sorted(valid_stages))}")
        return v


class ModelVersionResponse(BaseModel):
    id: uuid.UUID
    registered_model_id: uuid.UUID
    experiment_id: uuid.UUID
    version: int
    stage: str
    description: Optional[str] = None
    mlflow_run_id: Optional[str] = None
    metrics_summary: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RegisteredModelResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    task_type: str
    created_at: datetime
    updated_at: datetime
    versions: List[ModelVersionResponse] = []
    latest_version: Optional[int] = None
    production_version: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ModelPredictRequest(BaseModel):
    features: Dict[str, Any]


class ModelPredictResponse(BaseModel):
    model_name: str
    version: int
    task_type: str
    prediction: Any
    probabilities: Optional[Dict[str, float]] = None

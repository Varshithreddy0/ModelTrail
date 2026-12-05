import uuid
from datetime import datetime
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, ConfigDict, Field

class DatasetResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    file_format: str
    file_size: int
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    status: str
    created_at: datetime
    updated_at: datetime
    
    detected_columns: Optional[Dict[str, Any]] = None
    target_column: Optional[str] = None
    
    profile_data: Optional[Dict[str, Any]] = None
    quality_data: Optional[Dict[str, Any]] = None
    leakage_warnings: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

class DatasetAnalysisRequest(BaseModel):
    target_column: str = Field(..., description="The target column to predict")

class DatasetTrainRequest(BaseModel):
    target_column: str = Field(..., description="The target column to predict")

class DatasetTrainResponse(BaseModel):
    dataset_id: uuid.UUID
    experiment_id: Optional[uuid.UUID] = None
    target_column: str
    task_type: str
    train_rows: int
    test_rows: int
    feature_count: int
    metrics: Dict[str, float]

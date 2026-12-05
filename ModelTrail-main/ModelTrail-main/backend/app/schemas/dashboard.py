from datetime import datetime
from typing import Optional, List, Dict
import uuid
from pydantic import BaseModel, ConfigDict

class RecentDataset(BaseModel):
    id: uuid.UUID
    original_filename: str
    file_format: str
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    status: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class RecentExperiment(BaseModel):
    id: uuid.UUID
    name: str
    target_column: str
    task_type: str
    status: str
    metrics: Optional[Dict[str, float]] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class PerformancePoint(BaseModel):
    date: datetime
    experiment_name: str
    task_type: str
    primary_metric: str
    metric_value: Optional[float] = None
    
    model_config = ConfigDict(from_attributes=True)

class DashboardStatsResponse(BaseModel):
    total_datasets: int
    total_experiments: int
    completed_experiments: int
    failed_experiments: int
    pending_experiments: int
    
    regression_experiments: int
    classification_experiments: int
    
    success_rate: float
    average_r2: Optional[float] = None
    average_rmse: Optional[float] = None
    average_mae: Optional[float] = None
    average_accuracy: Optional[float] = None
    
    recent_experiments: List[RecentExperiment]
    recent_datasets: List[RecentDataset]
    performance_timeline: List[PerformancePoint]

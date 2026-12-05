import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict


class ExperimentResponse(BaseModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    name: str
    target_column: str
    task_type: str
    status: str
    model_path: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    hyperparameters: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FeatureMetadata(BaseModel):
    name: str
    min: Optional[float] = None
    max: Optional[float] = None
    sample_values: list[str] = []
    top_values: list[str] = []


class ExperimentFeaturesResponse(BaseModel):
    experiment_id: uuid.UUID
    target_column: str
    task_type: str
    numerical_features: list[str]
    categorical_features: list[str]


class ExperimentComparisonRequest(BaseModel):
    experiment_ids: list[uuid.UUID]


class CompatibilityInfo(BaseModel):
    compatible: bool
    reason: Optional[str] = None


class ExperimentComparisonResponse(BaseModel):
    experiments: list[ExperimentResponse]
    task_type: Optional[str] = None
    metric_directions: Dict[str, str] = {}
    best_experiment_id: Optional[uuid.UUID] = None
    compatibility: CompatibilityInfo


class FeatureImportance(BaseModel):
    feature: str
    importance: float


class RegressionEvaluation(BaseModel):
    mse: float
    rmse: float
    mae: float
    r2: float
    plot_actual: list[float]
    plot_predicted: list[float]
    plot_residuals: list[float]


class ClassificationEvaluation(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: Optional[float] = None
    confusion_matrix: list[list[int]]
    classes: list[str]


class ExperimentEvaluationResponse(BaseModel):
    task_type: str
    regression_metrics: Optional[RegressionEvaluation] = None
    classification_metrics: Optional[ClassificationEvaluation] = None
    feature_importances: list[FeatureImportance] = []
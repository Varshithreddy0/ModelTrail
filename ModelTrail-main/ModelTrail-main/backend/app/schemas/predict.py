import uuid
from typing import Dict, Any, Optional
from pydantic import BaseModel

class PredictRequest(BaseModel):
    features: Dict[str, Any]

class PredictResponse(BaseModel):
    experiment_id: uuid.UUID
    task_type: str
    prediction: Any
    probabilities: Optional[Dict[str, float]] = None

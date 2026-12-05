from pydantic import BaseModel

class HealthCheckResponse(BaseModel):
    status: str
    db_status: str
    message: str

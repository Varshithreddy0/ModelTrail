import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base directory of the project
ROOT_DIR_PATH = Path(__file__).resolve().parent.parent.parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "ModelTrail"
    VERSION: str = "1.0.0"
    
    # DATABASE_URL loaded exclusively from .env. Not setting a default prevents hardcoding.
    DATABASE_URL: str
    
    # MLflow tracking URI with local SQLite database fallback
    MLFLOW_TRACKING_URI: str = "sqlite:///mlflow.db"
    
    # Configurable upload limit (default 50 MB for V1)
    MAX_UPLOAD_SIZE_MB: int = 50
    
    # Expose root directory for services
    ROOT_DIR: str = str(ROOT_DIR_PATH)
    
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR_PATH / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

import os
import logging
from typing import Optional, Dict, Any
import mlflow
import mlflow.sklearn
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

def get_tracking_uri() -> str:
    """
    Returns the explicitly configured MLFLOW_TRACKING_URI or falls back to 'sqlite:///mlflow.db'.
    """
    env_uri = os.getenv("MLFLOW_TRACKING_URI")
    if env_uri and env_uri.strip():
        return env_uri.strip()

    config_uri = getattr(settings, "MLFLOW_TRACKING_URI", None)
    if config_uri and config_uri.strip():
        return config_uri.strip()

    return "sqlite:///mlflow.db"

def configure_mlflow(tracking_uri: Optional[str] = None, experiment_name: str = "ModelTrail") -> str:
    """
    Configures MLflow tracking URI and active experiment.
    Returns the effective tracking URI used.
    """
    uri = tracking_uri if (tracking_uri and tracking_uri.strip()) else get_tracking_uri()
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(experiment_name)
    return uri

def start_run(experiment_name: str = "ModelTrail", run_name: Optional[str] = None, tracking_uri: Optional[str] = None) -> mlflow.ActiveRun:
    """
    Configures MLflow and starts a new MLflow run.
    """
    configure_mlflow(tracking_uri=tracking_uri, experiment_name=experiment_name)
    return mlflow.start_run(run_name=run_name)

def log_parameters(params: Dict[str, Any]) -> None:
    """
    Logs parameters to the active MLflow run.
    """
    if params:
        mlflow.log_params(params)

def log_metrics(metrics: Dict[str, float]) -> None:
    """
    Logs evaluation metrics to the active MLflow run.
    """
    if metrics:
        cleaned_metrics = {k: float(v) for k, v in metrics.items() if v is not None}
        mlflow.log_metrics(cleaned_metrics)

def set_tags(tags: Dict[str, str]) -> None:
    """
    Sets metadata tags on the active MLflow run.
    """
    if tags:
        cleaned_tags = {k: str(v) for k, v in tags.items()}
        mlflow.set_tags(cleaned_tags)

def log_model(model: Any, artifact_path: str = "model") -> Any:
    """
    Logs a trained scikit-learn model or pipeline to MLflow.
    """
    return mlflow.sklearn.log_model(sk_model=model, artifact_path=artifact_path)

def get_run_id(run: Optional[Any] = None) -> Optional[str]:
    """
    Retrieves the run ID of the given run object or current active run.
    """
    if run is not None and hasattr(run, "info"):
        return run.info.run_id
    active = mlflow.active_run()
    if active is not None:
        return active.info.run_id
    return None

def end_run(status: str = "FINISHED") -> None:
    """
    Safely ends the active MLflow run if one is open.
    """
    active = mlflow.active_run()
    if active:
        mlflow.end_run(status=status)

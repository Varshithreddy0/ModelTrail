from sqlalchemy.orm import Session
from backend.app.models.experiment import Experiment

def create_experiment(
    db: Session,
    dataset_id,
    name: str,
    target_column: str,
    task_type: str,
    hyperparameters: dict = None
) -> Experiment:
    experiment = Experiment(
        dataset_id=dataset_id,
        name=name,
        target_column=target_column,
        task_type=task_type,
        status="training",
        hyperparameters=hyperparameters
    )
    db.add(experiment)
    db.commit()
    db.refresh(experiment)
    return experiment

def complete_experiment(
    db: Session,
    experiment: Experiment,
    metrics: dict,
    model_path: str = None
) -> Experiment:
    experiment.status = "completed"
    experiment.metrics = metrics
    if model_path is not None:
        experiment.model_path = model_path
    db.commit()
    db.refresh(experiment)
    return experiment

def fail_experiment(
    db: Session,
    experiment: Experiment,
    error_message: str
) -> Experiment:
    experiment.status = "failed"
    experiment.error_message = error_message
    db.commit()
    db.refresh(experiment)
    return experiment

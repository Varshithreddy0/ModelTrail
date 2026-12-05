from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.experiment import Experiment
from backend.app.schemas.experiment import (
    ExperimentResponse,
    ExperimentFeaturesResponse,
    ExperimentComparisonRequest,
    ExperimentComparisonResponse,
    CompatibilityInfo,
    ExperimentEvaluationResponse
)
from backend.app.schemas.predict import PredictRequest, PredictResponse
from backend.app.services.ml.artifacts import load_model_artifact, remove_model_artifact
from backend.app.services.ml.predictor import generate_prediction
from backend.app.services.ml.evaluator import evaluate_model
from backend.app.models.model_registry import ModelVersion

router = APIRouter()

@router.get("/", response_model=List[ExperimentResponse])
def list_experiments(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all experiment records."""
    experiments = (
        db.query(Experiment)
        .order_by(Experiment.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return experiments

@router.get("/{experiment_id}", response_model=ExperimentResponse)
def get_experiment(experiment_id: UUID, db: Session = Depends(get_db)):
    """Get details of a specific experiment."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return experiment

@router.delete("/{experiment_id}", status_code=204)
def delete_experiment(experiment_id: UUID, db: Session = Depends(get_db)):
    """Delete an experiment and its associated artifact and non-production model versions."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    model_versions = db.query(ModelVersion).filter(ModelVersion.experiment_id == experiment_id).all()
    for mv in model_versions:
        if mv.stage == "Production":
            raise HTTPException(
                status_code=400,
                detail="Cannot delete an experiment linked to a Production model version."
            )

    try:
        if experiment.model_path:
            remove_model_artifact(experiment.model_path)

        for mv in model_versions:
            db.delete(mv)

        db.delete(experiment)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete experiment: {str(e)}")

@router.post("/{experiment_id}/predict", response_model=PredictResponse)
def predict_experiment(experiment_id: UUID, request: PredictRequest, db: Session = Depends(get_db)):
    """Generate a prediction using a completed experiment's trained model."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    if experiment.status != "completed":
        raise HTTPException(status_code=400, detail="Experiment is not completed")

    if not experiment.model_path:
        raise HTTPException(status_code=400, detail="Model artifact missing for this experiment")

    try:
        pipeline = load_model_artifact(experiment.model_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load model artifact: {str(e)}")

    try:
        pred, probs = generate_prediction(pipeline, request.features, experiment.task_type)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Inference failed: {str(e)}")

    return PredictResponse(
        experiment_id=experiment.id,
        task_type=experiment.task_type,
        prediction=pred,
        probabilities=probs
    )

@router.get("/{experiment_id}/evaluate", response_model=ExperimentEvaluationResponse)
def evaluate_experiment(experiment_id: UUID, db: Session = Depends(get_db)):
    """Dynamically evaluate a completed experiment."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    if experiment.status != "completed":
        raise HTTPException(status_code=400, detail="Experiment is not completed")

    if not experiment.model_path:
        raise HTTPException(status_code=400, detail="Model artifact missing for this experiment")

    # The dataset path is needed to load the test set
    if not experiment.dataset or not experiment.dataset.storage_path:
        raise HTTPException(status_code=400, detail="Dataset not found or storage path missing")

    try:
        result = evaluate_model(experiment, experiment.dataset.storage_path)
        return ExperimentEvaluationResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to evaluate model: {str(e)}")

@router.get("/{experiment_id}/features", response_model=ExperimentFeaturesResponse)
def get_experiment_features(experiment_id: UUID, db: Session = Depends(get_db)):
    """Retrieve the exact numerical and categorical features expected by the trained model."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    if experiment.status != "completed":
        raise HTTPException(status_code=400, detail="Experiment is not completed")

    if not experiment.model_path:
        raise HTTPException(status_code=400, detail="Model artifact missing for this experiment")

    try:
        pipeline = load_model_artifact(experiment.model_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load model artifact: {str(e)}")

    preprocessor = pipeline.named_steps.get("preprocessor")
    if not preprocessor:
        raise HTTPException(status_code=500, detail="Model artifact does not contain a preprocessor step")

    numerical_features = []
    categorical_features = []

    if hasattr(preprocessor, "transformers_"):
        for name, transformer, columns in preprocessor.transformers_:
            if name == "num":
                numerical_features = list(columns)
            elif name == "cat":
                categorical_features = list(columns)

    return ExperimentFeaturesResponse(
        experiment_id=experiment.id,
        target_column=experiment.target_column,
        task_type=experiment.task_type,
        numerical_features=numerical_features,
        categorical_features=categorical_features
    )

@router.post("/compare", response_model=ExperimentComparisonResponse)
def compare_experiments(request: ExperimentComparisonRequest, db: Session = Depends(get_db)):
    """Compare multiple completed experiments."""

    if len(request.experiment_ids) < 2:
        raise HTTPException(status_code=400, detail="At least 2 experiments required for comparison")

    if len(set(request.experiment_ids)) != len(request.experiment_ids):
        raise HTTPException(status_code=400, detail="Duplicate experiment IDs provided")

    experiments = []
    for exp_id in request.experiment_ids:
        exp = db.query(Experiment).filter(Experiment.id == exp_id).first()
        if not exp:
            raise HTTPException(status_code=404, detail=f"Experiment {exp_id} not found")
        if exp.status != "completed":
            raise HTTPException(status_code=400, detail=f"Experiment {exp_id} is not completed")
        experiments.append(exp)

    # Check compatibility
    first_exp = experiments[0]
    is_compatible = True
    reason = None

    for exp in experiments[1:]:
        if exp.dataset_id != first_exp.dataset_id:
            is_compatible = False
            reason = "Experiments use different datasets."
            break
        if exp.target_column != first_exp.target_column:
            is_compatible = False
            reason = "Experiments predict different target columns."
            break
        if exp.task_type != first_exp.task_type:
            is_compatible = False
            reason = "Experiments have mixed task types (classification vs regression)."
            break

    if not is_compatible:
        return ExperimentComparisonResponse(
            experiments=experiments,
            task_type=None,
            metric_directions={},
            best_experiment_id=None,
            compatibility=CompatibilityInfo(compatible=False, reason=reason)
        )

    task_type = first_exp.task_type

    # Define metric directions
    if task_type == "regression":
        metric_directions = {
            "RMSE": "lower",
            "MAE": "lower",
            "MSE": "lower",
            "R2": "higher"
        }
    else:
        metric_directions = {
            "F1": "higher",
            "Accuracy": "higher",
            "ROC-AUC": "higher"
        }

    # Determine best experiment
    best_exp_id = None
    best_score = None

    for exp in experiments:
        if not exp.metrics:
            continue

        if task_type == "regression":
            # Primary: RMSE, fallback: MAE, fallback: MSE
            score = exp.metrics.get("RMSE", exp.metrics.get("MAE", exp.metrics.get("MSE")))
            if score is not None:
                if best_score is None or score < best_score:
                    best_score = score
                    best_exp_id = exp.id
        else:
            # Primary: F1, fallback: Accuracy, fallback: ROC-AUC
            score = exp.metrics.get("F1", exp.metrics.get("Accuracy", exp.metrics.get("ROC-AUC")))
            if score is not None:
                if best_score is None or score > best_score:
                    best_score = score
                    best_exp_id = exp.id

    return ExperimentComparisonResponse(
        experiments=experiments,
        task_type=task_type,
        metric_directions=metric_directions,
        best_experiment_id=best_exp_id,
        compatibility=CompatibilityInfo(compatible=True)
    )

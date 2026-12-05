import logging
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.dataset import Dataset
from backend.app.schemas.dataset import (
    DatasetResponse,
    DatasetAnalysisRequest,
    DatasetTrainRequest,
    DatasetTrainResponse
)
from backend.app.services.data import ingestion, profiling, quality, leakage
from backend.app.services.ml.trainer import train_model
from backend.app.services.experiments import tracker, mlflow_tracker

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/", response_model=DatasetResponse)
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a CSV or Parquet dataset, perform basic profiling, and save metadata.
    """
    # 1. Process upload & validate
    metadata = await ingestion.process_upload(file)

    # 2. Run basic profile & quality analysis
    profile_data = profiling.generate_profile(metadata["storage_path"], metadata["file_format"])
    quality_data = quality.analyze_quality(metadata["storage_path"], metadata["file_format"])

    # 3. Persist to DB
    dataset = Dataset(
        id=metadata["id"],
        original_filename=metadata["original_filename"],
        storage_path=metadata["storage_path"],
        file_format=metadata["file_format"],
        file_size=metadata["file_size"],
        row_count=metadata["row_count"],
        column_count=metadata["column_count"],
        detected_columns=metadata["detected_columns"],
        profile_data=profile_data,
        quality_data=quality_data,
        status="analyzed"
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    return dataset

@router.get("/", response_model=List[DatasetResponse])
def list_datasets(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all uploaded datasets."""
    datasets = db.query(Dataset).order_by(Dataset.created_at.desc()).offset(skip).limit(limit).all()
    return datasets

@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: UUID, db: Session = Depends(get_db)):
    """Get metadata for a specific dataset."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset

@router.get("/{dataset_id}/profile")
def get_dataset_profile(dataset_id: UUID, db: Session = Depends(get_db)):
    """Get profiling results for a dataset."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"profile_data": dataset.profile_data}

@router.get("/{dataset_id}/quality")
def get_dataset_quality(dataset_id: UUID, db: Session = Depends(get_db)):
    """Get data quality analysis for a dataset."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"quality_data": dataset.quality_data}

@router.post("/{dataset_id}/analyze", response_model=DatasetResponse)
def analyze_dataset(dataset_id: UUID, req: DatasetAnalysisRequest, db: Session = Depends(get_db)):
    """
    Run target-dependent analysis (class imbalance, leakage detection).
    """
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if req.target_column not in dataset.detected_columns:
        raise HTTPException(status_code=400, detail=f"Target column '{req.target_column}' not found in dataset columns.")

    # Run target-aware quality & leakage
    quality_data = quality.analyze_quality(dataset.storage_path, dataset.file_format, target_column=req.target_column)
    leakage_data = leakage.detect_leakage(dataset.storage_path, dataset.file_format, target_column=req.target_column)

    # Update DB
    dataset.target_column = req.target_column

    # Merge new quality data with old one or overwrite?
    # The new one includes class imbalance which is target-dependent. Overwriting is fine since it recalculates.
    dataset.quality_data = quality_data
    dataset.leakage_warnings = leakage_data

    db.commit()
    db.refresh(dataset)

    return dataset

@router.post("/{dataset_id}/train", response_model=DatasetTrainResponse)
def train_dataset(dataset_id: UUID, req: DatasetTrainRequest, db: Session = Depends(get_db)):
    """
    Train an ML model on the dataset.
    """
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if req.target_column not in dataset.detected_columns:
        raise HTTPException(status_code=400, detail=f"Target column '{req.target_column}' not found in dataset columns.")

    # 1. Create experiment tracking record in PostgreSQL
    experiment = tracker.create_experiment(
        db=db,
        dataset_id=dataset.id,
        name=f"Random Forest - {req.target_column}",
        target_column=req.target_column,
        task_type="pending",
        hyperparameters={
            "model": "RandomForest",
            "n_estimators": 100,
            "random_state": 42,
            "n_jobs": -1
        }
    )

    # 2. Start MLflow run (fault-tolerant)
    mlflow_active = False
    try:
        mlflow_tracker.start_run(
            experiment_name="ModelTrail",
            run_name=f"exp_{experiment.id}"
        )
        mlflow_active = True
    except Exception as e:
        logger.warning(f"Failed to start MLflow run: {e}")

    try:
        # 3. Call the ML trainer
        result = train_model(dataset.storage_path, req.target_column)
    except Exception as e:
        if mlflow_active:
            try:
                mlflow_tracker.end_run(status="FAILED")
            except Exception:
                pass
        tracker.fail_experiment(db, experiment, str(e))
        raise HTTPException(status_code=500, detail=f"Model training failed: {str(e)}")

    from backend.app.services.ml import artifacts

    # 4. Save local model artifact
    try:
        model_path = artifacts.save_model_artifact(result["trained_model"], experiment.id)
    except Exception as e:
        if mlflow_active:
            try:
                mlflow_tracker.end_run(status="FAILED")
            except Exception:
                pass
        tracker.fail_experiment(db, experiment, f"Failed to save model artifact: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save model artifact: {str(e)}")

    # 5. Log metrics, parameters, tags, and model artifact to MLflow (fault-tolerant)
    if mlflow_active:
        try:
            params = {
                "model": "RandomForest",
                "n_estimators": 100,
                "random_state": 42,
                "n_jobs": -1,
                "target_column": req.target_column,
                "task_type": result["task_type"],
                "test_size": 0.2,
                "feature_count": result["feature_count"],
                "train_rows": result["train_rows"],
                "test_rows": result["test_rows"],
            }
            mlflow_tracker.log_parameters(params)
            mlflow_tracker.log_metrics(result["metrics"])
            tags = {
                "project": "ModelTrail",
                "task_type": result["task_type"],
                "target_column": req.target_column,
                "dataset_id": str(dataset.id),
                "model_type": "Pipeline",
                "postgres_experiment_id": str(experiment.id)
            }
            mlflow_tracker.set_tags(tags)
            mlflow_tracker.log_model(result["trained_model"], artifact_path="model")
            mlflow_tracker.end_run(status="FINISHED")
        except Exception as e:
            logger.warning(f"MLflow tracking logging failed: {e}")
            try:
                mlflow_tracker.end_run(status="FAILED")
            except Exception:
                pass

    # 6. Complete the experiment tracking in PostgreSQL
    try:
        experiment.task_type = result["task_type"]
        tracker.complete_experiment(
            db=db,
            experiment=experiment,
            metrics=result["metrics"],
            model_path=model_path
        )

        return DatasetTrainResponse(
            dataset_id=dataset.id,
            experiment_id=experiment.id,
            target_column=result["target_column"],
            task_type=result["task_type"],
            train_rows=result["train_rows"],
            test_rows=result["test_rows"],
            feature_count=result["feature_count"],
            metrics=result["metrics"]
        )
    except Exception as e:
        # Cleanup the physical artifact if final database persistence fails
        try:
            artifacts.remove_model_artifact(model_path)
        except Exception as cleanup_err:
            logger.warning(f"Failed to cleanup artifact during rollback: {cleanup_err}")

        tracker.fail_experiment(db, experiment, str(e))
        raise HTTPException(status_code=500, detail=f"Experiment completion failed: {str(e)}")

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Float

from backend.app.db.session import get_db
from backend.app.models.experiment import Experiment
from backend.app.models.dataset import Dataset
from backend.app.schemas.dashboard import (
    DashboardStatsResponse,
    RecentDataset,
    RecentExperiment,
    PerformancePoint,
)

router = APIRouter()


@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(db: Session = Depends(get_db)):

    # =========================================================
    # 1. DATASET STATISTICS
    # =========================================================

    total_datasets = (
        db.query(func.count(Dataset.id)).scalar() or 0
    )

    # =========================================================
    # 2. EXPERIMENT STATISTICS
    # =========================================================

    total_experiments = (
        db.query(func.count(Experiment.id)).scalar() or 0
    )

    completed_experiments = (
        db.query(func.count(Experiment.id))
        .filter(Experiment.status == "completed")
        .scalar()
        or 0
    )

    failed_experiments = (
        db.query(func.count(Experiment.id))
        .filter(Experiment.status == "failed")
        .scalar()
        or 0
    )

    pending_experiments = (
        total_experiments
        - completed_experiments
        - failed_experiments
    )

    # =========================================================
    # 3. TASK TYPE STATISTICS
    # =========================================================

    regression_experiments = (
        db.query(func.count(Experiment.id))
        .filter(Experiment.task_type == "regression")
        .scalar()
        or 0
    )

    classification_experiments = (
        db.query(func.count(Experiment.id))
        .filter(Experiment.task_type == "classification")
        .scalar()
        or 0
    )

    # =========================================================
    # 4. PERFORMANCE STATISTICS
    # =========================================================

    success_rate = (
        (completed_experiments / total_experiments) * 100
        if total_experiments > 0
        else 0.0
    )

    # ---------------------------------------------------------
    # REGRESSION METRICS
    #
    # R2, RMSE and MAE are only calculated from:
    #   - completed experiments
    #   - regression experiments
    #   - experiments containing the respective metric
    # ---------------------------------------------------------

    avg_r2 = (
        db.query(
            func.avg(
                cast(
                    Experiment.metrics["R2"].astext,
                    Float,
                )
            )
        )
        .filter(
            Experiment.status == "completed",
            Experiment.task_type == "regression",
            Experiment.metrics.has_key("R2"),
        )
        .scalar()
    )

    avg_rmse = (
        db.query(
            func.avg(
                cast(
                    Experiment.metrics["RMSE"].astext,
                    Float,
                )
            )
        )
        .filter(
            Experiment.status == "completed",
            Experiment.task_type == "regression",
            Experiment.metrics.has_key("RMSE"),
        )
        .scalar()
    )

    avg_mae = (
        db.query(
            func.avg(
                cast(
                    Experiment.metrics["MAE"].astext,
                    Float,
                )
            )
        )
        .filter(
            Experiment.status == "completed",
            Experiment.task_type == "regression",
            Experiment.metrics.has_key("MAE"),
        )
        .scalar()
    )

    # ---------------------------------------------------------
    # CLASSIFICATION METRICS
    #
    # Accuracy is only calculated from:
    #   - completed experiments
    #   - classification experiments
    #   - experiments containing Accuracy
    # ---------------------------------------------------------

    avg_accuracy = (
        db.query(
            func.avg(
                cast(
                    Experiment.metrics["Accuracy"].astext,
                    Float,
                )
            )
        )
        .filter(
            Experiment.status == "completed",
            Experiment.task_type == "classification",
            Experiment.metrics.has_key("Accuracy"),
        )
        .scalar()
    )

    # Convert SQL numeric results to Python floats.
    avg_r2 = (
        float(avg_r2)
        if avg_r2 is not None
        else None
    )

    avg_rmse = (
        float(avg_rmse)
        if avg_rmse is not None
        else None
    )

    avg_mae = (
        float(avg_mae)
        if avg_mae is not None
        else None
    )

    avg_accuracy = (
        float(avg_accuracy)
        if avg_accuracy is not None
        else None
    )

    # =========================================================
    # 5. RECENT EXPERIMENTS
    # =========================================================

    recent_experiments_db = (
        db.query(Experiment)
        .order_by(Experiment.created_at.desc())
        .limit(5)
        .all()
    )

    recent_experiments = [
        RecentExperiment(
            id=exp.id,
            name=exp.name,
            target_column=exp.target_column,
            task_type=exp.task_type,
            status=exp.status,
            metrics=exp.metrics,
            created_at=exp.created_at,
        )
        for exp in recent_experiments_db
    ]

    # =========================================================
    # 6. RECENT DATASETS
    # =========================================================

    recent_datasets_db = (
        db.query(Dataset)
        .order_by(Dataset.created_at.desc())
        .limit(5)
        .all()
    )

    recent_datasets = [
        RecentDataset(
            id=ds.id,
            original_filename=ds.original_filename,
            file_format=ds.file_format,
            row_count=ds.row_count,
            column_count=ds.column_count,
            status=ds.status,
            created_at=ds.created_at,
        )
        for ds in recent_datasets_db
    ]

    # =========================================================
    # 7. PERFORMANCE TIMELINE
    # =========================================================

    timeline_db = (
        db.query(Experiment)
        .filter(Experiment.status == "completed")
        .order_by(Experiment.created_at.asc())
        .limit(20)
        .all()
    )

    performance_timeline = []

    for exp in timeline_db:

        # -----------------------------
        # Regression
        # -----------------------------
        if exp.task_type == "regression":

            metric_name = "R2"

            val = (
                exp.metrics.get("R2")
                if exp.metrics
                else None
            )

        # -----------------------------
        # Classification
        # -----------------------------
        elif exp.task_type == "classification":

            metric_name = "Accuracy"

            val = (
                exp.metrics.get("Accuracy")
                if exp.metrics
                else None
            )

        else:
            continue

        # Skip experiments where the
        # primary metric is missing.
        if val is None:
            continue

        performance_timeline.append(
            PerformancePoint(
                date=exp.created_at,
                experiment_name=exp.name,
                task_type=exp.task_type,
                primary_metric=metric_name,
                metric_value=float(val),
            )
        )

    # =========================================================
    # 8. RETURN DASHBOARD RESPONSE
    # =========================================================

    return DashboardStatsResponse(
        total_datasets=total_datasets,
        total_experiments=total_experiments,
        completed_experiments=completed_experiments,
        failed_experiments=failed_experiments,
        pending_experiments=pending_experiments,
        regression_experiments=regression_experiments,
        classification_experiments=classification_experiments,
        success_rate=success_rate,
        average_r2=avg_r2,
        average_rmse=avg_rmse,
        average_mae=avg_mae,
        average_accuracy=avg_accuracy,
        recent_experiments=recent_experiments,
        recent_datasets=recent_datasets,
        performance_timeline=performance_timeline,
    )
import os
import pytest
from backend.app.services.ml.trainer import train_model

def test_baseline_training():
    data_file = r"D:\Projects\ModelTrail\data\raw\444f202c-e7d8-427f-a3e0-902859f7759b.csv"
    if not os.path.exists(data_file):
        pytest.skip(f"Baseline dataset file not found: {data_file}")

    result = train_model(data_file, "pc")

    assert result["task_type"] == "regression"
    assert result["feature_count"] == 20

    metrics = result["metrics"]
    assert "MSE" in metrics
    assert "RMSE" in metrics
    assert "MAE" in metrics
    assert "R2" in metrics

    assert abs(metrics["MSE"] - 21.044542) < 0.5
    assert abs(metrics["RMSE"] - 4.587433) < 0.2
    assert abs(metrics["MAE"] - 3.604000) < 0.2
    assert abs(metrics["R2"] - 0.432603) < 0.05

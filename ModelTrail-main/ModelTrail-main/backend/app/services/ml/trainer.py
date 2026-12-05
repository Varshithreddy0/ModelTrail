import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    accuracy_score,
)


def train_model(file_path: str, target_column: str) -> dict:
    """
    Train a Random Forest model on a given dataset.

    Automatically determines whether the problem is:
    - Classification
    - Regression

    Supports:
    - CSV
    - Parquet

    Handles:
    - Numerical features
    - Categorical features
    - Boolean features
    - Unknown categorical values
    - Missing feature values
    """

    # ============================================================
    # 1. LOAD DATASET
    # ============================================================

    if file_path.endswith(".parquet"):
        df = pd.read_parquet(file_path)
    else:
        df = pd.read_csv(file_path)

    # ============================================================
    # 2. VALIDATE TARGET COLUMN
    # ============================================================

    if target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' not found in the dataset."
        )

    # ============================================================
    # 3. SEPARATE FEATURES AND TARGET
    # ============================================================

    X = df.drop(columns=[target_column])
    y = df[target_column]

    # ============================================================
    # 4. DETERMINE CLASSIFICATION OR REGRESSION
    # ============================================================

    # Non-numeric target types are naturally classification targets.
    is_classification_type = (
        y.dtype == "object"
        or y.dtype.name == "category"
        or y.dtype == "bool"
    )

    unique_vals = y.nunique()
    total_vals = len(y)

    # Numeric targets can also represent classification.
    #
    # Examples:
    #   0 / 1              -> classification
    #   1 / 2 / 3          -> classification when appropriate
    #
    # But:
    #   10 / 20 / 30 / 40 / 50 / 60
    #   -> regression
    #
    # We always treat a binary numeric target as classification.
    #
    # For multi-class numeric targets, require:
    #   - at most 10 unique values
    #   - at least 20 total rows
    #   - classes represent less than 5% of the dataset

    is_classification_numeric = (
        not is_classification_type
        and (
            unique_vals == 2
            or (
                unique_vals <= 10
                and total_vals >= 20
                and (unique_vals / total_vals) < 0.05
            )
        )
    )

    if is_classification_type or is_classification_numeric:
        task_type = "classification"
    else:
        task_type = "regression"

    # ============================================================
    # 5. IDENTIFY FEATURE TYPES
    # ============================================================

    numerical_cols = X.select_dtypes(
        include=["int64", "float64"]
    ).columns.tolist()

    categorical_cols = X.select_dtypes(
        include=["object", "category", "bool"]
    ).columns.tolist()

    # ============================================================
    # 6. CREATE PREPROCESSOR
    # ============================================================

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                "passthrough",
                numerical_cols,
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                categorical_cols,
            ),
        ]
    )

    # ============================================================
    # 7. SELECT RANDOM FOREST MODEL
    # ============================================================

    if task_type == "regression":
        model = RandomForestRegressor(
            n_estimators=100,
            random_state=42,
            n_jobs=-1,
        )
    else:
        model = RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            n_jobs=-1,
        )

    # ============================================================
    # 8. CREATE COMPLETE ML PIPELINE
    # ============================================================

    pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor,
            ),
            (
                "model",
                model,
            ),
        ]
    )

    # ============================================================
    # 9. TRAIN / TEST SPLIT
    # ============================================================

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
    )

    # ============================================================
    # 10. HANDLE MISSING FEATURE VALUES
    # ============================================================

    X_train = X_train.fillna(0)
    X_test = X_test.fillna(0)

    # ============================================================
    # 11. TRAIN MODEL
    # ============================================================

    pipeline.fit(
        X_train,
        y_train,
    )

    # ============================================================
    # 12. GENERATE PREDICTIONS
    # ============================================================

    y_pred = pipeline.predict(X_test)

    # ============================================================
    # 13. CALCULATE METRICS
    # ============================================================

    if task_type == "regression":

        mse = mean_squared_error(
            y_test,
            y_pred,
        )

        rmse = np.sqrt(mse)

        mae = mean_absolute_error(
            y_test,
            y_pred,
        )

        r2 = r2_score(
            y_test,
            y_pred,
        )

        metrics = {
            "MSE": float(mse),
            "RMSE": float(rmse),
            "MAE": float(mae),
            "R2": float(r2),
        }

    else:

        accuracy = accuracy_score(
            y_test,
            y_pred,
        )

        metrics = {
            "Accuracy": float(accuracy),
        }

    # ============================================================
    # 14. CALCULATE TRANSFORMED FEATURE COUNT
    # ============================================================

    transformed_X_train = (
        pipeline
        .named_steps["preprocessor"]
        .transform(X_train)
    )

    feature_count = transformed_X_train.shape[1]

    # ============================================================
    # 15. RETURN TRAINING RESULT
    # ============================================================

    return {
        "task_type": task_type,
        "target_column": target_column,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "feature_count": feature_count,
        "metrics": metrics,
        "trained_model": pipeline,
    }
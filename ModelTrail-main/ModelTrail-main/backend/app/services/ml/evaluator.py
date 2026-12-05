import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix
)
from backend.app.models.experiment import Experiment
from backend.app.services.ml.artifacts import load_model_artifact


def evaluate_model(experiment: Experiment, dataset_path: str) -> dict:
    """
    Evaluates a trained model dynamically using the identical test set split
    from the original training process.
    """
    # 1. Load dataset
    if dataset_path.endswith('.parquet'):
        df = pd.read_parquet(dataset_path)
    else:
        df = pd.read_csv(dataset_path)

    if experiment.target_column not in df.columns:
        raise ValueError(f"Target column '{experiment.target_column}' not found in the dataset.")

    X = df.drop(columns=[experiment.target_column])
    y = df[experiment.target_column]

    # 2. Recreate identical test split
    # Must use test_size=0.2 and random_state=42 to match trainer.py
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Recreate identical missing value handling
    X_train = X_train.fillna(0)
    X_test = X_test.fillna(0)

    # 3. Load artifact
    if not experiment.model_path:
        raise ValueError("Model artifact path is missing.")

    pipeline = load_model_artifact(experiment.model_path)

    # 4. Predict
    y_pred = pipeline.predict(X_test)

    # 5. Extract Feature Importances
    feature_importances = _extract_feature_importances(pipeline)

    # 6. Calculate Metrics
    result = {
        "task_type": experiment.task_type,
        "feature_importances": feature_importances,
        "regression_metrics": None,
        "classification_metrics": None
    }

    if experiment.task_type == "regression":
        result["regression_metrics"] = _evaluate_regression(y_test, y_pred)
    else:
        # Calculate proba for ROC-AUC if possible
        y_prob = None
        if hasattr(pipeline, "predict_proba"):
            try:
                y_prob = pipeline.predict_proba(X_test)
            except Exception:
                pass
        result["classification_metrics"] = _evaluate_classification(y_test, y_pred, y_prob)

    return result


def _extract_feature_importances(pipeline) -> list:
    try:
        model = pipeline.named_steps.get("model")
        preprocessor = pipeline.named_steps.get("preprocessor")

        if not model or not preprocessor:
            return []

        importances = getattr(model, "feature_importances_", None)
        if importances is None:
            return []

        # Try to get feature names and aggregate OneHotEncoder features
        # If anything fails, fallback to raw feature indices
        feature_names = []
        is_aggregated = False
        aggregated_dict = {}

        # Numerical features are just passed through
        num_transformer = preprocessor.named_transformers_.get('num')
        cat_transformer = preprocessor.named_transformers_.get('cat')

        # Build original name mapping
        raw_feature_names = []
        if hasattr(preprocessor, "get_feature_names_out"):
            raw_feature_names = preprocessor.get_feature_names_out()
        else:
            return [{"feature": f"feature_{i}", "importance": float(imp)} for i, imp in enumerate(importances)][:20]

        if len(raw_feature_names) != len(importances):
            return [{"feature": f"feature_{i}", "importance": float(imp)} for i, imp in enumerate(importances)][:20]

        # Aggregate logic
        for i, raw_name in enumerate(raw_feature_names):
            importance_val = importances[i]

            # preprocessor prefixes: 'num__', 'cat__'
            if raw_name.startswith('num__'):
                clean_name = raw_name[5:]
                aggregated_dict[clean_name] = aggregated_dict.get(clean_name, 0.0) + importance_val
            elif raw_name.startswith('cat__'):
                # categorical features have format: cat__OriginalFeature_Value
                # Scikit-learn OneHotEncoder outputs features like x0_Value
                # Let's extract the original feature name if possible.
                clean_name = raw_name[5:]
                # Scikit learn typically names them like featurename_categoryval
                # If we have the categorical columns from the transformer, we can match
                # Wait, ColumnTransformer with passthrough or specified cols usually preserves the column name as prefix
                # e.g., cat__City_Delhi. So we can split by '_' and take the first part?
                # Actually, if the categorical column name itself has an underscore, this breaks.
                # Let's try to match it against the known categorical column names.
                matched_col = clean_name
                if cat_transformer and hasattr(cat_transformer, 'feature_names_in_'):
                    for col in cat_transformer.feature_names_in_:
                        if clean_name.startswith(col + '_'):
                            matched_col = col
                            break

                aggregated_dict[matched_col] = aggregated_dict.get(matched_col, 0.0) + importance_val
            else:
                aggregated_dict[raw_name] = aggregated_dict.get(raw_name, 0.0) + importance_val

        # Format list and sort
        formatted_list = [
            {"feature": k, "importance": float(v)}
            for k, v in aggregated_dict.items()
        ]
        formatted_list.sort(key=lambda x: x["importance"], reverse=True)
        return formatted_list[:20]

    except Exception:
        # Fallback if anything goes wrong
        return []


def _evaluate_regression(y_test, y_pred) -> dict:
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    # Calculate residuals
    residuals = y_test - y_pred

    # Subsample for UI
    y_test_array = np.array(y_test)
    y_pred_array = np.array(y_pred)
    residuals_array = np.array(residuals)

    n_samples = len(y_test_array)
    if n_samples > 1000:
        rng = np.random.RandomState(42)
        indices = rng.choice(n_samples, size=1000, replace=False)
        y_test_array = y_test_array[indices]
        y_pred_array = y_pred_array[indices]
        residuals_array = residuals_array[indices]

    return {
        "mse": float(mse),
        "rmse": float(rmse),
        "mae": float(mae),
        "r2": float(r2),
        "plot_actual": y_test_array.tolist(),
        "plot_predicted": y_pred_array.tolist(),
        "plot_residuals": residuals_array.tolist()
    }


def _evaluate_classification(y_test, y_pred, y_prob) -> dict:
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, average="macro", zero_division=0)
    recall = recall_score(y_test, y_pred, average="macro", zero_division=0)
    f1 = f1_score(y_test, y_pred, average="macro", zero_division=0)

    # Calculate ROC-AUC
    roc_auc = None
    if y_prob is not None:
        try:
            classes = np.unique(y_test)
            if len(classes) == 2:
                # Binary classification - probability of the positive class
                roc_auc = roc_auc_score(y_test, y_prob[:, 1])
            else:
                # Multiclass - ovr
                roc_auc = roc_auc_score(y_test, y_prob, multi_class='ovr')
        except Exception:
            # Fallback to None if undefined or unsafe
            roc_auc = None

    cm = confusion_matrix(y_test, y_pred)
    classes = np.unique(np.concatenate((y_test, y_pred))).astype(str).tolist()

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "roc_auc": float(roc_auc) if roc_auc is not None else None,
        "confusion_matrix": cm.tolist(),
        "classes": classes
    }

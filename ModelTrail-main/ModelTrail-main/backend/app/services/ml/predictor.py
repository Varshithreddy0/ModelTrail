import pandas as pd
from typing import Dict, Any, Tuple, Optional


def _prepare_features(pipeline, features: Dict[str, Any]) -> pd.DataFrame:
    """
    Reconstruct the feature DataFrame expected by the trained pipeline.

    Missing numerical features are filled with 0.
    Missing categorical features are filled with a dedicated missing token.
    Extra features supplied by the user are ignored.
    """
    preprocessor = pipeline.named_steps.get("preprocessor")

    if preprocessor is None:
        # Fallback for a pipeline without a named preprocessor.
        df = pd.DataFrame([features])
        return df.fillna(0)

    # Get the original feature columns recorded by ColumnTransformer.
    expected_columns = list(preprocessor.feature_names_in_)

    # Start with the user-provided features.
    df = pd.DataFrame([features])

    # Add missing columns with appropriate defaults.
    for column in expected_columns:
        if column not in df.columns:
            column_type = None

            for name, transformer, columns in preprocessor.transformers_:
                if column in columns:
                    column_type = name
                    break

            if column_type == "cat":
                df[column] = "__MISSING__"
            else:
                df[column] = 0

    # Keep exactly the columns used during training, in the original order.
    df = df.reindex(columns=expected_columns)

    # Handle NaN values supplied for existing features.
    for name, transformer, columns in preprocessor.transformers_:
        if name == "cat":
            for column in columns:
                if column in df.columns:
                    df[column] = df[column].fillna("__MISSING__")
        elif name == "num":
            for column in columns:
                if column in df.columns:
                    df[column] = df[column].fillna(0)

    return df


def generate_prediction(
    pipeline,
    features: Dict[str, Any],
    task_type: str
) -> Tuple[Any, Optional[Dict[str, float]]]:
    """
    Generate a prediction using the provided trained pipeline.
    """

    # Reconstruct the exact feature schema expected by the pipeline.
    df = _prepare_features(pipeline, features)

    # Generate prediction.
    pred = pipeline.predict(df)[0]

    # Generate class probabilities for classification.
    probs = None

    if task_type == "classification" and hasattr(pipeline, "predict_proba"):
        try:
            prob_array = pipeline.predict_proba(df)[0]

            classes = getattr(pipeline, "classes_", None)

            # For sklearn Pipeline, classes_ is generally exposed by the
            # final estimator, so check that as a fallback.
            if classes is None and hasattr(pipeline, "steps"):
                final_step = pipeline.steps[-1][1]
                classes = getattr(final_step, "classes_", None)

            if classes is not None:
                probs = {
                    str(cls): float(prob)
                    for cls, prob in zip(classes, prob_array)
                }
            else:
                probs = {
                    str(i): float(prob)
                    for i, prob in enumerate(prob_array)
                }

        except Exception:
            # Prediction itself succeeded; probabilities are optional.
            probs = None

    # Convert NumPy scalar → native Python type for JSON serialization.
    if hasattr(pred, "item"):
        pred = pred.item()

    return pred, probs
    
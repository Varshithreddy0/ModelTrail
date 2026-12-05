import pandas as pd
import numpy as np


def detect_leakage(file_path: str, ext: str, target_column: str) -> dict:
    """
    V2 heuristic leakage detection.

    The detector distinguishes between:
    - Strong predictive relationships
    - Potential target leakage
    - Direct target duplication
    - Suspicious feature-name similarity

    These are heuristic signals and do not prove data leakage.
    """

    if ext == "csv":
        df = pd.read_csv(file_path)
    else:
        df = pd.read_parquet(file_path)

    warnings = []

    if target_column not in df.columns:
        return {
            "warnings": [],
            "disclaimer": "These are heuristic signals and do not prove data leakage."
        }

    target_data = df[target_column]

    # ---------------------------------------------------------
    # 1. Numeric correlation analysis
    # ---------------------------------------------------------
    if pd.api.types.is_numeric_dtype(target_data):

        for col in df.columns:
            if col == target_column:
                continue

            col_data = df[col]

            if not pd.api.types.is_numeric_dtype(col_data):
                continue

            valid_mask = ~(target_data.isna() | col_data.isna())

            if valid_mask.sum() <= 1:
                continue

            target_values = target_data[valid_mask]
            feature_values = col_data[valid_mask]

            corr = np.corrcoef(feature_values, target_values)[0, 1]

            if np.isnan(corr):
                continue

            corr = float(corr)
            abs_corr = abs(corr)

            # -------------------------------------------------
            # Direct duplicate / effectively identical target
            # -------------------------------------------------
            if abs_corr >= 0.999999:

                if np.allclose(
                    feature_values.to_numpy(),
                    target_values.to_numpy(),
                    equal_nan=True
                ):
                    warnings.append({
                        "feature": col,
                        "type": "direct_target_duplicate",
                        "severity": "high",
                        "value": round(corr, 4),
                        "message": (
                            f"Feature '{col}' appears to duplicate the target "
                            f"'{target_column}'. This is a high-risk leakage signal."
                        )
                    })

                else:
                    warnings.append({
                        "feature": col,
                        "type": "potential_target_leakage",
                        "severity": "high",
                        "value": round(corr, 4),
                        "message": (
                            f"Feature '{col}' has an extremely strong correlation "
                            f"({round(corr, 4)}) with target '{target_column}'. "
                            f"Review this feature for possible target leakage."
                        )
                    })

            # -------------------------------------------------
            # Very high correlation
            # -------------------------------------------------
            elif abs_corr >= 0.98:

                warnings.append({
                    "feature": col,
                    "type": "potential_target_leakage",
                    "severity": "high",
                    "value": round(corr, 4),
                    "message": (
                        f"Feature '{col}' has a very high correlation "
                        f"({round(corr, 4)}) with target '{target_column}'. "
                        f"Investigate whether this feature contains information "
                        f"derived from the target."
                    )
                })

            # -------------------------------------------------
            # Strong but potentially legitimate relationship
            # -------------------------------------------------
            elif abs_corr >= 0.95:

                warnings.append({
                    "feature": col,
                    "type": "strong_predictive_relationship",
                    "severity": "info",
                    "value": round(corr, 4),
                    "message": (
                        f"Feature '{col}' has a strong correlation "
                        f"({round(corr, 4)}) with target '{target_column}'. "
                        f"This may be a useful predictive feature. "
                        f"Review it for leakage before deployment."
                    )
                })

    # ---------------------------------------------------------
    # 2. Feature-name similarity
    # ---------------------------------------------------------
    target_name = target_column.lower().strip()

    for col in df.columns:
        if col == target_column:
            continue

        col_name = col.lower().strip()

        # Ignore very short names to avoid accidental matches.
        if len(col_name) <= 3:
            continue

        # Exact normalized name match is highly suspicious.
        if col_name == target_name:
            warnings.append({
                "feature": col,
                "type": "name_similarity",
                "severity": "high",
                "message": (
                    f"Feature name '{col}' exactly matches the target name "
                    f"'{target_column}'. Check for accidental duplication."
                )
            })

        # Target embedded in a longer feature name.
        elif target_name in col_name:
            warnings.append({
                "feature": col,
                "type": "name_similarity",
                "severity": "medium",
                "message": (
                    f"Feature name '{col}' contains the target name "
                    f"'{target_column}'. Review whether this feature was derived "
                    f"from the target."
                )
            })

    # ---------------------------------------------------------
    # 3. Sort by severity
    # ---------------------------------------------------------
    severity_order = {
        "high": 0,
        "medium": 1,
        "info": 2
    }

    warnings.sort(
        key=lambda item: severity_order.get(item.get("severity", "info"), 3)
    )

    return {
        "warnings": warnings,
        "disclaimer": (
            "These are heuristic signals and do not prove data leakage. "
            "Strong correlations can represent legitimate predictive relationships."
        )
    }

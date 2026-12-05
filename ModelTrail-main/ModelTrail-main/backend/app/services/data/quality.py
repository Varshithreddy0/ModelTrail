import pandas as pd

def analyze_quality(file_path: str, ext: str, target_column: str = None) -> dict:
    """
    Perform data quality checks on the dataset.
    """
    if ext == 'csv':
        df = pd.read_csv(file_path)
    else:
        df = pd.read_parquet(file_path)
        
    quality = {
        "duplicate_rows": int(df.duplicated().sum()),
        "constant_columns": [],
        "high_cardinality_columns": [],
        "missing_values_summary": {}
    }
    
    total_rows = len(df)
    
    for col in df.columns:
        col_data = df[col]
        
        # Missing values
        null_cnt = int(col_data.isnull().sum())
        if null_cnt > 0:
            quality["missing_values_summary"][col] = null_cnt
            
        # Constant columns
        unique_cnt = int(col_data.nunique(dropna=True))
        if unique_cnt <= 1:
            quality["constant_columns"].append(col)
            
        # High cardinality (categorical mostly, checking if >90% unique and not numeric continuous)
        if not pd.api.types.is_numeric_dtype(col_data) and total_rows > 0:
            if (unique_cnt / total_rows) > 0.9:
                quality["high_cardinality_columns"].append(col)
                
    # Target Class Imbalance (only if target is provided and categorical/discrete)
    if target_column and target_column in df.columns:
        target_data = df[target_column]
        if not pd.api.types.is_numeric_dtype(target_data) or target_data.nunique() < 20: # heuristic for classification
            val_counts = target_data.value_counts(normalize=True)
            if not val_counts.empty:
                min_class_ratio = val_counts.min()
                if min_class_ratio < 0.1: # Less than 10%
                    quality["class_imbalance"] = {
                        "detected": True,
                        "minority_class_ratio": round(float(min_class_ratio), 4),
                        "message": f"Severe class imbalance detected. Minority class is {round(min_class_ratio*100, 2)}%."
                    }
                else:
                    quality["class_imbalance"] = {"detected": False}
                    
    return quality

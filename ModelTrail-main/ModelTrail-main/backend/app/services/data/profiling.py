import pandas as pd
import numpy as np

def generate_profile(file_path: str, ext: str) -> dict:
    """
    Generate dataset profiling metadata safely.
    """
    if ext == 'csv':
        df = pd.read_csv(file_path)
    else:
        df = pd.read_parquet(file_path)
        
    profile = {}
    total_rows = len(df)
    
    for col in df.columns:
        col_data = df[col]
        dtype = str(col_data.dtype)
        null_count = int(col_data.isnull().sum())
        null_percent = round((null_count / total_rows) * 100, 2) if total_rows > 0 else 0
        
        # Calculate unique count avoiding NaN issues
        unique_count = int(col_data.nunique(dropna=True))
        unique_percent = round((unique_count / total_rows) * 100, 2) if total_rows > 0 else 0
        
        col_profile = {
            "type": dtype,
            "null_count": null_count,
            "null_percent": null_percent,
            "unique_count": unique_count,
            "unique_percent": unique_percent,
            "sample_values": col_data.dropna().head(5).astype(str).tolist()
        }
        
        if pd.api.types.is_numeric_dtype(col_data):
            # Numeric stats
            col_profile["min"] = float(col_data.min()) if not pd.isna(col_data.min()) else None
            col_profile["max"] = float(col_data.max()) if not pd.isna(col_data.max()) else None
            col_profile["mean"] = float(col_data.mean()) if not pd.isna(col_data.mean()) else None
            col_profile["median"] = float(col_data.median()) if not pd.isna(col_data.median()) else None
            col_profile["std"] = float(col_data.std()) if not pd.isna(col_data.std()) else None
        else:
            # Categorical stats
            freq = col_data.value_counts().head(5)
            col_profile["top_values"] = freq.index.astype(str).tolist()
            col_profile["top_frequencies"] = freq.tolist()
            
        profile[col] = col_profile
        
    return profile

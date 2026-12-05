import os
import uuid
import pandas as pd
from fastapi import UploadFile, HTTPException
from backend.app.core.config import settings

# Ensure data/raw exists
DATA_DIR = os.path.join(settings.ROOT_DIR, "data", "raw")
os.makedirs(DATA_DIR, exist_ok=True)

MAX_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

async def process_upload(file: UploadFile) -> dict:
    """
    Validates, saves, and parses basic metadata for an uploaded dataset.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename missing")

    # Validate extension
    ext = file.filename.split('.')[-1].lower()
    if ext not in ['csv', 'parquet']:
        raise HTTPException(status_code=415, detail=f"Unsupported file format: {ext}. Only CSV and Parquet are supported.")

    # Generate safe unique filename
    safe_id = str(uuid.uuid4())
    safe_filename = f"{safe_id}.{ext}"
    file_path = os.path.join(DATA_DIR, safe_filename)

    # Read file and enforce size limit
    file_size = 0
    with open(file_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024): # 1MB chunks
            file_size += len(chunk)
            if file_size > MAX_SIZE_BYTES:
                os.remove(file_path)
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds maximum upload size of {settings.MAX_UPLOAD_SIZE_MB} MB"
                )
            buffer.write(chunk)
            
    if file_size == 0:
        os.remove(file_path)
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Validate content readability with Pandas
    try:
        if ext == 'csv':
            # read only a sample to get columns/types fast, or read full for row count?
            # V1: 50MB max is small enough to load fully into memory for basic shape
            df = pd.read_csv(file_path)
        else:
            df = pd.read_parquet(file_path)
    except Exception as e:
        os.remove(file_path)
        raise HTTPException(status_code=400, detail=f"Failed to parse {ext.upper()} file: {str(e)}")

    row_count, col_count = df.shape
    columns = {col: str(dtype) for col, dtype in df.dtypes.items()}

    # Also run basic profile here per the workflow:
    # basic schema/profile -> basic quality analysis -> persist
    # But those will be called from the endpoint router.
    
    return {
        "id": safe_id,
        "original_filename": file.filename,
        "storage_path": file_path,
        "file_format": ext,
        "file_size": file_size,
        "row_count": row_count,
        "column_count": col_count,
        "detected_columns": columns
    }

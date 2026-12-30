"""
Dataset management API: upload, inspect, preview, delete.
"""
import os
import uuid
import shutil
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.db.models import Dataset, User
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.exceptions import DatasetValidationError
from app.core.logging import logger
from app.services.automl.data_inspector import DataInspector
from app.api.v1.schemas import DatasetUploadResponse, DatasetInspectResponse

router = APIRouter()
settings = get_settings()


def validate_csv(file: UploadFile) -> None:
    """Validate uploaded file is a safe CSV."""
    if not file.filename.endswith(".csv"):
        raise DatasetValidationError("Only CSV files are allowed")

    # Check file size
    file.file.seek(0, 2)
    size_mb = file.file.tell() / (1024 * 1024)
    file.file.seek(0)

    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise DatasetValidationError(f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")

    # Basic content validation
    try:
        sample = pd.read_csv(file.file, nrows=5)
        file.file.seek(0)
        if sample.empty or sample.shape[1] < 2:
            raise DatasetValidationError("CSV must have at least 2 columns and 1 row")
    except Exception as e:
        raise DatasetValidationError(f"Invalid CSV format: {str(e)}")


@router.post("/upload", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Upload and validate a CSV dataset."""
    validate_csv(file)

    # Generate unique filename
    file_uuid = str(uuid.uuid4())
    safe_filename = f"{file_uuid}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Read dataset for metadata
    df = pd.read_csv(file_path)

    # Calculate metadata
    file_size = os.path.getsize(file_path)
    memory_usage = df.memory_usage(deep=True).sum() / (1024 * 1024)

    # Detect column types
    inspector = DataInspector()
    column_types = inspector.infer_column_types(df)
    missing = df.isnull().sum().to_dict()
    duplicates = df.duplicated().sum()

    # Create preview (first 5 rows)
    preview = df.head(5).fillna("").to_dict(orient="records")

    # Save to database
    db_dataset = Dataset(
        name=file.filename.replace(".csv", ""),
        filename=file.filename,
        file_path=file_path,
        file_size_bytes=file_size,
        rows=len(df),
        columns=len(df.columns),
        column_types=column_types,
        missing_values=missing,
        duplicate_rows=int(duplicates),
        memory_usage_mb=round(memory_usage, 2),
        preview=preview,
        user_id=current_user.id
    )
    db.add(db_dataset)
    db.commit()
    db.refresh(db_dataset)

    logger.info(f"Dataset uploaded: {db_dataset.name} ({db_dataset.rows}x{db_dataset.columns})")

    return db_dataset


@router.get("/", response_model=List[DatasetUploadResponse])
async def list_datasets(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all datasets for current user."""
    datasets = db.query(Dataset).filter(Dataset.user_id == current_user.id).offset(skip).limit(limit).all()
    return datasets


@router.get("/{dataset_id}/inspect", response_model=DatasetInspectResponse)
async def inspect_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Deep inspection of dataset with statistics and suggestions."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.user_id == current_user.id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = pd.read_csv(dataset.file_path)
    inspector = DataInspector()

    result = inspector.full_inspection(df)
    result["suggested_problem_type"] = inspector.suggest_problem_type(df)
    result["suggested_target"] = inspector.suggest_target_column(df)

    return result


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete a dataset and its file."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.user_id == current_user.id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if os.path.exists(dataset.file_path):
        os.remove(dataset.file_path)

    db.delete(dataset)
    db.commit()
    logger.info(f"Dataset deleted: {dataset_id}")
    return None

"""
Trained model API: list, get details, download, delete.
"""
import os
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
from typing import Optional

from app.db.session import get_db
from app.db.models import Model, User
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.api.v1.schemas import ModelResponse

router = APIRouter()
settings = get_settings()


@router.get("/", response_model=List[ModelResponse])
async def list_models(
    experiment_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all trained models, optionally filtered by experiment."""
    query = db.query(Model).join(Model.experiment).filter(
        Model.experiment.has(user_id=current_user.id)
    )

    if experiment_id:
        query = query.filter(Model.experiment_id == experiment_id)

    models = query.offset(skip).limit(limit).all()
    return models


@router.get("/{model_id}", response_model=ModelResponse)
async def get_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get detailed information about a trained model."""
    model = db.query(Model).join(Model.experiment).filter(
        Model.id == model_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    return model


@router.get("/{model_id}/download")
async def download_model(
    model_id: int,
    format: str = "joblib",  # joblib, pkl, onnx
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Download trained model in specified format."""
    model = db.query(Model).join(Model.experiment).filter(
        Model.id == model_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    if format == "onnx" and model.onnx_path and os.path.exists(model.onnx_path):
        return FileResponse(model.onnx_path, filename=f"{model.name}.onnx")
    elif model.file_path and os.path.exists(model.file_path):
        ext = "joblib" if model.file_path.endswith(".joblib") else "pkl"
        return FileResponse(model.file_path, filename=f"{model.name}.{ext}")
    else:
        raise HTTPException(status_code=404, detail="Model file not found")


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete a trained model."""
    model = db.query(Model).join(Model.experiment).filter(
        Model.id == model_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    if model.file_path and os.path.exists(model.file_path):
        os.remove(model.file_path)

    db.delete(model)
    db.commit()
    return None

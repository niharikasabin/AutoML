"""
Model deployment API: create deployment, manage endpoints.
"""
import uuid
import os
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.db.models import Deployment, Model, User
from app.core.security import get_current_active_user
from app.api.v1.schemas import DeploymentCreate, DeploymentResponse

router = APIRouter()


@router.post("/", response_model=DeploymentResponse, status_code=status.HTTP_201_CREATED)
async def create_deployment(
    deploy_data: DeploymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Deploy a trained model as a REST API endpoint."""
    model = db.query(Model).join(Model.experiment).filter(
        Model.id == deploy_data.model_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    api_key = f"ak_{uuid.uuid4().hex}"

    deployment = Deployment(
        name=deploy_data.name,
        model_id=deploy_data.model_id,
        endpoint_url=f"/api/v1/predictions/{model.id}/predict",
        api_key=api_key,
        status="active"
    )

    db.add(deployment)
    db.commit()
    db.refresh(deployment)

    return deployment


@router.get("/", response_model=List[DeploymentResponse])
async def list_deployments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all deployments for current user."""
    deployments = db.query(Deployment).join(Deployment.model).join(Model.experiment).filter(
        Model.experiment.has(user_id=current_user.id)
    ).all()
    return deployments


@router.delete("/{deployment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_deployment(
    deployment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete a deployment."""
    deployment = db.query(Deployment).join(Deployment.model).join(Model.experiment).filter(
        Deployment.id == deployment_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    db.delete(deployment)
    db.commit()
    return None

"""
Experiment API: create, run, monitor, and manage AutoML experiments.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import get_db
from app.db.models import Experiment, Dataset, User, ModelStatus
from app.core.security import get_current_active_user
from app.core.logging import logger
from app.api.v1.schemas import ExperimentCreate, ExperimentResponse, TrainingProgress
from app.services.automl.engine import AutoMLEngine

router = APIRouter()


@router.post("/", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(
    exp_data: ExperimentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Create and start a new AutoML experiment."""
    # Verify dataset exists
    dataset = db.query(Dataset).filter(
        Dataset.id == exp_data.dataset_id,
        Dataset.user_id == current_user.id
    ).first()

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    # Create experiment record
    experiment = Experiment(
        name=exp_data.name,
        dataset_id=exp_data.dataset_id,
        user_id=current_user.id,
        target_column=exp_data.target_column,
        problem_type=exp_data.problem_type,
        status=ModelStatus.PENDING,
        training_config={
            "test_size": exp_data.test_size,
            "max_trials": exp_data.max_trials,
            "timeout_minutes": exp_data.timeout_minutes,
            "models": exp_data.models,
            "feature_engineering": exp_data.feature_engineering,
            "hyperparameter_tuning": exp_data.hyperparameter_tuning,
            "explainability": exp_data.explainability
        }
    )
    db.add(experiment)
    db.commit()
    db.refresh(experiment)

    logger.info(f"Experiment created: {experiment.name} (ID: {experiment.id})")

    # Start training in background
    background_tasks.add_task(run_automl_training, experiment.id, db)

    return experiment


async def run_automl_training(experiment_id: int, db: Session):
    """Background task to run AutoML training pipeline."""
    # Create new session for background task
    from app.db.session import SessionLocal
    db = SessionLocal()

    try:
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        if not experiment:
            return

        experiment.status = ModelStatus.TRAINING
        experiment.started_at = datetime.utcnow()
        db.commit()

        # Initialize engine and run
        engine = AutoMLEngine(experiment, db)
        results = engine.run()

        experiment.status = ModelStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        experiment.metrics = results.get("best_metrics")
        experiment.leaderboard = results.get("leaderboard")
        experiment.best_model_id = results.get("best_model_id")
        db.commit()

        logger.info(f"Experiment completed: {experiment_id}")

    except Exception as e:
        experiment.status = ModelStatus.FAILED
        experiment.error_message = str(e)
        db.commit()
        logger.error(f"Experiment failed: {experiment_id} - {str(e)}")
    finally:
        db.close()


@router.get("/", response_model=List[ExperimentResponse])
async def list_experiments(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all experiments for current user."""
    experiments = db.query(Experiment).filter(
        Experiment.user_id == current_user.id
    ).order_by(Experiment.created_at.desc()).offset(skip).limit(limit).all()
    return experiments


@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get experiment details including results."""
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id,
        Experiment.user_id == current_user.id
    ).first()

    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    return experiment


@router.get("/{experiment_id}/progress")
async def get_experiment_progress(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get real-time training progress (polling endpoint)."""
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id,
        Experiment.user_id == current_user.id
    ).first()

    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    # Progress is stored in training_config or derived from status
    progress = experiment.training_config.get("progress", {}) if experiment.training_config else {}

    return TrainingProgress(
        experiment_id=experiment_id,
        status=experiment.status.value,
        current_step=progress.get("current_step", "Initializing"),
        progress_percentage=progress.get("percentage", 0),
        current_model=progress.get("current_model"),
        best_score=progress.get("best_score"),
        message=progress.get("message")
    )


@router.delete("/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete an experiment and all associated models."""
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id,
        Experiment.user_id == current_user.id
    ).first()

    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    db.delete(experiment)
    db.commit()
    return None

"""
Celery tasks for background AutoML processing.
"""
from app.core.celery import celery_app
from app.core.logging import logger


@celery_app.task(bind=True, max_retries=3)
def train_model_task(self, experiment_id: int):
    """Celery task to run AutoML training in background."""
    from app.db.session import SessionLocal
    from app.db.models import Experiment
    from app.services.automl.engine import AutoMLEngine

    db = SessionLocal()
    try:
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        if not experiment:
            logger.error(f"Experiment {experiment_id} not found")
            return {"status": "failed", "error": "Experiment not found"}

        engine = AutoMLEngine(experiment, db)
        results = engine.run()

        return {
            "status": "completed",
            "experiment_id": experiment_id,
            "best_model_id": results.get("best_model_id"),
            "leaderboard_size": len(results.get("leaderboard", []))
        }
    except Exception as exc:
        logger.error(f"Training task failed: {exc}")
        self.retry(exc=exc, countdown=60)
    finally:
        db.close()

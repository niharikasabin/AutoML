"""
Core AutoML Engine: Orchestrates the entire ML pipeline.
Data loading -> Cleaning -> Feature Engineering -> Training -> Evaluation -> Selection.
"""
import os
import time
import json
import joblib
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
from sklearn.model_selection import train_test_split
import mlflow
import mlflow.sklearn

from app.core.config import get_settings
from app.core.logging import logger
from app.core.exceptions import TrainingError
from app.db.models import Experiment, Model, ModelStatus, ProblemType
from app.services.automl.data_inspector import DataInspector
from app.services.automl.data_cleaner import DataCleaner
from app.services.feature_engineering.engineer import FeatureEngineer
from app.services.training.trainer import ModelTrainer
from app.services.evaluation.evaluator import ModelEvaluator
from app.services.explainability.explainer import ModelExplainer
from app.services.deployment.predictor import ModelPredictor

settings = get_settings()


class AutoMLEngine:
    """Production AutoML engine with full pipeline automation."""

    def __init__(self, experiment: Experiment, db_session):
        self.experiment = experiment
        self.db = db_session
        self.dataset = experiment.dataset
        self.config = experiment.training_config or {}

        # Initialize components
        self.inspector = DataInspector()
        self.cleaner = DataCleaner()
        self.engineer = FeatureEngineer(config={
            "feature_selection": self.config.get("feature_engineering", True),
            "polynomial_features": False,
            "pca": False,
            "scaler": "robust"
        })
        self.trainer = ModelTrainer(config={
            "max_trials": self.config.get("max_trials", 50),
            "cv_folds": settings.CV_FOLDS,
            "timeout": self.config.get("timeout_minutes", 60) * 60,
            "models": self.config.get("models"),
            "hyperparameter_tuning": self.config.get("hyperparameter_tuning", True)
        })
        self.evaluator = ModelEvaluator()
        self.explainer = ModelExplainer()

        self.results = {
            "models": [],
            "leaderboard": [],
            "best_model_id": None,
            "best_metrics": {},
            "preprocessing_steps": [],
            "feature_engineering_steps": []
        }

    def update_progress(self, step: str, percentage: float, message: str = "", 
                       current_model: Optional[str] = None, best_score: Optional[float] = None):
        """Update experiment progress in database."""
        if not self.experiment.training_config:
            self.experiment.training_config = {}

        self.experiment.training_config["progress"] = {
            "current_step": step,
            "percentage": percentage,
            "message": message,
            "current_model": current_model,
            "best_score": best_score
        }
        self.db.commit()

    def run(self) -> Dict[str, Any]:
        """Execute complete AutoML pipeline."""
        start_time = time.time()

        try:
            # 1. Load data
            self.update_progress("Loading Data", 5, "Reading dataset from storage...")
            df = pd.read_csv(self.dataset.file_path)

            # 2. Detect/Set problem type
            self.update_progress("Problem Detection", 10, "Analyzing target variable...")
            if self.experiment.problem_type:
                problem_type = self.experiment.problem_type.value
            else:
                problem_type = self.inspector.suggest_problem_type(df, self.experiment.target_column)
                self.experiment.problem_type = ProblemType(problem_type)
                self.db.commit()

            # 3. Split features and target
            target_col = self.experiment.target_column
            if target_col not in df.columns:
                raise TrainingError(f"Target column '{target_col}' not found in dataset")

            X = df.drop(columns=[target_col])
            y = df[target_col]

            # 4. Data cleaning
            self.update_progress("Data Cleaning", 20, "Removing duplicates, handling missing values...")
            X_clean = self.cleaner.clean(X, target_col=None)
            self.results["preprocessing_steps"] = self.cleaner.get_cleaning_report()

            # 5. Feature engineering
            self.update_progress("Feature Engineering", 35, "Encoding, scaling, selecting features...")
            X_processed, y_processed = self.engineer.fit_transform(X_clean, y, problem_type)
            self.results["feature_engineering_steps"] = self.engineer.engineering_log

            # 6. Train/Test split
            test_size = self.config.get("test_size", 0.2)
            X_train, X_test, y_train, y_test = train_test_split(
                X_processed, y_processed, test_size=test_size, 
                random_state=settings.RANDOM_STATE, stratify=y if "classification" in problem_type else None
            )

            # 7. Model training
            self.update_progress("Model Training", 50, "Training multiple algorithms with hyperparameter tuning...")

            with mlflow.start_run(experiment_id=self._get_or_create_experiment()):
                mlflow.log_param("dataset", self.dataset.name)
                mlflow.log_param("target", target_col)
                mlflow.log_param("problem_type", problem_type)
                mlflow.log_param("rows", len(df))
                mlflow.log_param("features_after_engineering", X_processed.shape[1])

                trained_models = self.trainer.train(
                    X_train, y_train, X_test, y_test, 
                    problem_type, 
                    progress_callback=self.update_progress
                )

            # 8. Evaluation
            self.update_progress("Evaluation", 85, "Calculating metrics and generating visualizations...")

            for model_result in trained_models:
                model_record = self._save_model_record(model_result)
                self.results["models"].append(model_record)

                # Evaluate
                eval_results = self.evaluator.evaluate(
                    model_result["model"], X_test, y_test, problem_type
                )
                model_record.metrics = eval_results["metrics"]
                model_record.confusion_matrix = eval_results.get("confusion_matrix")
                model_record.roc_curve = eval_results.get("roc_curve")
                model_record.precision_recall_curve = eval_results.get("precision_recall_curve")
                self.db.commit()

                # Explainability
                if self.config.get("explainability", True):
                    explanation = self.explainer.explain(
                        model_result["model"], X_test, y_test, 
                        problem_type, feature_names=X_processed.columns.tolist()
                    )
                    model_record.feature_importance = explanation.get("feature_importance")
                    model_record.shap_values = explanation.get("shap_summary")
                    self.db.commit()

            # 9. Build leaderboard and select best
            self.update_progress("Finalizing", 95, "Building leaderboard and selecting best model...")
            self._build_leaderboard()
            self._select_best_model()

            # 10. Save preprocessing pipeline
            self._save_pipeline()

            total_time = time.time() - start_time
            self.update_progress("Completed", 100, f"AutoML completed in {total_time:.1f}s")

            logger.info(f"AutoML experiment {self.experiment.id} completed in {total_time:.1f}s")

            return self.results

        except Exception as e:
            logger.error(f"AutoML pipeline failed: {str(e)}", exc_info=True)
            raise TrainingError(f"Training failed: {str(e)}")

    def _get_or_create_experiment(self) -> str:
        """Get or create MLflow experiment."""
        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
        exp = mlflow.get_experiment_by_name(settings.MLFLOW_EXPERIMENT_NAME)
        if exp is None:
            return mlflow.create_experiment(settings.MLFLOW_EXPERIMENT_NAME)
        return exp.experiment_id

    def _save_model_record(self, model_result: Dict[str, Any]) -> Model:
        """Save trained model to database and filesystem."""
        # Save model file
        model_filename = f"model_{self.experiment.uuid}_{model_result['name']}.joblib"
        model_path = os.path.join(settings.MODELS_DIR, model_filename)
        os.makedirs(settings.MODELS_DIR, exist_ok=True)
        joblib.dump(model_result["model"], model_path)

        # Calculate model size
        model_size_mb = os.path.getsize(model_path) / (1024 * 1024)

        # Create DB record
        db_model = Model(
            name=model_result["name"],
            algorithm=model_result["algorithm"],
            library=model_result.get("library", "sklearn"),
            status=ModelStatus.COMPLETED,
            file_path=model_path,
            hyperparameters=model_result.get("hyperparameters", {}),
            training_time_seconds=model_result.get("training_time", 0),
            inference_time_ms=model_result.get("inference_time", 0),
            model_size_mb=round(model_size_mb, 2),
            cv_scores=model_result.get("cv_scores", {}),
            experiment_id=self.experiment.id
        )
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)

        return db_model

    def _build_leaderboard(self):
        """Create model comparison leaderboard."""
        leaderboard = []
        for model in self.results["models"]:
            metrics = model.metrics or {}
            entry = {
                "model_id": model.id,
                "name": model.name,
                "algorithm": model.algorithm,
                "training_time": model.training_time_seconds,
                "inference_time": model.inference_time_ms,
                "model_size_mb": model.model_size_mb,
                "metrics": metrics
            }

            # Primary metric for ranking
            if "classification" in self.experiment.problem_type.value:
                entry["primary_score"] = metrics.get("f1", metrics.get("accuracy", 0))
            else:
                entry["primary_score"] = metrics.get("r2", metrics.get("rmse", 0))
                if "rmse" in metrics:
                    entry["primary_score"] = -entry["primary_score"]  # Lower is better

            leaderboard.append(entry)

        # Sort by primary score descending
        leaderboard.sort(key=lambda x: x["primary_score"], reverse=True)

        # Add ranks
        for i, entry in enumerate(leaderboard):
            entry["rank"] = i + 1

        self.results["leaderboard"] = leaderboard
        self.experiment.leaderboard = leaderboard
        self.db.commit()

    def _select_best_model(self):
        """Select and mark the best performing model."""
        if not self.results["leaderboard"]:
            return

        best_entry = self.results["leaderboard"][0]
        best_model_id = best_entry["model_id"]

        # Mark as best
        best_model = self.db.query(Model).filter(Model.id == best_model_id).first()
        if best_model:
            best_model.is_best = True
            self.experiment.best_model_id = best_model_id
            self.results["best_model_id"] = best_model_id
            self.results["best_metrics"] = best_model.metrics
            self.db.commit()

    def _save_pipeline(self):
        """Save complete preprocessing pipeline alongside best model."""
        if not self.experiment.best_model_id:
            return

        best_model = self.db.query(Model).filter(Model.id == self.experiment.best_model_id).first()
        if not best_model:
            return

        pipeline_path = best_model.file_path.replace(".joblib", "_pipeline.joblib")
        pipeline = {
            "cleaner": self.cleaner,
            "engineer": self.engineer,
            "target_column": self.experiment.target_column,
            "problem_type": self.experiment.problem_type.value
        }
        joblib.dump(pipeline, pipeline_path)
        logger.info(f"Pipeline saved to {pipeline_path}")

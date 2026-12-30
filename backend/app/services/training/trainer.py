"""
Model training service with automatic algorithm selection and Optuna hyperparameter tuning.
Supports classification and regression with 15+ algorithms.
"""
import time
import warnings
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Callable
from sklearn.model_selection import cross_val_score, StratifiedKFold, KFold
from sklearn.preprocessing import LabelEncoder
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.ensemble import (
    RandomForestClassifier, RandomForestRegressor,
    GradientBoostingClassifier, GradientBoostingRegressor,
    AdaBoostClassifier, AdaBoostRegressor,
    ExtraTreesClassifier, ExtraTreesRegressor
)
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.svm import SVC, SVR
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.naive_bayes import GaussianNB
import optuna
import xgboost as xgb
import lightgbm as lgb
from catboost import CatBoostClassifier, CatBoostRegressor

from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()
warnings.filterwarnings("ignore")
optuna.logging.set_verbosity(optuna.logging.WARNING)


class ModelTrainer:
    """Production model trainer with parallel training and hyperparameter optimization."""

    CLASSIFICATION_MODELS = {
        "LogisticRegression": LogisticRegression,
        "RandomForest": RandomForestClassifier,
        "ExtraTrees": ExtraTreesClassifier,
        "DecisionTree": DecisionTreeClassifier,
        "SVM": SVC,
        "KNN": KNeighborsClassifier,
        "NaiveBayes": GaussianNB,
        "GradientBoosting": GradientBoostingClassifier,
        "AdaBoost": AdaBoostClassifier,
        "XGBoost": xgb.XGBClassifier,
        "LightGBM": lgb.LGBMClassifier,
        "CatBoost": CatBoostClassifier,
        "MLP": MLPClassifier
    }

    REGRESSION_MODELS = {
        "LinearRegression": LinearRegression,
        "Ridge": Ridge,
        "Lasso": Lasso,
        "ElasticNet": ElasticNet,
        "DecisionTree": DecisionTreeRegressor,
        "RandomForest": RandomForestRegressor,
        "ExtraTrees": ExtraTreesRegressor,
        "GradientBoosting": GradientBoostingRegressor,
        "AdaBoost": AdaBoostRegressor,
        "SVM": SVR,
        "KNN": KNeighborsRegressor,
        "XGBoost": xgb.XGBRegressor,
        "LightGBM": lgb.LGBMRegressor,
        "CatBoost": CatBoostRegressor,
        "MLP": MLPRegressor
    }

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.max_trials = self.config.get("max_trials", 50)
        self.cv_folds = self.config.get("cv_folds", 5)
        self.timeout = self.config.get("timeout", 3600)
        self.selected_models = self.config.get("models")
        self.hyperparameter_tuning = self.config.get("hyperparameter_tuning", True)
        self.results = []

    def train(self, X_train: pd.DataFrame, y_train: pd.Series, 
              X_test: pd.DataFrame, y_test: pd.Series,
              problem_type: str,
              progress_callback: Optional[Callable] = None) -> List[Dict[str, Any]]:
        """Train all models with optional hyperparameter tuning."""

        # Encode target if categorical
        le = None
        if problem_type in ["binary_classification", "multiclass_classification"]:
            if y_train.dtype == "object":
                le = LabelEncoder()
                y_train = pd.Series(le.fit_transform(y_train), index=y_train.index)
                y_test = pd.Series(le.transform(y_test), index=y_test.index)

        # Select model classes
        if "classification" in problem_type:
            model_pool = self.CLASSIFICATION_MODELS
            cv = StratifiedKFold(n_splits=self.cv_folds, shuffle=True, random_state=settings.RANDOM_STATE)
            scoring = "f1_weighted"
        else:
            model_pool = self.REGRESSION_MODELS
            cv = KFold(n_splits=self.cv_folds, shuffle=True, random_state=settings.RANDOM_STATE)
            scoring = "neg_mean_squared_error"

        # Filter models if specified
        if self.selected_models:
            model_pool = {k: v for k, v in model_pool.items() if k in self.selected_models}

        models_to_train = list(model_pool.items())
        total_models = len(models_to_train)

        trained_models = []

        for i, (name, ModelClass) in enumerate(models_to_train):
            try:
                if progress_callback:
                    progress = 50 + (i / total_models) * 30
                    progress_callback(
                        "Model Training", progress, 
                        f"Training {name}...", 
                        current_model=name
                    )

                logger.info(f"Training {name}...")
                start_time = time.time()

                if self.hyperparameter_tuning and name not in ["LinearRegression", "NaiveBayes"]:
                    model, hyperparams = self._tune_hyperparameters(
                        name, ModelClass, X_train, y_train, cv, scoring, problem_type
                    )
                else:
                    model = ModelClass()
                    hyperparams = {}

                # Final fit on full training data
                model.fit(X_train, y_train)

                # Cross-validation scores
                cv_scores = cross_val_score(model, X_train, y_train, cv=cv, scoring=scoring, n_jobs=-1)

                # Inference time
                inference_start = time.time()
                _ = model.predict(X_test.head(100))
                inference_time = (time.time() - inference_start) / min(100, len(X_test)) * 1000

                training_time = time.time() - start_time

                result = {
                    "name": name,
                    "algorithm": name,
                    "library": self._get_library(name),
                    "model": model,
                    "hyperparameters": hyperparams,
                    "cv_scores": {
                        "mean": float(np.mean(cv_scores)),
                        "std": float(np.std(cv_scores)),
                        "scores": cv_scores.tolist()
                    },
                    "training_time": round(training_time, 2),
                    "inference_time": round(inference_time, 4)
                }

                trained_models.append(result)
                logger.info(f"{name} trained in {training_time:.1f}s, CV score: {np.mean(cv_scores):.4f}")

            except Exception as e:
                logger.error(f"Failed to train {name}: {str(e)}")
                continue

        return trained_models

    def _tune_hyperparameters(self, name: str, ModelClass, X_train, y_train, cv, scoring, problem_type):
        """Use Optuna for hyperparameter optimization."""

        def objective(trial):
            params = self._get_search_space(trial, name, problem_type)
            model = ModelClass(**params)
            scores = cross_val_score(model, X_train, y_train, cv=cv, scoring=scoring, n_jobs=-1)
            return np.mean(scores)

        study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=settings.RANDOM_STATE))
        study.optimize(objective, n_trials=min(self.max_trials, 20), timeout=self.timeout / len(self.CLASSIFICATION_MODELS), show_progress_bar=False)

        best_params = study.best_params
        model = ModelClass(**best_params)

        return model, best_params

    def _get_search_space(self, trial, name: str, problem_type: str) -> Dict[str, Any]:
        """Define hyperparameter search spaces for each algorithm."""

        if name == "LogisticRegression":
            return {
                "C": trial.suggest_float("C", 0.01, 10.0, log=True),
                "max_iter": 1000,
                "n_jobs": -1
            }
        elif name == "RandomForest":
            return {
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "max_depth": trial.suggest_int("max_depth", 3, 20),
                "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
                "n_jobs": -1,
                "random_state": settings.RANDOM_STATE
            }
        elif name == "ExtraTrees":
            return {
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "max_depth": trial.suggest_int("max_depth", 3, 20),
                "n_jobs": -1,
                "random_state": settings.RANDOM_STATE
            }
        elif name == "GradientBoosting":
            return {
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3),
                "max_depth": trial.suggest_int("max_depth", 3, 10),
                "random_state": settings.RANDOM_STATE
            }
        elif name == "XGBoost":
            return {
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "max_depth": trial.suggest_int("max_depth", 3, 10),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3),
                "subsample": trial.suggest_float("subsample", 0.6, 1.0),
                "random_state": settings.RANDOM_STATE,
                "verbosity": 0,
                "n_jobs": -1
            }
        elif name == "LightGBM":
            return {
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "max_depth": trial.suggest_int("max_depth", 3, 10),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3),
                "num_leaves": trial.suggest_int("num_leaves", 20, 150),
                "verbose": -1,
                "random_state": settings.RANDOM_STATE,
                "n_jobs": -1
            }
        elif name == "CatBoost":
            return {
                "iterations": trial.suggest_int("iterations", 50, 300),
                "depth": trial.suggest_int("depth", 3, 10),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3),
                "verbose": False,
                "random_state": settings.RANDOM_STATE
            }
        elif name == "SVM":
            return {
                "C": trial.suggest_float("C", 0.1, 100.0, log=True),
                "kernel": trial.suggest_categorical("kernel", ["rbf", "linear"]),
                "probability": True if "classification" in problem_type else False
            }
        elif name == "KNN":
            return {
                "n_neighbors": trial.suggest_int("n_neighbors", 3, 20),
                "weights": trial.suggest_categorical("weights", ["uniform", "distance"]),
                "n_jobs": -1
            }
        elif name == "MLP":
            return {
                "hidden_layer_sizes": trial.suggest_categorical("hidden_layer_sizes", [(50,), (100,), (50, 50)]),
                "alpha": trial.suggest_float("alpha", 0.0001, 0.1, log=True),
                "learning_rate_init": trial.suggest_float("learning_rate_init", 0.001, 0.1, log=True),
                "max_iter": 500,
                "early_stopping": True,
                "random_state": settings.RANDOM_STATE
            }
        elif name == "Ridge":
            return {"alpha": trial.suggest_float("alpha", 0.01, 10.0, log=True)}
        elif name == "Lasso":
            return {"alpha": trial.suggest_float("alpha", 0.001, 1.0, log=True), "max_iter": 2000}
        elif name == "ElasticNet":
            return {
                "alpha": trial.suggest_float("alpha", 0.001, 1.0, log=True),
                "l1_ratio": trial.suggest_float("l1_ratio", 0.1, 0.9),
                "max_iter": 2000
            }
        elif name == "DecisionTree":
            return {
                "max_depth": trial.suggest_int("max_depth", 3, 20),
                "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
                "random_state": settings.RANDOM_STATE
            }
        elif name == "AdaBoost":
            return {
                "n_estimators": trial.suggest_int("n_estimators", 50, 300),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 1.0),
                "random_state": settings.RANDOM_STATE
            }
        else:
            return {}

    def _get_library(self, name: str) -> str:
        """Get library name for a model."""
        libraries = {
            "XGBoost": "xgboost",
            "LightGBM": "lightgbm",
            "CatBoost": "catboost"
        }
        return libraries.get(name, "sklearn")

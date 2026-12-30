"""
Application configuration using Pydantic Settings.
Production-ready configuration management.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "AutoML Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    # Security
    SECRET_KEY: str = os.urandom(32).hex()
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Database
    DATABASE_URL: str = "sqlite:///./automl.db"
    # For PostgreSQL: postgresql://user:password@localhost/automl

    # File Storage
    UPLOAD_DIR: str = "uploads"
    MODELS_DIR: str = "saved_models"
    REPORTS_DIR: str = "reports"
    EXPERIMENTS_DIR: str = "experiments"
    MAX_UPLOAD_SIZE_MB: int = 500

    # ML Configuration
    MAX_TRIALS: int = 100
    CV_FOLDS: int = 5
    RANDOM_STATE: int = 42
    N_JOBS: int = -1
    TIMEOUT_SECONDS: int = 3600

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    # MLflow
    MLFLOW_TRACKING_URI: str = "file:./experiments/mlruns"
    MLFLOW_EXPERIMENT_NAME: str = "automl_experiments"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance for dependency injection."""
    return Settings()

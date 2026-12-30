"""
Pydantic schemas for API request/response validation.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# Auth Schemas
class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


# Dataset Schemas
class DatasetUploadResponse(BaseModel):
    id: int
    uuid: str
    name: str
    rows: int
    columns: int
    file_size_mb: float
    preview: List[Dict[str, Any]]
    column_types: Dict[str, str]
    missing_values: Dict[str, int]
    duplicate_rows: int
    created_at: datetime


class DatasetInspectRequest(BaseModel):
    target_column: Optional[str] = None


class DatasetInspectResponse(BaseModel):
    rows: int
    columns: int
    column_types: Dict[str, str]
    memory_usage_mb: float
    missing_values: Dict[str, int]
    missing_percentage: Dict[str, float]
    duplicate_rows: int
    numeric_summary: Dict[str, Dict[str, float]]
    categorical_summary: Dict[str, Dict[str, Any]]
    correlation_matrix: Optional[Dict[str, Dict[str, float]]]
    class_distribution: Optional[Dict[str, int]]
    suggested_problem_type: Optional[str]
    suggested_target: Optional[str]


# Experiment Schemas
class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    dataset_id: int
    target_column: str
    problem_type: Optional[str] = None  # auto-detect if null
    test_size: float = Field(default=0.2, ge=0.1, le=0.5)
    max_trials: Optional[int] = Field(default=50, ge=10, le=500)
    timeout_minutes: Optional[int] = Field(default=60, ge=5, le=300)
    models: Optional[List[str]] = None  # null = all models
    feature_engineering: bool = True
    hyperparameter_tuning: bool = True
    explainability: bool = True


class ExperimentResponse(BaseModel):
    id: int
    uuid: str
    name: str
    status: str
    problem_type: Optional[str]
    target_column: str
    metrics: Optional[Dict[str, Any]]
    leaderboard: Optional[List[Dict[str, Any]]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class TrainingProgress(BaseModel):
    experiment_id: int
    status: str
    current_step: str
    progress_percentage: float
    current_model: Optional[str]
    best_score: Optional[float]
    message: Optional[str]


# Model Schemas
class ModelResponse(BaseModel):
    id: int
    uuid: str
    name: str
    algorithm: str
    status: str
    metrics: Optional[Dict[str, Any]]
    hyperparameters: Optional[Dict[str, Any]]
    feature_importance: Optional[Dict[str, float]]
    training_time_seconds: Optional[float]
    inference_time_ms: Optional[float]
    model_size_mb: Optional[float]
    is_best: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Prediction Schemas
class PredictionRequest(BaseModel):
    data: Dict[str, Any]  # Single record prediction


class BatchPredictionRequest(BaseModel):
    dataset_id: int  # Upload CSV then predict


class PredictionResponse(BaseModel):
    prediction: Any
    probability: Optional[Dict[str, float]]
    explanation: Optional[Dict[str, Any]]
    model_id: int
    created_at: datetime


# Deployment Schemas
class DeploymentCreate(BaseModel):
    model_id: int
    name: str


class DeploymentResponse(BaseModel):
    id: int
    uuid: str
    name: str
    endpoint_url: str
    status: str
    api_key: str
    request_count: int
    created_at: datetime

    class Config:
        from_attributes = True


# Report Schemas
class ReportGenerateRequest(BaseModel):
    experiment_id: int
    format: str = Field(default="pdf", pattern="^(pdf|html|json)$")

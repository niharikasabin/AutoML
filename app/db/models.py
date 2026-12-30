"""
SQLAlchemy ORM models for the AutoML platform.
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, JSON, ForeignKey, Enum
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from app.db.session import Base


class UserRole(str, PyEnum):
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class ProblemType(str, PyEnum):
    BINARY_CLASSIFICATION = "binary_classification"
    MULTICLASS_CLASSIFICATION = "multiclass_classification"
    REGRESSION = "regression"


class ModelStatus(str, PyEnum):
    PENDING = "pending"
    TRAINING = "training"
    COMPLETED = "completed"
    FAILED = "failed"
    DEPLOYED = "deployed"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    datasets = relationship("Dataset", back_populates="owner")
    experiments = relationship("Experiment", back_populates="owner")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size_bytes = Column(Integer)
    rows = Column(Integer)
    columns = Column(Integer)
    column_types = Column(JSON)
    missing_values = Column(JSON)
    duplicate_rows = Column(Integer, default=0)
    memory_usage_mb = Column(Float)
    target_column = Column(String(255))
    problem_type = Column(Enum(ProblemType))
    preview = Column(JSON)
    summary_stats = Column(JSON)
    correlation_matrix = Column(JSON)
    class_distribution = Column(JSON)
    is_processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.id"))

    owner = relationship("User", back_populates="datasets")
    experiments = relationship("Experiment", back_populates="dataset")


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    status = Column(Enum(ModelStatus), default=ModelStatus.PENDING)
    problem_type = Column(Enum(ProblemType))
    target_column = Column(String(255))
    metrics = Column(JSON)
    best_model_id = Column(Integer, ForeignKey("models.id"), nullable=True)
    leaderboard = Column(JSON)
    preprocessing_steps = Column(JSON)
    feature_engineering_steps = Column(JSON)
    training_config = Column(JSON)
    error_message = Column(Text)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.id"))
    dataset_id = Column(Integer, ForeignKey("datasets.id"))

    owner = relationship("User", back_populates="experiments")
    dataset = relationship("Dataset", back_populates="experiments")
    models = relationship("Model", back_populates="experiment", foreign_keys="Model.experiment_id")
    best_model = relationship("Model", foreign_keys=[best_model_id])


class Model(Base):
    __tablename__ = "models"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    algorithm = Column(String(100), nullable=False)
    library = Column(String(50))
    status = Column(Enum(ModelStatus), default=ModelStatus.PENDING)
    file_path = Column(String(500))
    onnx_path = Column(String(500))
    metrics = Column(JSON)
    hyperparameters = Column(JSON)
    feature_importance = Column(JSON)
    shap_values = Column(JSON)
    confusion_matrix = Column(JSON)
    roc_curve = Column(JSON)
    precision_recall_curve = Column(JSON)
    learning_curve = Column(JSON)
    training_time_seconds = Column(Float)
    inference_time_ms = Column(Float)
    model_size_mb = Column(Float)
    memory_usage_mb = Column(Float)
    cv_scores = Column(JSON)
    is_best = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    experiment_id = Column(Integer, ForeignKey("experiments.id"))

    experiment = relationship("Experiment", back_populates="models", foreign_keys=[experiment_id])
    deployments = relationship("Deployment", back_populates="model")


class Deployment(Base):
    __tablename__ = "deployments"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    endpoint_url = Column(String(500))
    status = Column(String(50), default="active")
    api_key = Column(String(255))
    request_count = Column(Integer, default=0)
    last_used_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    model_id = Column(Integer, ForeignKey("models.id"))

    model = relationship("Model", back_populates="deployments")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    input_data = Column(JSON)
    prediction = Column(JSON)
    probability = Column(JSON)
    explanation = Column(JSON)
    model_id = Column(Integer, ForeignKey("models.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

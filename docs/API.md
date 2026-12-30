# API Documentation

## Authentication

### POST /api/v1/auth/signup
Register a new user.

**Request Body:**
```json
{
  "email": "user@example.com",
  "username": "username",
  "password": "password123",
  "full_name": "Full Name"
}
```

### POST /api/v1/auth/login
Login and receive JWT tokens.

**Request Body (form-data):**
- username: string
- password: string

## Datasets

### POST /api/v1/datasets/upload
Upload a CSV dataset.

**Request:** Multipart form with `file` field.

### GET /api/v1/datasets/
List all datasets.

### GET /api/v1/datasets/{id}/inspect
Get detailed dataset inspection.

## Experiments

### POST /api/v1/experiments/
Create and start a new AutoML experiment.

**Request Body:**
```json
{
  "name": "Experiment Name",
  "dataset_id": 1,
  "target_column": "target",
  "problem_type": "binary_classification",
  "test_size": 0.2,
  "max_trials": 50,
  "feature_engineering": true,
  "hyperparameter_tuning": true,
  "explainability": true
}
```

### GET /api/v1/experiments/{id}/progress
Get real-time training progress.

## Models

### GET /api/v1/models/
List trained models.

### GET /api/v1/models/{id}/download
Download model file.

## Predictions

### POST /api/v1/predictions/{model_id}/predict
Make a single prediction.

**Request Body:**
```json
{
  "data": {
    "feature1": 1.0,
    "feature2": 2.0
  }
}
```

## Deployments

### POST /api/v1/deployments/
Deploy a model.

**Request Body:**
```json
{
  "model_id": 1,
  "name": "Production API"
}
```

## Reports

### POST /api/v1/reports/generate
Generate experiment report.

**Request Body:**
```json
{
  "experiment_id": 1,
  "format": "pdf"
}
```

# Architecture Documentation

## System Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │────▶│   NGINX     │────▶│  Frontend   │
│  (Browser)  │     │  (Proxy)    │     │  (Next.js)  │
└─────────────┘     └─────────────┘     └─────────────┘
                                               │
                                               ▼
                                        ┌─────────────┐
                                        │   Backend   │
                                        │  (FastAPI)  │
                                        └─────────────┘
                                               │
                    ┌──────────────────────────┼──────────────────────────┐
                    │                          │                          │
                    ▼                          ▼                          ▼
            ┌─────────────┐          ┌─────────────┐          ┌─────────────┐
            │  PostgreSQL │          │    Redis    │          │   MLflow    │
            │  (Database) │          │   (Cache)   │          │  (Tracking) │
            └─────────────┘          └─────────────┘          └─────────────┘
                    │
                    ▼
            ┌─────────────┐
            │   Celery    │
            │   Worker    │
            └─────────────┘
```

## Data Flow

1. **Upload**: CSV → Backend → Validation → Storage → PostgreSQL metadata
2. **Inspection**: Load CSV → Pandas analysis → Statistics → Response
3. **Training**: Queue task → Celery worker → AutoML pipeline → Save results
4. **Prediction**: Load model + pipeline → Preprocess → Predict → Explain
5. **Deployment**: Model artifact → API endpoint → NGINX routing

## AutoML Pipeline

```
Raw Data
    │
    ▼
Data Inspector ──▶ Column types, stats, correlations
    │
    ▼
Data Cleaner ────▶ Missing values, outliers, duplicates
    │
    ▼
Feature Engineer ─▶ Encoding, scaling, selection, PCA
    │
    ▼
Problem Detector ─▶ Classification / Regression
    │
    ▼
Model Trainer ────▶ 15+ algorithms + Optuna tuning
    │
    ▼
Evaluator ────────▶ Metrics, curves, matrices
    │
    ▼
Explainer ────────▶ SHAP, importance, text
    │
    ▼
Leaderboard ──────▶ Ranked comparison
    │
    ▼
Best Model ───────▶ Save + Deploy
```

## Security

- JWT authentication with refresh tokens
- Role-based access control (RBAC)
- Input validation and sanitization
- File upload validation (CSV only, size limits)
- Rate limiting via NGINX
- SQL injection prevention (SQLAlchemy ORM)
- XSS protection (React escaping)

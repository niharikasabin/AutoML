# AutoML Platform

A **production-ready**, ML-based AutoML platform that allows users to upload datasets and automatically builds the best machine learning model without requiring coding knowledge.


## Python Version Compatibility

**Python 3.13 is fully supported.** All dependencies have been pinned to versions with pre-built wheels for Python 3.13 (no compilation needed).

If you are on macOS or Linux with Python 3.13, simply run:
```bash
pip install -r backend/requirements.txt
```

No additional build tools (gcc, XCode, etc.) are required.

## Features

- **Automatic Data Inspection**: Column types, missing values, duplicates, outliers, correlations
- **Automatic Data Cleaning**: Missing value imputation, outlier handling, constant/ID column removal
- **Automatic Problem Detection**: Binary/Multi-class Classification or Regression
- **Feature Engineering**: Encoding, scaling, polynomial features, feature selection, PCA
- **15+ ML Algorithms**: Logistic Regression, Random Forest, XGBoost, LightGBM, CatBoost, Neural Networks, SVM, KNN, and more
- **Hyperparameter Optimization**: Optuna with Bayesian optimization, early stopping, cross-validation
- **Model Evaluation**: Comprehensive metrics, confusion matrix, ROC curves, precision-recall curves
- **Explainable AI**: SHAP values, feature importance, human-readable explanations
- **Model Deployment**: One-click REST API deployment with Swagger docs
- **Batch Predictions**: Upload CSV and get predictions
- **Experiment Tracking**: MLflow integration
- **Comprehensive Reports**: PDF, HTML, JSON export
- **Modern UI**: Dark mode, responsive, glassmorphism design

## Architecture

```
AutoML-Platform/
├── frontend/          # Next.js 14 + React + TypeScript + TailwindCSS
├── backend/           # FastAPI + SQLAlchemy + Scikit-Learn
├── docker/            # Docker & Docker Compose configs
├── docs/              # Documentation
└── tests/             # Integration tests
```

## Tech Stack

**Backend:**
- Python 3.11, FastAPI, Uvicorn
- Scikit-Learn, XGBoost, LightGBM, CatBoost
- Optuna (hyperparameter optimization)
- SHAP (explainability)
- MLflow (experiment tracking)
- SQLAlchemy, PostgreSQL/SQLite
- Celery, Redis (background tasks)
- JWT Authentication

**Frontend:**
- Next.js 14, React 18, TypeScript
- TailwindCSS, Framer Motion
- Recharts (visualizations)
- Zustand (state management)
- React Query (data fetching)

**Infrastructure:**
- Docker & Docker Compose
- NGINX (reverse proxy)
- GitHub Actions CI/CD
- PostgreSQL, Redis, MLflow

## Quick Start

### Prerequisites
- **Python 3.13** (download from [python.org](https://www.python.org/downloads/))
- Node.js 20+
- OR: Docker & Docker Compose

### Option 1: One-Command Setup (macOS/Linux)

```bash
cd AutoML-Platform
./setup.sh
```

Then start the backend:
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Option 2: One-Command Setup (Windows)

Double-click `setup.bat` or run in Command Prompt:
```cmd
cd AutoML-Platform
setup.bat
```

Then start the backend:
```cmd
cd backend
venv\Scripts\activate.bat
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Option 3: Manual Setup

**Backend:**
```bash
cd backend

# IMPORTANT: Upgrade pip first to avoid compilation errors
pip install --upgrade pip setuptools wheel

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies (uses pre-built wheels only)
pip install --prefer-binary -r requirements.txt

# Setup environment
cp .env.example .env

# Initialize database
python -c "from app.db.session import init_db; init_db()"

# Start server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

### Option 4: Docker (Recommended for Production)

```bash
cd docker
docker-compose up -d
```

Then open:
- App: `http://localhost`
- API Docs: `http://localhost/api/docs`
- MLflow: `http://localhost:5000`

## API Documentation

Once running, access interactive API documentation at:
- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`

## Authentication

The platform uses JWT-based authentication with role-based access control:
- **Admin**: Full access to all features and user management
- **User**: Standard access to datasets, experiments, and deployments
- **Guest**: Limited access (view-only)

## AutoML Pipeline

1. **Upload CSV** → Automatic validation and preview
2. **Data Inspection** → Column types, statistics, correlations
3. **Data Cleaning** → Missing values, duplicates, outliers
4. **Feature Engineering** → Encoding, scaling, selection
5. **Problem Detection** → Auto-detect classification/regression
6. **Model Training** → 15+ algorithms with Optuna tuning
7. **Evaluation** → Metrics, confusion matrix, ROC curves
8. **Explainability** → SHAP values and feature importance
9. **Leaderboard** → Compare all models side-by-side
10. **Deployment** → One-click REST API
11. **Reporting** → Download PDF/HTML/JSON reports

## Project Structure

```
backend/
├── app/
│   ├── api/v1/           # REST API routes
│   ├── core/             # Config, security, logging, exceptions
│   ├── db/               # Database models and sessions
│   ├── services/
│   │   ├── automl/       # Core AutoML engine
│   │   ├── feature_engineering/  # Feature engineering pipeline
│   │   ├── training/     # Model training with Optuna
│   │   ├── evaluation/   # Model evaluation metrics
│   │   ├── explainability/  # SHAP explanations
│   │   ├── deployment/   # Model deployment & prediction
│   │   └── reports/      # Report generation
│   └── utils/            # Helper utilities
├── tests/                # Unit and integration tests
└── main.py              # Application entry point

frontend/
├── app/                  # Next.js app router
├── components/           # Reusable UI components
├── hooks/               # Custom React hooks
├── lib/                 # API client and utilities
└── types/               # TypeScript type definitions
```

## Testing

```bash
# Backend tests
cd backend
pytest tests/ -v --cov=app --cov-report=html

# Frontend tests
cd frontend
npm run lint
npm run type-check
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | `sqlite:///./automl.db` |
| `SECRET_KEY` | JWT secret key | Auto-generated |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `MLFLOW_TRACKING_URI` | MLflow tracking server | `file:./experiments/mlruns` |
| `MAX_UPLOAD_SIZE_MB` | Max CSV upload size | `500` |
| `MAX_TRIALS` | Optuna trials per model | `100` |

## License

MIT License - See LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Support

For issues and feature requests, please use the GitHub issue tracker.

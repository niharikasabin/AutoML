"""
AutoML Platform - Production-Ready FastAPI Application
Entry point for the backend API server.
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time

from app.core.config import get_settings
from app.core.exceptions import (
    AutoMLException, automl_exception_handler, validation_exception_handler
)
from app.core.logging import logger
from app.db.session import init_db
from app.api.v1 import auth, datasets, experiments, models, predictions, deployments, reports, users

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events: startup and shutdown."""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down application")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Production-Ready ML-Based AutoML Platform API",
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    openapi_url="/api/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Exception handlers
app.add_exception_handler(AutoMLException, automl_exception_handler)
app.add_exception_handler(Exception, lambda req, exc: JSONResponse(
    status_code=500,
    content={"detail": "Internal server error", "error_type": "InternalError"}
))

# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# API Routes
api_prefix = "/api/v1"
app.include_router(auth.router, prefix=f"{api_prefix}/auth", tags=["Authentication"])
app.include_router(users.router, prefix=f"{api_prefix}/users", tags=["Users"])
app.include_router(datasets.router, prefix=f"{api_prefix}/datasets", tags=["Datasets"])
app.include_router(experiments.router, prefix=f"{api_prefix}/experiments", tags=["Experiments"])
app.include_router(models.router, prefix=f"{api_prefix}/models", tags=["Models"])
app.include_router(predictions.router, prefix=f"{api_prefix}/predictions", tags=["Predictions"])
app.include_router(deployments.router, prefix=f"{api_prefix}/deployments", tags=["Deployments"])
app.include_router(reports.router, prefix=f"{api_prefix}/reports", tags=["Reports"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring and load balancers."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }


@app.get("/", tags=["Root"])
async def root():
    """API root with metadata."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/api/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else 4,
        access_log=settings.DEBUG
    )

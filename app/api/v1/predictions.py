"""
Prediction API: single prediction, batch prediction, explanations.
"""
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.db.session import get_db
from app.db.models import Model, Dataset, User
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.exceptions import ModelNotFoundError
from app.api.v1.schemas import PredictionRequest, PredictionResponse, BatchPredictionRequest
from app.services.deployment.predictor import ModelPredictor

router = APIRouter()
settings = get_settings()


@router.post("/{model_id}/predict", response_model=PredictionResponse)
async def predict(
    model_id: int,
    request: PredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Make a single prediction with a deployed model."""
    model = db.query(Model).join(Model.experiment).filter(
        Model.id == model_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not model:
        raise ModelNotFoundError("Model not found")

    if not model.file_path or not os.path.exists(model.file_path):
        raise HTTPException(status_code=404, detail="Model file not available")

    predictor = ModelPredictor(model.file_path)
    result = predictor.predict(request.data, return_explanation=True)

    return PredictionResponse(
        prediction=result["prediction"],
        probability=result.get("probability"),
        explanation=result.get("explanation"),
        model_id=model_id,
        created_at=datetime.utcnow()
    )


@router.post("/{model_id}/batch-predict")
async def batch_predict(
    model_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Batch prediction from uploaded CSV file."""
    model = db.query(Model).join(Model.experiment).filter(
        Model.id == model_id,
        Model.experiment.has(user_id=current_user.id)
    ).first()

    if not model:
        raise ModelNotFoundError("Model not found")

    # Save uploaded file temporarily
    temp_path = os.path.join(settings.UPLOAD_DIR, f"batch_{uuid.uuid4()}.csv")
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        df = pd.read_csv(temp_path)
        predictor = ModelPredictor(model.file_path)
        predictions = predictor.predict_batch(df)

        # Save results
        result_path = temp_path.replace(".csv", "_predictions.csv")
        predictions.to_csv(result_path, index=False)

        return {
            "predictions_count": len(predictions),
            "download_url": f"/api/v1/predictions/download/{os.path.basename(result_path)}",
            "preview": predictions.head(10).to_dict(orient="records")
        }
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

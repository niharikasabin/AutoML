"""
Model predictor for deployed models. Handles preprocessing and prediction.
"""
import joblib
import pandas as pd
import numpy as np
from typing import Dict, Any, Union
import logging

logger = logging.getLogger(__name__)


class ModelPredictor:
    """Production predictor that loads model and preprocessing pipeline."""

    def __init__(self, model_path: str):
        self.model_path = model_path
        self.pipeline_path = model_path.replace(".joblib", "_pipeline.joblib")

        self.model = joblib.load(model_path)
        self.pipeline = None

        if os.path.exists(self.pipeline_path):
            try:
                self.pipeline = joblib.load(self.pipeline_path)
            except Exception as e:
                logger.warning(f"Could not load pipeline: {e}")

    def predict(self, data: Dict[str, Any], return_explanation: bool = False) -> Dict[str, Any]:
        """Make prediction on single record."""
        df = pd.DataFrame([data])

        # Apply preprocessing if available
        if self.pipeline:
            df = self.pipeline["engineer"].transform(df)

        # Ensure numeric
        df = df.apply(pd.to_numeric, errors="coerce").fillna(0)

        prediction = self.model.predict(df)
        result = {"prediction": prediction[0]}

        # Probability for classification
        if hasattr(self.model, "predict_proba"):
            proba = self.model.predict_proba(df)[0]
            classes = self.model.classes_ if hasattr(self.model, "classes_") else range(len(proba))
            result["probability"] = {str(cls): round(float(p), 4) for cls, p in zip(classes, proba)}

        # Explanation
        if return_explanation and self.pipeline:
            from app.services.explainability.explainer import ModelExplainer
            explainer = ModelExplainer()
            explanation = explainer.explain_prediction(
                self.model, df, self.pipeline["engineer"].feature_names
            )
            result["explanation"] = explanation

        return result

    def predict_batch(self, df: pd.DataFrame) -> pd.DataFrame:
        """Make predictions on a batch of records."""
        original_df = df.copy()

        if self.pipeline:
            df = self.pipeline["engineer"].transform(df)

        df = df.apply(pd.to_numeric, errors="coerce").fillna(0)
        predictions = self.model.predict(df)

        result_df = original_df.copy()
        result_df["prediction"] = predictions

        if hasattr(self.model, "predict_proba"):
            proba = self.model.predict_proba(df)
            classes = self.model.classes_ if hasattr(self.model, "classes_") else range(proba.shape[1])
            for i, cls in enumerate(classes):
                result_df[f"probability_{cls}"] = proba[:, i]

        return result_df

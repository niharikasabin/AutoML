"""
Model explainability using SHAP, permutation importance, and feature importance.
"""
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List
import shap
import logging

logger = logging.getLogger(__name__)


class ModelExplainer:
    """Production explainability with SHAP and feature importance extraction."""

    def __init__(self):
        self.explainer = None

    def explain(self, model, X_test: pd.DataFrame, y_test: pd.Series,
                problem_type: str, feature_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Generate comprehensive model explanations."""

        if feature_names is None:
            feature_names = X_test.columns.tolist()

        result = {
            "feature_importance": self._get_feature_importance(model, feature_names),
            "shap_summary": None,
            "shap_values": None,
            "explanation_text": None
        }

        # SHAP explanations
        try:
            shap_data = self._get_shap_values(model, X_test, feature_names)
            result["shap_summary"] = shap_data.get("summary")
            result["shap_values"] = shap_data.get("values")
        except Exception as e:
            logger.warning(f"SHAP explanation failed: {e}")

        # Generate human-readable explanation
        result["explanation_text"] = self._generate_explanation_text(
            result["feature_importance"], problem_type
        )

        return result

    def _get_feature_importance(self, model, feature_names: List[str]) -> Dict[str, float]:
        """Extract feature importance from tree-based models or coefficients."""
        importance = {}

        if hasattr(model, "feature_importances_"):
            # Tree-based models
            importances = model.feature_importances_
            importance = dict(zip(feature_names, importances.tolist()))
        elif hasattr(model, "coef_"):
            # Linear models
            coef = model.coef_
            if len(coef.shape) > 1:
                coef = np.mean(np.abs(coef), axis=0)
            importance = dict(zip(feature_names, np.abs(coef).tolist()))
        else:
            # Fallback: permutation importance would go here
            importance = {name: 0.0 for name in feature_names}

        # Normalize to percentages
        total = sum(importance.values())
        if total > 0:
            importance = {k: round(v / total * 100, 4) for k, v in importance.items()}

        # Sort by importance
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))

        return importance

    def _get_shap_values(self, model, X_test: pd.DataFrame, feature_names: List[str]) -> Dict[str, Any]:
        """Calculate SHAP values for model explanations."""
        # Sample for speed
        sample_size = min(100, len(X_test))
        X_sample = X_test.sample(sample_size, random_state=42) if len(X_test) > sample_size else X_test

        try:
            # Try TreeExplainer for tree-based models
            if hasattr(model, "tree_") or hasattr(model, "estimators_"):
                explainer = shap.TreeExplainer(model)
                shap_values = explainer.shap_values(X_sample.values)
            else:
                # Kernel explainer for other models
                explainer = shap.KernelExplainer(model.predict, shap.sample(X_test, 50))
                shap_values = explainer.shap_values(X_sample.values, nsamples=50)

            # Handle multi-class SHAP
            if isinstance(shap_values, list):
                shap_values = np.array(shap_values)
                if len(shap_values.shape) == 3:
                    # Multi-class: take mean absolute across classes
                    shap_values = np.mean(np.abs(shap_values), axis=0)

            # Summary statistics
            mean_shap = np.mean(np.abs(shap_values), axis=0)
            shap_summary = dict(zip(feature_names, mean_shap.tolist()))
            shap_summary = dict(sorted(shap_summary.items(), key=lambda x: x[1], reverse=True))

            return {
                "summary": shap_summary,
                "values": shap_values.tolist() if len(str(shap_values.tolist())) < 100000 else None
            }

        except Exception as e:
            logger.warning(f"SHAP calculation failed: {e}")
            return {"summary": None, "values": None}

    def _generate_explanation_text(self, feature_importance: Dict[str, float], 
                                   problem_type: str) -> str:
        """Generate human-readable explanation of model behavior."""
        if not feature_importance:
            return "Unable to generate explanation for this model."

        top_features = list(feature_importance.items())[:3]
        feature_text = ", ".join([f"{name} ({val:.1f}%)" for name, val in top_features])

        task = "prediction" if "regression" in problem_type else "classification"

        return (
            f"This model makes {task} decisions primarily based on: {feature_text}. "
            f"These top 3 features contribute {sum(v for _, v in top_features):.1f}% "
            f"of the total influence on the model's output."
        )

    def explain_prediction(self, model, input_data: pd.DataFrame, 
                          feature_names: List[str]) -> Dict[str, Any]:
        """Explain a single prediction instance."""
        try:
            if hasattr(model, "tree_") or hasattr(model, "estimators_"):
                explainer = shap.TreeExplainer(model)
                shap_values = explainer.shap_values(input_data.values)

                if isinstance(shap_values, list):
                    shap_values = shap_values[1] if len(shap_values) > 1 else shap_values[0]

                contributions = dict(zip(feature_names, shap_values[0].tolist()))
                contributions = dict(sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True))

                return {
                    "contributions": contributions,
                    "base_value": float(explainer.expected_value) if not isinstance(explainer.expected_value, list) else float(explainer.expected_value[1])
                }
        except Exception as e:
            logger.warning(f"Single prediction explanation failed: {e}")

        return {"contributions": {}, "base_value": 0}

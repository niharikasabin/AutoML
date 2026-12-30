"""
Comprehensive model evaluation for classification and regression.
Generates metrics, confusion matrices, ROC curves, precision-recall curves.
"""
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, log_loss,
    balanced_accuracy_score, matthews_corrcoef, confusion_matrix,
    mean_absolute_error, mean_squared_error, r2_score, mean_absolute_percentage_error
)
from sklearn.preprocessing import label_binarize
import logging

logger = logging.getLogger(__name__)


class ModelEvaluator:
    """Production model evaluator with comprehensive metrics and visualizations data."""

    def evaluate(self, model, X_test: pd.DataFrame, y_test: pd.Series, 
                 problem_type: str) -> Dict[str, Any]:
        """Evaluate model and return all metrics and visualization data."""

        start_time = pd.Timestamp.now()
        predictions = model.predict(X_test)

        result = {
            "metrics": {},
            "predictions": predictions.tolist(),
            "actual": y_test.tolist()
        }

        if "classification" in problem_type:
            result["metrics"] = self._classification_metrics(model, X_test, y_test, predictions, problem_type)
            result["confusion_matrix"] = self._get_confusion_matrix(y_test, predictions)

            # ROC and PR curves data
            if hasattr(model, "predict_proba"):
                result["roc_curve"] = self._get_roc_curve(model, X_test, y_test, problem_type)
                result["precision_recall_curve"] = self._get_pr_curve(model, X_test, y_test, problem_type)
        else:
            result["metrics"] = self._regression_metrics(y_test, predictions)
            result["residuals"] = (y_test - predictions).tolist()

        result["evaluation_time_ms"] = (pd.Timestamp.now() - start_time).total_seconds() * 1000

        return result

    def _classification_metrics(self, model, X_test, y_test, predictions, problem_type) -> Dict[str, float]:
        """Calculate classification metrics."""
        metrics = {
            "accuracy": round(accuracy_score(y_test, predictions), 4),
            "precision": round(precision_score(y_test, predictions, average="weighted", zero_division=0), 4),
            "recall": round(recall_score(y_test, predictions, average="weighted", zero_division=0), 4),
            "f1": round(f1_score(y_test, predictions, average="weighted", zero_division=0), 4),
            "balanced_accuracy": round(balanced_accuracy_score(y_test, predictions), 4),
            "matthews_correlation": round(matthews_corrcoef(y_test, predictions), 4)
        }

        # ROC AUC (for binary or multiclass with probability support)
        if hasattr(model, "predict_proba"):
            try:
                if problem_type == "binary_classification":
                    proba = model.predict_proba(X_test)[:, 1]
                    metrics["roc_auc"] = round(roc_auc_score(y_test, proba), 4)
                else:
                    proba = model.predict_proba(X_test)
                    metrics["roc_auc"] = round(roc_auc_score(y_test, proba, multi_class="ovr", average="weighted"), 4)

                metrics["log_loss"] = round(log_loss(y_test, proba if problem_type == "binary_classification" else model.predict_proba(X_test)), 4)
            except Exception as e:
                logger.warning(f"Could not calculate ROC AUC: {e}")

        return metrics

    def _regression_metrics(self, y_test, predictions) -> Dict[str, float]:
        """Calculate regression metrics."""
        mae = mean_absolute_error(y_test, predictions)
        mse = mean_squared_error(y_test, predictions)
        rmse = np.sqrt(mse)

        metrics = {
            "mae": round(mae, 4),
            "mse": round(mse, 4),
            "rmse": round(rmse, 4),
            "r2": round(r2_score(y_test, predictions), 4),
            "mape": round(mean_absolute_percentage_error(y_test, predictions), 4)
        }

        return metrics

    def _get_confusion_matrix(self, y_true, y_pred) -> Dict[str, Any]:
        """Generate confusion matrix data."""
        cm = confusion_matrix(y_true, y_pred)
        labels = sorted(list(set(y_true) | set(y_pred)))

        return {
            "matrix": cm.tolist(),
            "labels": labels,
            "true_negatives": int(cm[0, 0]) if len(cm) == 2 else None,
            "false_positives": int(cm[0, 1]) if len(cm) == 2 else None,
            "false_negatives": int(cm[1, 0]) if len(cm) == 2 else None,
            "true_positives": int(cm[1, 1]) if len(cm) == 2 else None
        }

    def _get_roc_curve(self, model, X_test, y_test, problem_type) -> Optional[Dict[str, Any]]:
        """Generate ROC curve data points."""
        try:
            from sklearn.metrics import roc_curve

            if problem_type == "binary_classification":
                proba = model.predict_proba(X_test)[:, 1]
                fpr, tpr, thresholds = roc_curve(y_test, proba)
                return {
                    "fpr": fpr.tolist(),
                    "tpr": tpr.tolist(),
                    "thresholds": thresholds.tolist()
                }
            else:
                # Multiclass ROC
                classes = sorted(set(y_test))
                y_bin = label_binarize(y_test, classes=classes)
                proba = model.predict_proba(X_test)

                roc_data = {}
                for i, cls in enumerate(classes):
                    fpr, tpr, _ = roc_curve(y_bin[:, i], proba[:, i])
                    roc_data[str(cls)] = {"fpr": fpr.tolist(), "tpr": tpr.tolist()}

                return roc_data
        except Exception as e:
            logger.warning(f"ROC curve generation failed: {e}")
            return None

    def _get_pr_curve(self, model, X_test, y_test, problem_type) -> Optional[Dict[str, Any]]:
        """Generate Precision-Recall curve data points."""
        try:
            from sklearn.metrics import precision_recall_curve

            if problem_type == "binary_classification":
                proba = model.predict_proba(X_test)[:, 1]
                precision, recall, thresholds = precision_recall_curve(y_test, proba)
                return {
                    "precision": precision.tolist(),
                    "recall": recall.tolist(),
                    "thresholds": thresholds.tolist()
                }
            else:
                classes = sorted(set(y_test))
                y_bin = label_binarize(y_test, classes=classes)
                proba = model.predict_proba(X_test)

                pr_data = {}
                for i, cls in enumerate(classes):
                    precision, recall, _ = precision_recall_curve(y_bin[:, i], proba[:, i])
                    pr_data[str(cls)] = {"precision": precision.tolist(), "recall": recall.tolist()}

                return pr_data
        except Exception as e:
            logger.warning(f"PR curve generation failed: {e}")
            return None

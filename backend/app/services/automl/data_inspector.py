"""
Automatic dataset inspection and analysis.
Detects column types, missing values, outliers, and suggests problem type.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from scipy import stats
import warnings
warnings.filterwarnings("ignore")


class DataInspector:
    """Production-ready dataset inspector with comprehensive analysis."""

    def __init__(self):
        self.numeric_types = ["int16", "int32", "int64", "float16", "float32", "float64"]

    def infer_column_types(self, df: pd.DataFrame) -> Dict[str, str]:
        """Infer semantic types for each column."""
        types = {}
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                types[col] = "datetime"
            elif pd.api.types.is_numeric_dtype(df[col]):
                # Check if it's actually categorical (few unique values)
                n_unique = df[col].nunique()
                n_total = len(df[col].dropna())
                if n_unique <= 10 and n_total > 20:
                    types[col] = "categorical_numeric"
                else:
                    types[col] = "numeric"
            elif df[col].dtype == "object" or pd.api.types.is_string_dtype(df[col]):
                n_unique = df[col].nunique()
                if n_unique / len(df) > 0.9:
                    types[col] = "text"
                elif n_unique <= 2:
                    types[col] = "binary"
                else:
                    types[col] = "categorical"
            else:
                types[col] = "unknown"
        return types

    def detect_id_columns(self, df: pd.DataFrame) -> List[str]:
        """Detect columns that appear to be ID columns."""
        id_cols = []
        for col in df.columns:
            if col.lower() in ["id", "index", "key", "uuid", "identifier"]:
                id_cols.append(col)
            elif df[col].nunique() == len(df) and df[col].dtype in self.numeric_types:
                id_cols.append(col)
        return id_cols

    def detect_constant_columns(self, df: pd.DataFrame) -> List[str]:
        """Detect columns with only one unique value."""
        return [col for col in df.columns if df[col].nunique(dropna=False) <= 1]

    def detect_high_cardinality(self, df: pd.DataFrame, threshold: float = 0.5) -> List[str]:
        """Detect categorical columns with too many unique values."""
        high_card = []
        for col in df.select_dtypes(include=["object"]).columns:
            if df[col].nunique() / len(df) > threshold:
                high_card.append(col)
        return high_card

    def detect_outliers(self, df: pd.DataFrame, method: str = "iqr") -> Dict[str, List[int]]:
        """Detect outliers in numeric columns using IQR or Z-score."""
        outliers = {}
        numeric_cols = df.select_dtypes(include=self.numeric_types).columns

        for col in numeric_cols:
            if method == "iqr":
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - 1.5 * IQR
                upper = Q3 + 1.5 * IQR
                outlier_idx = df[(df[col] < lower) | (df[col] > upper)].index.tolist()
            else:  # zscore
                z_scores = np.abs(stats.zscore(df[col].dropna()))
                outlier_idx = df[col].dropna()[z_scores > 3].index.tolist()

            if outlier_idx:
                outliers[col] = outlier_idx

        return outliers

    def numeric_summary(self, df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
        """Generate summary statistics for numeric columns."""
        numeric_cols = df.select_dtypes(include=self.numeric_types).columns
        summary = {}
        for col in numeric_cols:
            desc = df[col].describe()
            summary[col] = {
                "count": int(desc["count"]),
                "mean": round(desc["mean"], 4),
                "std": round(desc["std"], 4),
                "min": round(desc["min"], 4),
                "25%": round(desc["25%"], 4),
                "50%": round(desc["50%"], 4),
                "75%": round(desc["75%"], 4),
                "max": round(desc["max"], 4),
                "skewness": round(float(df[col].skew()), 4),
                "kurtosis": round(float(df[col].kurtosis()), 4)
            }
        return summary

    def categorical_summary(self, df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """Generate summary for categorical columns."""
        cat_cols = df.select_dtypes(include=["object"]).columns
        summary = {}
        for col in cat_cols:
            value_counts = df[col].value_counts()
            summary[col] = {
                "unique_count": int(df[col].nunique()),
                "top_values": value_counts.head(5).to_dict(),
                "missing_count": int(df[col].isnull().sum())
            }
        return summary

    def correlation_matrix(self, df: pd.DataFrame) -> Optional[Dict[str, Dict[str, float]]]:
        """Compute correlation matrix for numeric columns."""
        numeric_df = df.select_dtypes(include=self.numeric_types)
        if len(numeric_df.columns) < 2:
            return None
        corr = numeric_df.corr().round(4)
        return corr.to_dict()

    def suggest_target_column(self, df: pd.DataFrame) -> Optional[str]:
        """Suggest the most likely target column based on naming conventions."""
        target_keywords = ["target", "label", "class", "y", "output", "prediction", 
                          "result", "diagnosis", "category", "score", "price", "value"]

        for col in df.columns:
            col_lower = col.lower()
            if any(kw in col_lower for kw in target_keywords):
                return col

        # Fallback: last column is often target
        if len(df.columns) > 1:
            return df.columns[-1]
        return None

    def suggest_problem_type(self, df: pd.DataFrame, target_col: Optional[str] = None) -> Optional[str]:
        """Automatically detect if problem is classification or regression."""
        if target_col is None:
            target_col = self.suggest_target_column(df)

        if target_col is None or target_col not in df.columns:
            return None

        target = df[target_col]

        # If numeric with many unique values -> regression
        if pd.api.types.is_numeric_dtype(target):
            n_unique = target.nunique()
            n_total = len(target.dropna())

            if n_unique <= 10 and n_total > 20:
                if n_unique == 2:
                    return "binary_classification"
                return "multiclass_classification"
            return "regression"
        else:
            # Categorical target
            n_unique = target.nunique()
            if n_unique == 2:
                return "binary_classification"
            return "multiclass_classification"

    def full_inspection(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Complete dataset inspection report."""
        column_types = self.infer_column_types(df)
        missing = df.isnull().sum().to_dict()
        missing_pct = {col: round(missing[col] / len(df) * 100, 2) for col in df.columns}

        return {
            "rows": len(df),
            "columns": len(df.columns),
            "column_types": column_types,
            "memory_usage_mb": round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
            "missing_values": {k: int(v) for k, v in missing.items()},
            "missing_percentage": missing_pct,
            "duplicate_rows": int(df.duplicated().sum()),
            "id_columns": self.detect_id_columns(df),
            "constant_columns": self.detect_constant_columns(df),
            "high_cardinality_columns": self.detect_high_cardinality(df),
            "outliers": {k: len(v) for k, v in self.detect_outliers(df).items()},
            "numeric_summary": self.numeric_summary(df),
            "categorical_summary": self.categorical_summary(df),
            "correlation_matrix": self.correlation_matrix(df)
        }

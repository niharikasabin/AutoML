"""
Automatic data cleaning pipeline.
Handles missing values, duplicates, outliers, and low variance features.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from sklearn.impute import SimpleImputer
from sklearn.feature_selection import VarianceThreshold
import logging

logger = logging.getLogger(__name__)


class DataCleaner:
    """Production data cleaning with automatic strategy selection."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.cleaning_log = []

    def clean(self, df: pd.DataFrame, target_col: Optional[str] = None) -> pd.DataFrame:
        """Run full cleaning pipeline and return cleaned DataFrame."""
        df = df.copy()
        original_shape = df.shape

        # 1. Remove duplicate rows
        df = self.remove_duplicates(df)

        # 2. Handle missing values
        df = self.handle_missing_values(df, target_col)

        # 3. Remove constant columns
        df = self.remove_constant_columns(df, target_col)

        # 4. Remove ID-like columns
        df = self.remove_id_columns(df, target_col)

        # 5. Handle outliers (optional, configurable)
        if self.config.get("handle_outliers", True):
            df = self.handle_outliers(df, target_col)

        # 6. Remove low variance features
        df = self.remove_low_variance(df, target_col)

        logger.info(f"Cleaned dataset: {original_shape} -> {df.shape}")
        self.cleaning_log.append(f"Final shape: {df.shape}")

        return df

    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate rows."""
        n_dupes = df.duplicated().sum()
        if n_dupes > 0:
            df = df.drop_duplicates()
            self.cleaning_log.append(f"Removed {n_dupes} duplicate rows")
            logger.info(f"Removed {n_dupes} duplicate rows")
        return df

    def handle_missing_values(self, df: pd.DataFrame, target_col: Optional[str] = None) -> pd.DataFrame:
        """Impute missing values with automatic strategy selection."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object"]).columns.tolist()

        if target_col and target_col in numeric_cols:
            numeric_cols.remove(target_col)
        if target_col and target_col in categorical_cols:
            categorical_cols.remove(target_col)

        # Numeric: Median imputation (robust to outliers)
        if numeric_cols:
            missing_numeric = df[numeric_cols].isnull().sum()
            cols_to_impute = missing_numeric[missing_numeric > 0].index.tolist()
            if cols_to_impute:
                imputer = SimpleImputer(strategy="median")
                df[cols_to_impute] = imputer.fit_transform(df[cols_to_impute])
                self.cleaning_log.append(f"Imputed missing values in {len(cols_to_impute)} numeric columns using median")

        # Categorical: Mode imputation
        if categorical_cols:
            missing_cat = df[categorical_cols].isnull().sum()
            cols_to_impute = missing_cat[missing_cat > 0].index.tolist()
            if cols_to_impute:
                imputer = SimpleImputer(strategy="most_frequent")
                df[cols_to_impute] = imputer.fit_transform(df[cols_to_impute])
                self.cleaning_log.append(f"Imputed missing values in {len(cols_to_impute)} categorical columns using mode")

        return df

    def remove_constant_columns(self, df: pd.DataFrame, target_col: Optional[str] = None) -> pd.DataFrame:
        """Remove columns with zero variance."""
        cols_to_drop = []
        for col in df.columns:
            if col == target_col:
                continue
            if df[col].nunique(dropna=False) <= 1:
                cols_to_drop.append(col)

        if cols_to_drop:
            df = df.drop(columns=cols_to_drop)
            self.cleaning_log.append(f"Removed {len(cols_to_drop)} constant columns: {cols_to_drop}")
            logger.info(f"Removed constant columns: {cols_to_drop}")

        return df

    def remove_id_columns(self, df: pd.DataFrame, target_col: Optional[str] = None) -> pd.DataFrame:
        """Remove ID-like columns."""
        id_keywords = ["id", "index", "key", "uuid", "identifier", "serial", "no_"]
        cols_to_drop = []

        for col in df.columns:
            if col == target_col:
                continue
            col_lower = col.lower()
            if any(kw in col_lower for kw in id_keywords):
                cols_to_drop.append(col)
            elif df[col].nunique() == len(df) and pd.api.types.is_numeric_dtype(df[col]):
                cols_to_drop.append(col)

        if cols_to_drop:
            df = df.drop(columns=cols_to_drop)
            self.cleaning_log.append(f"Removed {len(cols_to_drop)} ID-like columns: {cols_to_drop}")

        return df

    def handle_outliers(self, df: pd.DataFrame, target_col: Optional[str] = None, method: str = "clip") -> pd.DataFrame:
        """Handle outliers using IQR method. Default: clip to bounds."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col and target_col in numeric_cols:
            numeric_cols.remove(target_col)

        outlier_count = 0
        for col in numeric_cols:
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR

            outliers = ((df[col] < lower) | (df[col] > upper)).sum()
            if outliers > 0:
                outlier_count += outliers
                if method == "clip":
                    df[col] = df[col].clip(lower, upper)
                elif method == "remove":
                    df = df[(df[col] >= lower) & (df[col] <= upper)]

        if outlier_count > 0:
            self.cleaning_log.append(f"Handled {outlier_count} outliers using {method}")

        return df

    def remove_low_variance(self, df: pd.DataFrame, target_col: Optional[str] = None, threshold: float = 0.0) -> pd.DataFrame:
        """Remove numeric features with variance below threshold."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col and target_col in numeric_cols:
            numeric_cols.remove(target_col)

        if len(numeric_cols) < 2:
            return df

        X = df[numeric_cols].fillna(0)
        selector = VarianceThreshold(threshold=threshold)

        try:
            selector.fit(X)
            mask = selector.get_support()
            cols_to_keep = [col for col, keep in zip(numeric_cols, mask) if keep]
            cols_to_drop = [col for col, keep in zip(numeric_cols, mask) if not keep]

            if cols_to_drop:
                df = df.drop(columns=cols_to_drop)
                self.cleaning_log.append(f"Removed {len(cols_to_drop)} low-variance features")
        except Exception as e:
            logger.warning(f"Variance threshold failed: {e}")

        return df

    def get_cleaning_report(self) -> List[str]:
        """Return log of all cleaning operations performed."""
        return self.cleaning_log

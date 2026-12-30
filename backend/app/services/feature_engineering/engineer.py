"""
Automatic feature engineering pipeline.
Encoding, scaling, polynomial features, datetime extraction, text processing.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from sklearn.preprocessing import (
    StandardScaler, MinMaxScaler, RobustScaler, LabelEncoder, OneHotEncoder, OrdinalEncoder
)
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, mutual_info_classif, mutual_info_regression, RFE
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.pipeline import Pipeline
import joblib
import logging

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """Production feature engineering with automatic strategy selection."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.encoders = {}
        self.scalers = {}
        self.pca = None
        self.selector = None
        self.feature_names = []
        self.engineering_log = []

    def fit_transform(self, df: pd.DataFrame, target: pd.Series, 
                     problem_type: str) -> Tuple[pd.DataFrame, pd.Series]:
        """Fit and transform features for training."""
        df = df.copy()
        target = target.copy()

        # 1. Datetime feature extraction
        df = self.extract_datetime_features(df)

        # 2. Text preprocessing (basic)
        df = self.process_text_features(df)

        # 3. Encode categorical features
        df = self.encode_categorical(df, fit=True)

        # 4. Scale numeric features
        df = self.scale_numeric(df, fit=True)

        # 5. Polynomial features (optional)
        if self.config.get("polynomial_features", False):
            df = self.create_polynomial_features(df)

        # 6. Feature selection
        if self.config.get("feature_selection", True):
            df = self.select_features(df, target, problem_type, fit=True)

        # 7. PCA (optional)
        if self.config.get("pca", False):
            df = self.apply_pca(df, fit=True)

        self.feature_names = df.columns.tolist()
        logger.info(f"Feature engineering complete: {df.shape[1]} features")
        return df, target

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform new data using fitted transformers."""
        df = df.copy()
        df = self.extract_datetime_features(df)
        df = self.process_text_features(df)
        df = self.encode_categorical(df, fit=False)
        df = self.scale_numeric(df, fit=False)

        if self.config.get("polynomial_features", False):
            df = self.create_polynomial_features(df)

        if self.config.get("feature_selection", True) and self.selector is not None:
            df = df[self.selector.get_support(indices=False)]

        if self.config.get("pca", False) and self.pca is not None:
            df = pd.DataFrame(self.pca.transform(df), index=df.index)

        # Ensure same columns as training
        for col in self.feature_names:
            if col not in df.columns:
                df[col] = 0
        df = df[self.feature_names]

        return df

    def extract_datetime_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract features from datetime columns."""
        datetime_cols = df.select_dtypes(include=["datetime64"]).columns

        for col in datetime_cols:
            try:
                dt = pd.to_datetime(df[col], errors="coerce")
                df[f"{col}_year"] = dt.dt.year
                df[f"{col}_month"] = dt.dt.month
                df[f"{col}_day"] = dt.dt.day
                df[f"{col}_dayofweek"] = dt.dt.dayofweek
                df[f"{col}_quarter"] = dt.dt.quarter
                df = df.drop(columns=[col])
                self.engineering_log.append(f"Extracted datetime features from {col}")
            except Exception as e:
                logger.warning(f"Failed to extract datetime from {col}: {e}")

        return df

    def process_text_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Basic text preprocessing: length, word count, char count."""
        text_cols = []
        for col in df.columns:
            if df[col].dtype == "object" and df[col].str.len().mean() > 50:
                text_cols.append(col)

        for col in text_cols:
            df[f"{col}_length"] = df[col].astype(str).str.len()
            df[f"{col}_word_count"] = df[col].astype(str).str.split().str.len()
            df = df.drop(columns=[col])
            self.engineering_log.append(f"Processed text features from {col}")

        return df

    def encode_categorical(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """Encode categorical variables with automatic strategy."""
        cat_cols = df.select_dtypes(include=["object"]).columns.tolist()

        for col in cat_cols:
            n_unique = df[col].nunique()

            if n_unique == 2:
                # Binary: Label encoding
                if fit:
                    self.encoders[col] = LabelEncoder()
                    df[col] = self.encoders[col].fit_transform(df[col].astype(str))
                else:
                    if col in self.encoders:
                        # Handle unseen categories
                        df[col] = df[col].astype(str).apply(
                            lambda x: x if x in self.encoders[col].classes_ else self.encoders[col].classes_[0]
                        )
                        df[col] = self.encoders[col].transform(df[col])
                self.engineering_log.append(f"Label encoded {col}")

            elif n_unique <= 10:
                # Low cardinality: One-hot encoding
                if fit:
                    self.encoders[col] = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
                    encoded = self.encoders[col].fit_transform(df[[col]].astype(str))
                    feature_names = [f"{col}_{cat}" for cat in self.encoders[col].categories_[0]]
                    encoded_df = pd.DataFrame(encoded, columns=feature_names, index=df.index)
                    df = pd.concat([df.drop(columns=[col]), encoded_df], axis=1)
                else:
                    if col in self.encoders:
                        encoded = self.encoders[col].transform(df[[col]].astype(str))
                        feature_names = [f"{col}_{cat}" for cat in self.encoders[col].categories_[0]]
                        encoded_df = pd.DataFrame(encoded, columns=feature_names, index=df.index)
                        df = pd.concat([df.drop(columns=[col]), encoded_df], axis=1)
                self.engineering_log.append(f"One-hot encoded {col}")

            else:
                # High cardinality: Ordinal encoding
                if fit:
                    self.encoders[col] = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
                    df[col] = self.encoders[col].fit_transform(df[[col]].astype(str))
                else:
                    if col in self.encoders:
                        df[col] = self.encoders[col].transform(df[[col]].astype(str))
                self.engineering_log.append(f"Ordinal encoded {col}")

        return df

    def scale_numeric(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """Scale numeric features with automatic scaler selection."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if not numeric_cols:
            return df

        # Use RobustScaler by default (handles outliers well)
        scaler_type = self.config.get("scaler", "robust")

        if fit:
            if scaler_type == "standard":
                self.scalers["numeric"] = StandardScaler()
            elif scaler_type == "minmax":
                self.scalers["numeric"] = MinMaxScaler()
            else:
                self.scalers["numeric"] = RobustScaler()

            df[numeric_cols] = self.scalers["numeric"].fit_transform(df[numeric_cols])
            self.engineering_log.append(f"Scaled numeric features using {scaler_type}")
        else:
            if "numeric" in self.scalers:
                df[numeric_cols] = self.scalers["numeric"].transform(df[numeric_cols])

        return df

    def create_polynomial_features(self, df: pd.DataFrame, degree: int = 2) -> pd.DataFrame:
        """Create polynomial interaction features."""
        from sklearn.preprocessing import PolynomialFeatures

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 2 or len(numeric_cols) > 10:  # Limit to prevent explosion
            return df

        poly = PolynomialFeatures(degree=degree, interaction_only=True, include_bias=False)
        poly_features = poly.fit_transform(df[numeric_cols])
        feature_names = poly.get_feature_names_out(numeric_cols)
        poly_df = pd.DataFrame(poly_features, columns=feature_names, index=df.index)

        # Keep only interaction terms (exclude original)
        interaction_cols = [c for c in feature_names if " " in c or "^" in c]
        if interaction_cols:
            df = pd.concat([df, poly_df[interaction_cols]], axis=1)
            self.engineering_log.append(f"Created {len(interaction_cols)} polynomial features")

        return df

    def select_features(self, df: pd.DataFrame, target: pd.Series, 
                       problem_type: str, fit: bool = True, k: int = 50) -> pd.DataFrame:
        """Select top K features using mutual information."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numeric_cols) <= k:
            return df

        X = df[numeric_cols].fillna(0)
        y = target

        if fit:
            k = min(k, len(numeric_cols))
            if problem_type == "regression":
                self.selector = SelectKBest(mutual_info_regression, k=k)
            else:
                self.selector = SelectKBest(mutual_info_classif, k=k)

            self.selector.fit(X, y)
            selected_mask = self.selector.get_support()
            selected_cols = [col for col, keep in zip(numeric_cols, selected_mask) if keep]
            self.engineering_log.append(f"Selected top {len(selected_cols)} features using mutual information")
        else:
            selected_cols = [col for col, keep in zip(numeric_cols, self.selector.get_support()) if keep]

        other_cols = [c for c in df.columns if c not in numeric_cols]
        return df[selected_cols + other_cols]

    def apply_pca(self, df: pd.DataFrame, fit: bool = True, n_components: float = 0.95) -> pd.DataFrame:
        """Apply PCA for dimensionality reduction."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numeric_cols) < 5:
            return df

        X = df[numeric_cols].fillna(0)

        if fit:
            self.pca = PCA(n_components=n_components)
            X_pca = self.pca.fit_transform(X)
            self.engineering_log.append(f"Applied PCA: {len(numeric_cols)} -> {X_pca.shape[1]} components")
        else:
            X_pca = self.pca.transform(X)

        pca_df = pd.DataFrame(X_pca, columns=[f"PC{i+1}" for i in range(X_pca.shape[1])], index=df.index)
        other_cols = [c for c in df.columns if c not in numeric_cols]

        if other_cols:
            return pd.concat([df[other_cols], pca_df], axis=1)
        return pca_df

    def save_transformers(self, path: str) -> None:
        """Save fitted transformers for production use."""
        joblib.dump({
            "encoders": self.encoders,
            "scalers": self.scalers,
            "pca": self.pca,
            "selector": self.selector,
            "feature_names": self.feature_names,
            "config": self.config
        }, path)

    def load_transformers(self, path: str) -> None:
        """Load fitted transformers."""
        data = joblib.load(path)
        self.encoders = data["encoders"]
        self.scalers = data["scalers"]
        self.pca = data["pca"]
        self.selector = data["selector"]
        self.feature_names = data["feature_names"]
        self.config = data["config"]

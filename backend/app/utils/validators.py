"""
Input validation utilities.
"""
import pandas as pd
from typing import List


def validate_csv_content(df: pd.DataFrame) -> List[str]:
    """Validate DataFrame content and return list of issues."""
    issues = []

    if df.empty:
        issues.append("Dataset is empty")

    if len(df.columns) < 2:
        issues.append("Dataset must have at least 2 columns (features + target)")

    if len(df) < 10:
        issues.append("Dataset must have at least 10 rows")

    # Check for completely empty columns
    empty_cols = df.columns[df.isnull().all()].tolist()
    if empty_cols:
        issues.append(f"Completely empty columns: {empty_cols}")

    # Check memory usage
    memory_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
    if memory_mb > 500:
        issues.append(f"Dataset too large: {memory_mb:.1f}MB (max 500MB)")

    return issues

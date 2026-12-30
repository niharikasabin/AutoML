"""
General helper utilities.
"""
import os
import uuid
from typing import Optional


def generate_uuid() -> str:
    """Generate a unique identifier."""
    return str(uuid.uuid4())


def ensure_dir(path: str) -> str:
    """Ensure directory exists and return path."""
    os.makedirs(path, exist_ok=True)
    return path


def format_bytes(size: int) -> str:
    """Format bytes to human readable string."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    return "".join(c for c in filename if c.isalnum() or c in "._-").rstrip()

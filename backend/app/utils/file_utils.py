"""
File Utilities

Helper functions for file handling, type detection, and path management.
"""

import os
import uuid
import mimetypes
from pathlib import Path
from typing import Optional


# Supported file types and their MIME types
SUPPORTED_TYPES = {
    "pdf": ["application/pdf"],
    "docx": ["application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
    "image": ["image/png", "image/jpeg", "image/jpg", "image/tiff", "image/bmp", "image/gif"],
}

# Flatten for easy lookup
ALL_SUPPORTED_MIMES = [mime for mimes in SUPPORTED_TYPES.values() for mime in mimes]


def generate_document_id() -> str:
    """Generate a unique document identifier."""
    return str(uuid.uuid4())


def get_file_type(filename: str, content_type: Optional[str] = None) -> Optional[str]:
    """
    Determine the file type from filename or content type.
    
    Args:
        filename: Original filename with extension
        content_type: MIME type from upload (optional)
    
    Returns:
        File type category ('pdf', 'docx', 'image') or None if unsupported
    """
    # First check by content type if provided
    if content_type:
        for file_type, mimes in SUPPORTED_TYPES.items():
            if content_type in mimes:
                return file_type
    
    # Fall back to extension-based detection
    mime_type, _ = mimetypes.guess_type(filename)
    if mime_type:
        for file_type, mimes in SUPPORTED_TYPES.items():
            if mime_type in mimes:
                return file_type
    
    return None


def is_supported_file(filename: str, content_type: Optional[str] = None) -> bool:
    """Check if a file type is supported for processing."""
    return get_file_type(filename, content_type) is not None


def get_safe_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal and other issues.
    
    Removes directory components and replaces problematic characters.
    """
    # Get just the filename, no directory
    safe_name = os.path.basename(filename)
    
    # Replace potentially problematic characters
    safe_name = safe_name.replace(" ", "_")
    safe_name = "".join(c for c in safe_name if c.isalnum() or c in "._-")
    
    return safe_name


def ensure_directory(path: Path) -> Path:
    """Ensure a directory exists, creating it if necessary."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_file_size_mb(file_path: Path) -> float:
    """Get file size in megabytes."""
    return file_path.stat().st_size / (1024 * 1024)


def clean_temp_files(directory: Path, max_age_hours: int = 24) -> int:
    """
    Remove temporary files older than specified age.
    
    Args:
        directory: Directory to clean
        max_age_hours: Maximum age of files to keep
        
    Returns:
        Number of files removed
    """
    import time
    
    removed_count = 0
    cutoff_time = time.time() - (max_age_hours * 3600)
    
    for file_path in directory.glob("*"):
        if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
            try:
                file_path.unlink()
                removed_count += 1
            except OSError:
                pass  # Skip files that can't be removed
    
    return removed_count

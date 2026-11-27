"""File validation utilities for uploaded research papers."""
import mimetypes
import re
from pathlib import Path


def validate_pdf_file(filename: str, file_content: bytes) -> tuple[bool, str]:
    """Validate that the file is a legitimate PDF.

    Args:
        filename: Original name of the uploaded file.
        file_content: Raw bytes of the file.

    Returns:
        (is_valid, message) tuple.
    """
    if not filename.lower().endswith(".pdf"):
        return False, "Only PDF files are accepted"
    # Check PDF magic bytes (%PDF)
    if len(file_content) < 4 or file_content[:4] != b"%PDF":
        return False, "File does not appear to be a valid PDF"
    return True, "Valid PDF"


def check_file_size(size_bytes: int, max_mb: int = 50) -> tuple[bool, str]:
    """Check whether a file's size is within the allowed limit.

    Args:
        size_bytes: Size of the file in bytes.
        max_mb: Maximum allowed size in megabytes.

    Returns:
        (is_valid, message) tuple.
    """
    max_bytes = max_mb * 1024 * 1024
    if size_bytes > max_bytes:
        return (
            False,
            f"File size {size_bytes / (1024 * 1024):.1f}MB exceeds limit of {max_mb}MB",
        )
    return True, "Size OK"


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename so it is safe to store on disk.

    Args:
        filename: The raw filename provided by the user.

    Returns:
        A sanitized filename ending in ``.pdf``.
    """
    name = Path(filename).stem
    name = re.sub(r"[^\w\-_]", "_", name)
    return f"{name}.pdf"


def is_valid_extension(filename: str) -> bool:
    """Return *True* if *filename* has a ``.pdf`` extension."""
    return filename.lower().endswith(".pdf")

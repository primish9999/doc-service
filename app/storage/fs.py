import os
from app.config import settings

def ensure_dirs():
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

def _abs_path(rel_key: str) -> str:
    return os.path.join(settings.UPLOAD_DIR, rel_key)

def save_bytes(rel_key: str, data: bytes):
    path = _abs_path(rel_key)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)

def file_path_to_url(rel_key: str) -> str:
    # For local dev we use a file:// URL to indicate where it is.
    # Our OCR code downloads bytes via requests, so we’ll intercept file:// in ocr.py.
    return f"file://{os.path.abspath(_abs_path(rel_key))}"

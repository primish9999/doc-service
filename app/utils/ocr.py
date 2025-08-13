import io, os, requests
from pdfminer.high_level import extract_text as pdf_extract_text

def _is_pdf(bytes_header: bytes) -> bool:
    return bytes_header.startswith(b"%PDF")

def _read_file_url(file_url: str) -> bytes:
    # file://<abs path>
    path = file_url.replace("file://", "", 1)
    with open(path, "rb") as f:
        return f.read()

def extract_text_from_url(url: str) -> str:
    data = b""
    if url.startswith("file://"):
        data = _read_file_url(url)
    else:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        data = r.content

    if _is_pdf(data[:4]):
        try:
            return pdf_extract_text(io.BytesIO(data))
        except Exception:
            return ""
    try:
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""

import numpy as np
from openai import OpenAI
from app.config import settings

_client = None
def client():
    global _client
    if _client is None:
        _client = OpenAI()
    return _client

def embed_text(text: str) -> list[float]:
    text = " ".join(text.split())
    resp = client().embeddings.create(
        model=settings.OPENAI_MODEL_EMBED,
        input=text
    )
    return resp.data[0].embedding

def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return -1.0
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return -1.0
    return float(np.dot(va, vb) / denom)

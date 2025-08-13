import os, json, math
from uuid import uuid4
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from sqlalchemy import select
from app.db.session import SessionLocal
from app.db import models as m
from app.storage.fs import ensure_dirs, save_bytes, file_path_to_url
from app.utils.embeddings import embed_text, cosine_similarity
from app.llm.llm import classify_text, extract_structured

router = APIRouter()

@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    ensure_dirs()
    doc_id = str(uuid4())
    filename = file.filename or f"{doc_id}"
    rel_key = f"docs/{doc_id}/{filename}"
    content = await file.read()
    save_bytes(rel_key, content)

    with SessionLocal() as db:
        doc = m.Document(
            id=doc_id,
            filename=filename,
            file_url=file_path_to_url(rel_key),
            mime_type=file.content_type or "application/octet-stream",
            status="uploaded",
        )
        db.add(doc)
        db.commit()

        # Process synchronously (no Celery)
        text = m.safe_extract_text(doc.file_url)
        cls = classify_text(text)
        doc.doc_type = cls.get("doc_type")
        data = extract_structured(text, doc.doc_type or "other")
        extraction = m.Extraction(document_id=doc_id, data=data, confidence=cls.get("confidence"))
        db.add(extraction)

        # Chunk + embed
        from app.utils.chunking import chunk_text
        chunks = chunk_text(text, target_tokens=800, overlap=100)
        for idx, ch in enumerate(chunks):
            emb = embed_text(ch)
            db.add(m.DocumentChunk(document_id=doc_id, chunk_index=idx, content=ch, embedding=emb))

        doc.status = "processed"
        db.commit()

    return {"id": doc_id, "status": "processed", "file_url": file_path_to_url(rel_key)}

@router.get("/documents")
def list_documents(q: Optional[str] = None, doc_type: Optional[str] = None, limit: int = 20, offset: int = 0):
    with SessionLocal() as db:
        stmt = select(m.Document).order_by(m.Document.created_at.desc())
        if doc_type:
            stmt = stmt.where(m.Document.doc_type == doc_type)
        rows = list(db.execute(stmt).scalars())
        items = []
        for r in rows:
            if q and q.lower() not in (r.filename or "").lower():
                continue
            items.append(r.to_dict())
        return items[offset:offset+limit]

@router.get("/documents/{doc_id}")
def get_document(doc_id: str):
    with SessionLocal() as db:
        doc = db.get(m.Document, doc_id)
        if not doc:
            raise HTTPException(404, "Document not found")
        ext = db.execute(
            select(m.Extraction).where(m.Extraction.document_id == doc_id).order_by(m.Extraction.created_at.desc())
        ).scalars().first()
        chunks = db.execute(
            select(m.DocumentChunk).where(m.DocumentChunk.document_id == doc_id).order_by(m.DocumentChunk.chunk_index.asc())
        ).scalars().fetchmany(3)
        return {"document": doc.to_dict(), "extraction": ext.data if ext else None,
                "sample_chunks": [c.content for c in chunks]}

def top_k_chunks(db, query_vec, k=6):
    # simple Python-side nearest neighbors over all chunks (fine for small datasets)
    all_chunks = list(db.execute(select(m.DocumentChunk)).scalars())
    scored = []
    for ch in all_chunks:
        sim = cosine_similarity(query_vec, ch.embedding)
        scored.append((sim, ch))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [ch for _, ch in scored[:k]]

@router.get("/search")
def search(q: str = Query(..., min_length=2), limit: int = 10):
    qvec = embed_text(q)
    with SessionLocal() as db:
        hits = top_k_chunks(db, qvec, k=limit)
        out = []
        for h in hits:
            out.append({"document_id": h.document_id, "snippet": h.content[:160].replace("\n", " ")})
        return out

@router.post("/ask")
def ask(body: dict):
    query = body.get("query", "")
    if not query:
        raise HTTPException(400, "query required")
    qvec = embed_text(query)
    with SessionLocal() as db:
        hits = top_k_chunks(db, qvec, k=6)
        if not hits:
            return {"answer": "I didn't find enough information in the uploaded documents.", "sources": []}
        context_blocks = []
        for r in hits:
            header = f"[doc:{r.document_id} chunk:{r.chunk_index}]"
            context_blocks.append(f"{header}\n{r.content[:1500]}")
        # Use the same prompt pattern
        from openai import OpenAI
        from app.config import settings
        client = OpenAI()
        system = (
            "You answer questions using ONLY the provided document excerpts. "
            "If the answer isn't in the excerpts, say you don't have enough information. "
            "Cite sources by including their [doc:... chunk:...] labels in the answer."
        )
        user = f"Question: {query}\n\nExcerpts:\n" + "\n\n---\n\n".join(context_blocks)
        resp = client.chat.completions.create(
            model=settings.OPENAI_MODEL_GPT,
            messages=[{"role":"system","content":system},{"role":"user","content":user}],
            temperature=0.0
        )
        answer = resp.choices[0].message.content
        # Include a few sources
        sources = [{"document_id": r.document_id, "chunk_index": r.chunk_index} for r in hits[:3]]
        return {"answer": answer, "sources": sources}

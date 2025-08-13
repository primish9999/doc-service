def chunk_text(text: str, target_tokens: int = 800, overlap: int = 100):
    if not text:
        return []
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    cur = []
    length = 0
    for p in paras:
        w = len(p.split())
        length += w
        cur.append(p)
        if length >= target_tokens:
            chunks.append("\n\n".join(cur))
            cur = cur[-1:]
            length = len(cur[0].split()) if cur else 0
    if cur:
        chunks.append("\n\n".join(cur))
    return chunks

import json
from openai import OpenAI
from app.config import settings

client = OpenAI()

SCHEMAS = {
  "invoice": {
    "supplier_name": None,
    "invoice_number": None,
    "invoice_date": None,
    "due_date": None,
    "currency": "USD",
    "subtotal": None,
    "tax": None,
    "total": None,
    "line_items": []
  },
  "purchase_order": {
    "buyer_name": None,
    "po_number": None,
    "po_date": None,
    "currency": "USD",
    "total": None,
    "line_items": []
  }
}

def classify_text(text: str) -> dict:
    prompt = f"""You are a document classifier.
Return JSON with keys: doc_type in ["invoice","purchase_order","receipt","other"] and confidence in [0,1].
TEXT:
{text[:8000]}
"""
    msg = client.chat.completions.create(
        model=settings.OPENAI_MODEL_GPT,
        response_format={"type": "json_object"},
        messages=[{"role":"user","content":prompt}],
        temperature=0.0,
    )
    out = json.loads(msg.choices[0].message.content)
    if out.get("doc_type") not in {"invoice","purchase_order","receipt","other"}:
        out["doc_type"] = "other"
    return out

def extract_structured(text: str, doc_type: str) -> dict:
    if doc_type not in SCHEMAS:
        prompt = f"""Extract obvious key:value fields from the document as JSON.
Return a flat JSON object with string or number values only.
TEXT:
{text[:12000]}
"""
        msg = client.chat.completions.create(
            model=settings.OPENAI_MODEL_GPT,
            response_format={"type":"json_object"},
            messages=[{"role":"user","content":prompt}],
            temperature=0.0,
        )
        return json.loads(msg.choices[0].message.content)

    schema = SCHEMAS[doc_type]
    schema_desc = json.dumps(schema, indent=2)
    prompt = f"""You extract structured fields for a {doc_type}.
Output STRICT JSON matching this shape (null allowed; no extra keys):
{schema_desc}

Rules:
- Dates: YYYY-MM-DD
- Numbers: plain numbers (no currency symbols)
- line_items: include description and amounts when present

TEXT:
{text[:12000]}
"""
    msg = client.chat.completions.create(
        model=settings.OPENAI_MODEL_GPT,
        response_format={"type": "json_object"},
        messages=[{"role":"user","content":prompt}],
        temperature=0.0,
    )
    data = json.loads(msg.choices[0].message.content)
    try:
        if doc_type == "invoice":
            if data.get("total") is not None and data.get("subtotal") is not None:
                if float(data["total"]) < float(data["subtotal"]):
                    data["total"] = float(data["subtotal"])
    except Exception:
        pass
    return data

import re
from collections import Counter

KEYWORDS = {
    "invoice": ["invoice", "bill to", "invoice number", "tax invoice", "subtotal"],
    "resume": ["resume", "curriculum vitae", "work experience", "education", "skills"],
    "contract": ["agreement", "whereas", "party", "terms and conditions", "contract"],
    "purchase_order": ["purchase order", "po number", "ship to", "vendor"],
    "identity_document": ["date of birth", "nationality", "identity", "passport", "driving licence"],
}

def classify_document(text: str) -> tuple[str, float]:
    normalized = text.lower()
    scores = {kind: sum(normalized.count(word) for word in words) for kind, words in KEYWORDS.items()}
    best = max(scores, key=scores.get)
    total = sum(scores.values())
    if scores[best] == 0:
        return "other", 0.25
    confidence = min(0.99, 0.55 + (scores[best] / max(total, 1)) * 0.4)
    return best, round(confidence, 2)

def extract_fields(text: str, document_type: str) -> dict:
    fields = {}
    patterns = {
        "email": r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        "phone": r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)",
        "date": r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|20\d{2}-\d{2}-\d{2})\b",
        "currency_amount": r"(?:₹|INR|USD|\$)\s?[\d,]+(?:\.\d{2})?",
    }
    for key, pattern in patterns.items():
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            fields[key] = list(dict.fromkeys(m.strip() for m in matches))[:10]

    if document_type == "invoice":
        for key, pattern in {
            "invoice_number": r"(?:invoice\s*(?:no|number|#)\s*[:#-]?\s*)([A-Z0-9/-]+)",
            "total": r"(?:grand\s*total|total\s*due|amount\s*due|total)\s*[:₹$-]*\s*([\d,]+(?:\.\d{2})?)",
        }.items():
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                fields[key] = match.group(1)
    if document_type == "purchase_order":
        match = re.search(r"(?:purchase\s*order|po)\s*(?:no|number|#)?\s*[:#-]?\s*([A-Z0-9/-]+)", text, re.I)
        if match:
            fields["purchase_order_number"] = match.group(1)
    if document_type == "resume":
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines:
            fields["possible_name"] = lines[0][:100]
    return fields

def process_text(text: str) -> dict:
    kind, confidence = classify_document(text)
    fields = extract_fields(text, kind)
    status = "needs_review" if confidence < 0.75 or not text.strip() else "processed"
    notes = "OCR/extraction output should be verified by a human." if status == "needs_review" else ""
    return {"document_type": kind, "confidence": confidence, "fields": fields, "status": status, "review_notes": notes}

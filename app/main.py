import json
import uuid
from pathlib import Path
from fastapi import FastAPI, Depends, File, UploadFile, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from app.config import BASE_DIR, UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_MB
from app.database import Base, engine, get_db
from app.models import Document
from app.services.extractor import extract_text
from app.services.processor import process_text
from app.schemas import ReviewUpdate

Base.metadata.create_all(bind=engine)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Intelligent Document Processing System", version="1.0.0",
              description="Upload, classify, extract and review business documents.")
app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    total = db.query(func.count(Document.id)).scalar() or 0
    review = db.query(func.count(Document.id)).filter(Document.status == "needs_review").scalar() or 0
    processed = total - review
    recent = db.query(Document).order_by(desc(Document.created_at)).limit(8).all()
    return templates.TemplateResponse("index.html", {"request": request, "total": total,
        "review": review, "processed": processed, "recent": recent})

@app.post("/api/documents")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    original = Path(file.filename or "document").name
    suffix = Path(original).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    content = await file.read()
    if not content:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds the {MAX_UPLOAD_MB} MB limit.")
    stored = f"{uuid.uuid4().hex}{suffix}"
    path = UPLOAD_DIR / stored
    path.write_bytes(content)
    try:
        text, file_type = extract_text(path)
        result = process_text(text)
    except Exception as exc:
        path.unlink(missing_ok=True)
        raise HTTPException(422, f"Could not process document: {str(exc)[:180]}")
    record = Document(original_filename=original, stored_filename=stored, file_type=file_type,
        status=result["status"], document_type=result["document_type"], confidence=result["confidence"],
        extracted_text=text[:100000], extracted_fields=json.dumps(result["fields"]),
        review_notes=result["review_notes"])
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "filename": original, "document_type": record.document_type,
        "confidence": record.confidence, "status": record.status,
        "extracted_fields": result["fields"], "text_characters": len(text)}

@app.get("/api/documents")
def list_documents(status: str | None = None, document_type: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Document)
    if status:
        query = query.filter(Document.status == status)
    if document_type:
        query = query.filter(Document.document_type == document_type)
    records = query.order_by(desc(Document.created_at)).limit(200).all()
    return [serialize(d) for d in records]

@app.get("/api/documents/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    record = db.get(Document, document_id)
    if not record:
        raise HTTPException(404, "Document not found")
    data = serialize(record)
    data["extracted_text"] = record.extracted_text
    return data

@app.patch("/api/documents/{document_id}/review")
def review_document(document_id: int, update: ReviewUpdate, db: Session = Depends(get_db)):
    record = db.get(Document, document_id)
    if not record:
        raise HTTPException(404, "Document not found")
    payload = update.model_dump(exclude_unset=True)
    if "extracted_fields" in payload and payload["extracted_fields"] is not None:
        record.extracted_fields = json.dumps(payload.pop("extracted_fields"))
    for key, value in payload.items():
        if value is not None:
            setattr(record, key, value)
    if record.status not in {"processed", "needs_review", "reviewed", "failed"}:
        raise HTTPException(400, "Invalid status")
    db.commit()
    db.refresh(record)
    return serialize(record)

@app.get("/api/documents/{document_id}/download")
def download_original(document_id: int, db: Session = Depends(get_db)):
    record = db.get(Document, document_id)
    if not record:
        raise HTTPException(404, "Document not found")
    path = UPLOAD_DIR / record.stored_filename
    if not path.exists():
        raise HTTPException(404, "Stored file not found")
    return FileResponse(path, filename=record.original_filename)

@app.get("/api/health")
def health():
    return {"status": "ok"}

def serialize(record: Document):
    return {"id": record.id, "original_filename": record.original_filename, "file_type": record.file_type,
        "status": record.status, "document_type": record.document_type, "confidence": record.confidence,
        "extracted_fields": json.loads(record.extracted_fields or "{}"),
        "review_notes": record.review_notes, "created_at": record.created_at.isoformat() if record.created_at else None}

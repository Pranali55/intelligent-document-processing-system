from pydantic import BaseModel, ConfigDict

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_filename: str
    file_type: str
    status: str
    document_type: str
    confidence: float
    extracted_fields: str
    review_notes: str
    created_at: str | None = None

class ReviewUpdate(BaseModel):
    document_type: str | None = None
    extracted_fields: dict | None = None
    review_notes: str | None = None
    status: str | None = None

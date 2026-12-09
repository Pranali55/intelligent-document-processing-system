from app.services.processor import classify_document, extract_fields, process_text

def test_invoice_classification():
    kind, confidence = classify_document("TAX INVOICE Invoice Number INV-123 Subtotal Total")
    assert kind == "invoice"
    assert confidence >= 0.55

def test_invoice_fields():
    fields = extract_fields("Invoice Number: INV-123\nGrand Total: 1250.00\nEmail: test@example.com", "invoice")
    assert fields["invoice_number"] == "INV-123"
    assert fields["total"] == "1250.00"
    assert "test@example.com" in fields["email"]

def test_unknown_document_needs_review():
    result = process_text("Some unrelated paragraph.")
    assert result["document_type"] == "other"
    assert result["status"] == "needs_review"

def test_resume_classification():
    kind, _ = classify_document("RESUME\nWork Experience\nEducation\nSkills")
    assert kind == "resume"

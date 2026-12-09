from pathlib import Path
import io

def extract_text(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore"), "text"
    if suffix == ".pdf":
        import fitz
        doc = fitz.open(path)
        return "\n".join(page.get_text("text") for page in doc), "pdf"
    if suffix == ".docx":
        from docx import Document
        doc = Document(path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(paragraphs), "docx"
    if suffix in {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}:
        from PIL import Image
        import pytesseract
        return pytesseract.image_to_string(Image.open(path)), "image"
    raise ValueError("Unsupported file type")

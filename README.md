# Intelligent Document Processing System

A portfolio-ready IDP application built with **Python, FastAPI, SQLAlchemy, SQLite and browser-based dashboard UI**. Upload documents, extract text, classify document type, detect useful fields, and send low-confidence results to a human review queue.

## Features
- Upload PDF, DOCX, TXT and image files (PNG/JPG/TIFF/BMP).
- Text extraction from PDF and DOCX; OCR for images through Tesseract.
- Rule-based document classification: invoice, resume, contract, purchase order, identity document, or other.
- Field extraction for email, phone, dates, currency amounts and selected invoice/PO fields.
- Confidence score and `needs_review` workflow.
- Dashboard, document history, detail view, original-file download and review action.
- REST API and Swagger docs.
- SQLite persistence and Docker support.

## Architecture
`Upload -> File validation -> Text/OCR extraction -> Classification -> Field extraction -> Confidence gate -> SQLite -> Human review`

## Windows setup (PowerShell)
Use Python 3.11 or 3.12 for the smoothest dependency compatibility.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` for the dashboard and `http://127.0.0.1:8000/docs` for API documentation.

If PowerShell blocks activation for this terminal, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### OCR setup for images
Image OCR requires the Tesseract OCR engine installed separately. Install Tesseract for Windows, then add its installation directory to PATH. If needed, configure the executable path in `app/services/extractor.py` with `pytesseract.pytesseract.tesseract_cmd`. PDF/DOCX/TXT processing does not require Tesseract.

## Test
```powershell
pytest -v
```

## Docker
```powershell
docker compose up --build
```
The `./data` folder is mounted so the database and uploaded documents persist.

## API examples
Upload:
```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/documents" -F "file=@sample_data/sample_invoice.txt"
```
List:
```powershell
curl.exe "http://127.0.0.1:8000/api/documents"
```
Get document:
```powershell
curl.exe "http://127.0.0.1:8000/api/documents/1"
```
Mark reviewed:
```powershell
curl.exe -X PATCH "http://127.0.0.1:8000/api/documents/1/review" -H "Content-Type: application/json" -d "{\"status\":\"reviewed\",\"review_notes\":\"Verified\"}"
```



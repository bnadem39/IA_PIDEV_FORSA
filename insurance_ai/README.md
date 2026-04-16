# Credit Insurance AI Microservice

Python AI microservice for the Credit Insurance system.  
Processes medical reports and returns a risk rating (`0.5` – `3.5`) or `REJECT` via LM Studio.

## Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.11+ |
| [LM Studio](https://lmstudio.ai/) | any — must be running locally on port 1234 |
| Tesseract OCR | ≥ 5.x — required for image/scanned-PDF support |
| Poppler | any — required for `pdf2image` (scanned PDFs) |

### Install Tesseract (Windows)
Download the installer from https://github.com/UB-Mannheim/tesseract/wiki  
Add Tesseract to `PATH`, or set the path in your `.env`:
```
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

### Install Poppler (Windows)
Download from https://github.com/oschwartz10612/poppler-windows  
Add `bin/` to `PATH`.

## Quick Start

```powershell
# From repo root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r insurance_ai/requirements.txt

# Copy and edit config
Copy-Item insurance_ai/.env.example insurance_ai/.env

# Start LM Studio and load a model, then:
Set-Location insurance_ai
python app.py
```

Service starts on **http://localhost:8001**

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/health` | Liveness + LM Studio availability |
| `POST` | `/analyze` | Analyze a medical report (`multipart/form-data`) |
| `GET`  | `/analysis/{id}` | Retrieve a previous analysis by ID |
| `GET`  | `/docs` | Swagger UI |

### POST /analyze — form fields

| Field | Type | Description |
|-------|------|-------------|
| `file` | file | PDF or image (JPEG, PNG, TIFF, BMP, WEBP) — max 20 MB |
| `request_id` | string | Credit request ID from the Spring Boot backend |

### Response example

```json
{
  "analysis_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "request_id": "REQ-001",
  "status": "DONE",
  "ai_result": "REJECT",
  "rating": null,
  "is_reject": true,
  "rejection_report": "Le rapport médical révèle un carcinome pulmonaire métastatique ...",
  "extraction_method": "pdf_text",
  "ocr_confidence": null,
  "low_ocr_confidence": false,
  "flags": [],
  "warnings": [],
  "error": null,
  "created_at": "2026-03-01T10:00:00+00:00"
}
```

## Business rules

| Medical finding | AI output |
|-----------------|-----------|
| Serious / terminal disease | `REJECT` |
| Moderate chronic disease | `2.0` – `3.5` |
| Minor health issue | `1.0` – `2.0` |
| No disease / normal findings | `0.5` |

## Project structure

```
insurance_ai/
├── app.py          ← FastAPI application & endpoints
├── config.py       ← All settings (env-overridable)
├── extractor.py    ← OCR & PDF text extraction
├── preprocessor.py ← Text normalization & medical keyword tagging
├── validator.py    ← Strict LLM output validator
├── llm_client.py   ← LM Studio client (score + report calls)
├── pipeline.py     ← Full analysis orchestration
├── test_validator.py ← Validator unit tests (no LM Studio needed)
├── requirements.txt
└── .env.example
```

## Running the validator unit tests (no LM Studio needed)

```powershell
Set-Location insurance_ai
python test_validator.py
# → All validator tests passed.
```

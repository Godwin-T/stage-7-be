# AI Document Summarization Service

FastAPI service that ingests PDF/DOCX files, stores the originals in MinIO/S3, extracts text, and leverages OpenRouter for summarization, document classification, and metadata extraction.

## Features
- `/documents/upload`: upload up to 5MB PDF/DOCX, persist file to MinIO, extract text + heuristic metadata, store everything in the database.
- `/documents/{id}/analyze`: send extracted text to OpenRouter (e.g. `gpt-4o-mini`) using JSON schema mode and persist the structured response.
- `/documents/{id}`: fetch combined file info, extracted text, heuristic metadata, and LLM analysis.

## Requirements
- Python 3.10+
- PostgreSQL (or SQLite for local dev)
- MinIO/S3 bucket ("MinHiU" during testing) reachable via S3 API
- OpenRouter API key (free models are supported)

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Copy `.env.example` to `.env` and adjust values:

```env
DATABASE_URL=sqlite:///./documents.db
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=documents
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=gpt-4o-mini
```

### MinIO quickstart
The API will refuse to start if it cannot connect to MinIO. Run a local instance with:

```bash
docker run -p 9000:9000 -p 9001:9001 \
  --name minio \
  -v ~/minio/data:/data \
  -e "MINIO_ROOT_USER=minioadmin" \
  -e "MINIO_ROOT_PASSWORD=minioadmin" \
  quay.io/minio/minio server /data --console-address ":9001"
```

## Running
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Visit `http://localhost:8000/docs` for interactive API documentation.
- Ensure MinIO (FastDPI test stack) is running and the bucket from `.env` exists. The app will attempt to create it on startup.

## Testing
```bash
pytest
```

## Notes
- The OpenRouter client enforces JSON-schema responses so downstream consumers receive consistent `{summary, document_type, attributes}` data.
- Extraction uses `pdfplumber` for PDFs and `python-docx` for DOCX; extend `app/services/extraction.py` for OCR or other formats as needed.

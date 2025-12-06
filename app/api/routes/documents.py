import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.document import Document, DocumentStatus
from app.schemas.document import (
    DocumentAnalyzeResponse,
    DocumentDetailResponse,
    DocumentUploadResponse,
)
from app.services.extraction import SUPPORTED_CONTENT_TYPES, TextExtractionService
from app.services.llm import LLMService
from app.services.storage import StorageService

router = APIRouter(prefix="/documents", tags=["documents"])

settings = get_settings()
storage_service = StorageService()
extraction_service = TextExtractionService()
llm_service = LLMService()
logger = logging.getLogger(__name__)


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if file.content_type not in SUPPORTED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="File is empty")

    size = len(content)
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if size > max_bytes:
        raise HTTPException(status_code=400, detail="File exceeds size limit")

    try:
        storage_key = storage_service.upload_bytes(
            content, file.filename, file.content_type
        )
    except Exception as exc:  # pragma: no cover - storage errors bubble up
        logger.exception("Failed to upload file to storage")
        raise HTTPException(status_code=500, detail="Unable to persist document") from exc

    try:
        extracted_text, metadata = extraction_service.extract(
            file.content_type, content
        )
        status_value = DocumentStatus.extracted.value
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        logger.exception("Failed to extract text")
        raise HTTPException(status_code=500, detail="Unable to extract document text") from exc

    document = Document(
        filename=file.filename,
        content_type=file.content_type,
        size=size,
        storage_key=storage_key,
        extracted_text=extracted_text,
        extracted_metadata=metadata,
        status=status_value,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    return DocumentUploadResponse(
        id=document.id,
        filename=document.filename,
        content_type=document.content_type,
        size=document.size,
        status=document.status,
        created_at=document.created_at,
    )


@router.post("/{document_id}/analyze", response_model=DocumentAnalyzeResponse)
async def analyze_document(
    document_id: str,
    db: Session = Depends(get_db),
):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document text not extracted yet",
        )

    try:
        analysis = await llm_service.analyze(document.extracted_text)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        logger.exception("LLM analysis failed")
        raise HTTPException(status_code=500, detail="Unable to analyze document") from exc

    document.summary = analysis.summary
    document.document_type = analysis.document_type
    document.attributes = analysis.attributes
    document.status = DocumentStatus.analyzed.value
    db.add(document)
    db.commit()
    db.refresh(document)

    return DocumentAnalyzeResponse(
        id=document.id,
        summary=document.summary,
        document_type=document.document_type,
        attributes=document.attributes,
        status=document.status,
        updated_at=document.updated_at,
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return DocumentDetailResponse(
        id=document.id,
        filename=document.filename,
        content_type=document.content_type,
        size=document.size,
        status=document.status,
        storage_key=document.storage_key,
        extracted_text=document.extracted_text,
        extracted_metadata=document.extracted_metadata,
        summary=document.summary,
        document_type=document.document_type,
        attributes=document.attributes,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )

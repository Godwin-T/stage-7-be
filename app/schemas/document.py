from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    size: int
    status: str
    created_at: datetime


class DocumentAnalyzeResponse(BaseModel):
    id: str
    summary: Optional[str]
    document_type: Optional[str]
    attributes: Optional[Dict[str, Any]]
    status: str
    updated_at: datetime


class DocumentDetailResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    size: int
    status: str
    storage_key: str
    extracted_text: Optional[str]
    extracted_metadata: Optional[Dict[str, Any]]
    summary: Optional[str]
    document_type: Optional[str]
    attributes: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime


class MetadataExtraction(BaseModel):
    summary: str = Field(..., description="One paragraph summary of the document")
    document_type: str = Field(..., description="Classification e.g., invoice, cv")
    attributes: Dict[str, Any] = Field(
        default_factory=dict, description="Key metadata extracted from text"
    )

import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text

from app.core.database import Base


class DocumentStatus(str, Enum):
    uploaded = "uploaded"
    extracted = "extracted"
    analyzed = "analyzed"


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    content_type = Column(String, nullable=False)
    size = Column(Integer, nullable=False)
    storage_key = Column(String, nullable=False, unique=True)

    extracted_text = Column(Text)
    extracted_metadata = Column(JSON)

    summary = Column(Text)
    document_type = Column(String)
    attributes = Column(JSON)

    status = Column(String, default=DocumentStatus.uploaded.value, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

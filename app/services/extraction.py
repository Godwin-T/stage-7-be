import io
import re
from typing import Any, Dict, Tuple

import pdfplumber
from docx import Document as DocxDocument

from app.utils.text import collapse_lines, normalize_whitespace

SUPPORTED_CONTENT_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}

DATE_RE = re.compile(r"(\d{1,2}[\-/]\d{1,2}[\-/]\d{2,4}|\d{4}[\-/]\d{1,2}[\-/]\d{1,2})")
AMOUNT_RE = re.compile(r"(?i)(?:usd|eur|gbp|ngn|cad|aud|\$|€|£)\s?\d{1,3}(?:[,\s]\d{3})*(?:\.\d{2})?")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


class TextExtractionService:
    def extract(self, content_type: str, payload: bytes) -> Tuple[str, Dict[str, Any]]:
        kind = SUPPORTED_CONTENT_TYPES.get(content_type)
        if kind is None:
            raise ValueError(f"Unsupported content type: {content_type}")

        if kind == "pdf":
            text = self._extract_pdf(payload)
        else:
            text = self._extract_docx(payload)

        metadata = self._basic_metadata(text)
        return text, metadata

    def _extract_pdf(self, payload: bytes) -> str:
        with pdfplumber.open(io.BytesIO(payload)) as pdf:
            lines = [page.extract_text() or "" for page in pdf.pages]
        return normalize_whitespace(collapse_lines(lines))

    def _extract_docx(self, payload: bytes) -> str:
        doc = DocxDocument(io.BytesIO(payload))
        lines = [paragraph.text for paragraph in doc.paragraphs]
        return normalize_whitespace(collapse_lines(lines))

    def _basic_metadata(self, text: str) -> Dict[str, Any]:
        metadata: Dict[str, Any] = {}
        if match := DATE_RE.search(text):
            metadata["date"] = match.group(0)
        if match := AMOUNT_RE.search(text):
            metadata["amount"] = match.group(0)
        if match := EMAIL_RE.search(text):
            metadata["contact_email"] = match.group(0)
        if match := PHONE_RE.search(text):
            metadata["contact_phone"] = match.group(0)
        return metadata

import json
from typing import Any, Dict

import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.document import MetadataExtraction
from app.utils.text import truncate_text


class LLMService:
    def __init__(self):
        self.settings = get_settings()
        self.schema = MetadataExtraction.model_json_schema()

    async def analyze(self, text: str) -> MetadataExtraction:
        if not self.settings.openrouter_api_key:
            raise RuntimeError("OpenRouter API key is not configured")

        clipped = truncate_text(text, self.settings.extraction_max_chars)
        system_prompt = (
            "You are an assistant that summarizes documents and extracts structured metadata. "
            "Respond strictly in JSON."
        )
        user_prompt = (
            "Summarize the following document and infer relevant metadata such as "
            "dates, parties, totals, senders, receivers, etc."
            f"\n\nDocument:\n{clipped}"
        )

        payload: Dict[str, Any] = {
            "model": self.settings.openrouter_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "document_metadata", "schema": self.schema},
            },
        }

        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "HTTP-Referer": "https://github.com/hng",
            "Content-Type": "application/json",
            "X-Title": self.settings.app_name,
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.settings.openrouter_base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()

        data = response.json()
        message = data["choices"][0]["message"]
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content)
        if not isinstance(content, str):
            raise RuntimeError("LLM response content missing")

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Unable to parse LLM JSON response") from exc

        try:
            return MetadataExtraction.model_validate(parsed)
        except ValidationError as exc:
            raise RuntimeError("LLM response failed validation") from exc

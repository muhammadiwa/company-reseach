from __future__ import annotations

import json
from abc import ABC, abstractmethod
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.config import get_settings


class LLMClient(ABC):
    @abstractmethod
    def generate_structured_output(
        self,
        *,
        system_prompt: str,
        user_input: str,
        schema_name: str,
        schema: dict[str, object],
    ) -> dict[str, object]:
        raise NotImplementedError


class OpenAIResponsesClient(LLMClient):
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model

    def generate_structured_output(
        self,
        *,
        system_prompt: str,
        user_input: str,
        schema_name: str,
        schema: dict[str, object],
    ) -> dict[str, object]:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        payload = {
            "model": self.model,
            "input": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "schema": schema,
                    "strict": True,
                }
            },
        }

        request = Request(
            "https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=60) as response:
                body = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"OpenAI API request failed: {detail}") from exc
        except URLError as exc:
            raise RuntimeError("OpenAI API request failed due to network error") from exc

        refusal = body.get("refusal")
        if refusal:
            raise RuntimeError(f"model refused request: {refusal}")

        parsed = self._extract_json_text(body)
        return json.loads(parsed)

    def _extract_json_text(self, response_body: dict[str, object]) -> str:
        output_text = response_body.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text

        for item in response_body.get("output", []):
            if not isinstance(item, dict):
                continue
            for content in item.get("content", []):
                if not isinstance(content, dict):
                    continue
                text = content.get("text")
                if isinstance(text, str) and text.strip():
                    return text

        raise RuntimeError("OpenAI API response did not contain JSON output text")

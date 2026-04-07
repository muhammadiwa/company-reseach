from __future__ import annotations

import json
import time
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
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_retries: int = 3,
        retry_delay_seconds: float = 2.0,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds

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

        body = self._request_with_retry(request)

        refusal = body.get("refusal")
        if refusal:
            raise RuntimeError(f"model refused request: {refusal}")

        parsed = self._extract_json_text(body)
        return json.loads(parsed)

    def _request_with_retry(self, request: Request) -> dict[str, object]:
        last_error: RuntimeError | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                return self._perform_single_request(request)
            except HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="ignore")
                should_retry = exc.code in {408, 409, 429, 500, 502, 503, 504}
                last_error = RuntimeError(f"OpenAI API request failed: {detail}")
                if not should_retry or attempt == self.max_retries:
                    raise last_error from exc
            except URLError as exc:
                last_error = RuntimeError("OpenAI API request failed due to network error")
                if attempt == self.max_retries:
                    raise last_error from exc

            time.sleep(self.retry_delay_seconds * attempt)

        if last_error is None:
            raise RuntimeError("OpenAI API request failed")
        raise last_error

    def _perform_single_request(self, request: Request) -> dict[str, object]:
        with urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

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

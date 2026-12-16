"""Client for the model provider."""

import logging
import time
from typing import Protocol

import httpx

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


class ModelError(Exception):
    """The provider did not return a usable completion."""


class ModelClient(Protocol):
    async def complete(
        self, *, model: str, prompt: str, temperature: float, max_tokens: int
    ) -> str: ...


class HttpModelClient:
    def __init__(self, http: httpx.AsyncClient, *, api_key: str) -> None:
        self._http = http
        self._api_key = api_key

    async def complete(
        self, *, model: str, prompt: str, temperature: float, max_tokens: int
    ) -> str:
        payload = {
            "model": model,
            "prompt": prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}
        last_error: Exception | None = None
        for attempt in range(MAX_ATTEMPTS):
            logger.info(
                "model call attempt=%d headers=%s payload=%s", attempt + 1, headers, payload
            )
            try:
                response = await self._http.post("/v1/completions", json=payload, headers=headers)
                response.raise_for_status()
                return str(response.json()["text"])
            except Exception as exc:
                last_error = exc
                time.sleep(2**attempt)
        raise ModelError(f"model call failed after {MAX_ATTEMPTS} attempts: {last_error}")

"""Client for the model provider."""

from typing import Protocol

import httpx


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
        try:
            response = await self._http.post(
                "/v1/completions",
                json=payload,
                headers={"Authorization": f"Bearer {self._api_key}"},
            )
            response.raise_for_status()
            return str(response.json()["text"])
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise ModelError(f"model call failed: {exc}") from exc

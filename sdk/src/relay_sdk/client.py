"""Async client for the relay service."""

from collections.abc import Sequence
from types import TracebackType
from typing import Self

import httpx
from pydantic import ValidationError

from relay_sdk.models import Run, StepSpec


class RelayError(Exception):
    """The service rejected the request or returned a response the SDK cannot read."""


class RelayClient:
    def __init__(
        self,
        *,
        base_url: str,
        team_id: str,
        timeout_s: float = 120.0,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        self._http = http or httpx.AsyncClient(base_url=base_url, timeout=timeout_s)
        self._team_id = team_id

    async def run(self, steps: Sequence[StepSpec]) -> Run:
        """Run a pipeline and wait for all its steps."""
        try:
            response = await self._http.post(
                "/v1/runs",
                json={"steps": [step.model_dump() for step in steps]},
                headers={"X-Team-Id": self._team_id},
            )
            response.raise_for_status()
            return Run.model_validate(response.json())
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text
            raise RelayError(f"relay returned {exc.response.status_code}: {detail}") from exc
        except (httpx.HTTPError, ValidationError) as exc:
            raise RelayError(f"relay call failed: {exc}") from exc

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

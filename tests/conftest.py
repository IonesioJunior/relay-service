import asyncio
from collections.abc import Collection

import pytest

from relay.core.executor import Executor
from relay.models.client import ModelError


class FakeModelClient:
    """Echoes the prompt. Can fail, hang or be slow for chosen prompts."""

    def __init__(
        self,
        *,
        fail_on: Collection[str] = (),
        hang_on: Collection[str] = (),
        delay_s: float = 0.0,
    ) -> None:
        self.fail_on = fail_on
        self.hang_on = hang_on
        self.delay_s = delay_s
        self.calls: list[str] = []
        self.max_in_flight = 0
        self._in_flight = 0

    async def complete(
        self, *, model: str, prompt: str, temperature: float, max_tokens: int
    ) -> str:
        self.calls.append(prompt)
        self._in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self._in_flight)
        try:
            await asyncio.sleep(self.delay_s)
            if prompt in self.hang_on:
                await asyncio.sleep(3600)
            if prompt in self.fail_on:
                raise ModelError("provider returned 500")
            return f"[{model}] {prompt}"
        finally:
            self._in_flight -= 1


@pytest.fixture
def fake_model() -> FakeModelClient:
    return FakeModelClient()


@pytest.fixture
def executor(fake_model: FakeModelClient) -> Executor:
    return Executor(fake_model, max_concurrency=4, step_timeout_s=1.0)

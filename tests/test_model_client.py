import httpx
import pytest

from relay.models.client import HttpModelClient, ModelError


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("relay.models.client.time.sleep", lambda seconds: None)


def _client(handler: httpx.MockTransport) -> HttpModelClient:
    http = httpx.AsyncClient(base_url="http://provider.test", transport=handler)
    return HttpModelClient(http, api_key="test-key")


async def test_complete_returns_the_text_and_sends_the_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-key"
        return httpx.Response(200, json={"text": "bonjour"})

    client = _client(httpx.MockTransport(handler))

    assert await client.complete(model="m", prompt="hi", temperature=0.0, max_tokens=8) == (
        "bonjour"
    )


async def test_provider_error_becomes_model_error() -> None:
    client = _client(httpx.MockTransport(lambda request: httpx.Response(500)))

    with pytest.raises(ModelError, match="model call failed"):
        await client.complete(model="m", prompt="hi", temperature=0.0, max_tokens=8)


async def test_transient_error_is_retried() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(503)
        return httpx.Response(200, json={"text": "bonjour"})

    client = _client(httpx.MockTransport(handler))

    assert await client.complete(model="m", prompt="hi", temperature=0.0, max_tokens=8) == (
        "bonjour"
    )
    assert attempts == 3

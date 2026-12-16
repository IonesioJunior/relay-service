import httpx
import pytest

from relay.models.client import HttpModelClient, ModelError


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

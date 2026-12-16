from collections.abc import AsyncIterator

import httpx
import pytest

from relay.api.app import create_app
from relay.core.executor import Executor

HEADERS = {"X-Team-Id": "growth"}


@pytest.fixture
async def http(executor: Executor) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(executor=executor))
    async with httpx.AsyncClient(transport=transport, base_url="http://relay.test") as client:
        yield client


async def test_run_returns_one_result_for_each_step(http: httpx.AsyncClient) -> None:
    body = {
        "steps": [
            {"id": "title", "model": "small", "prompt": "Title for: release notes"},
            {
                "id": "shout",
                "model": "small",
                "prompt": "Uppercase: {{ steps.title.output }}",
                "depends_on": ["title"],
            },
        ]
    }

    response = await http.post("/v1/runs", json=body, headers=HEADERS)

    assert response.status_code == 200
    payload = response.json()
    assert payload["team_id"] == "growth"
    assert payload["steps"][1] == {
        "id": "shout",
        "status": "succeeded",
        "output": "[small] Uppercase: [small] Title for: release notes",
        "error": None,
        "duration_ms": payload["steps"][1]["duration_ms"],
        "cached": False,
    }


async def test_cycle_is_a_422(http: httpx.AsyncClient) -> None:
    body = {
        "steps": [
            {"id": "a", "model": "small", "prompt": "x", "depends_on": ["b"]},
            {"id": "b", "model": "small", "prompt": "y", "depends_on": ["a"]},
        ]
    }

    response = await http.post("/v1/runs", json=body, headers=HEADERS)

    assert response.status_code == 422
    assert "cycle" in response.json()["detail"]


async def test_team_header_is_required(http: httpx.AsyncClient) -> None:
    body = {"steps": [{"id": "a", "model": "small", "prompt": "x"}]}

    response = await http.post("/v1/runs", json=body)

    assert response.status_code == 422

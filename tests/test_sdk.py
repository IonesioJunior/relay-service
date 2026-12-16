import httpx
import pytest
from relay_sdk import RelayClient, RelayError, StepSpec

from relay.api.app import create_app
from relay.core.executor import Executor


def _sdk(executor: Executor) -> RelayClient:
    transport = httpx.ASGITransport(app=create_app(executor=executor))
    http = httpx.AsyncClient(transport=transport, base_url="http://relay.test")
    return RelayClient(base_url="http://relay.test", team_id="search", http=http)


async def test_sdk_reads_what_the_service_returns(executor: Executor) -> None:
    steps = [
        StepSpec(id="expand", model="small", prompt="Expand query: red shoes"),
        StepSpec(
            id="rank",
            model="large",
            prompt="Rank results for: {{ steps.expand.output }}",
            depends_on=["expand"],
        ),
    ]

    async with _sdk(executor) as sdk:
        run = await sdk.run(steps)

    assert run.team_id == "search"
    assert run.step("rank").status == "succeeded"
    assert run.step("rank").output == "[large] Rank results for: [small] Expand query: red shoes"
    assert run.step("rank").duration_ms >= 0


async def test_invalid_pipeline_raises_relay_error(executor: Executor) -> None:
    steps = [StepSpec(id="a", model="small", prompt="x", depends_on=["ghost"])]

    async with _sdk(executor) as sdk:
        with pytest.raises(RelayError, match="422"):
            await sdk.run(steps)

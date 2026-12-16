"""HTTP entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request

from relay import __version__
from relay.api.schemas import RunRequest, RunResponse, StepResult
from relay.core.executor import Executor
from relay.core.pipeline import PipelineError
from relay.models.client import HttpModelClient
from relay.settings import Settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1")


def get_executor(request: Request) -> Executor:
    executor: Executor = request.app.state.executor
    return executor


@router.post("/runs")
async def create_run(
    body: RunRequest,
    executor: Annotated[Executor, Depends(get_executor)],
    x_team_id: Annotated[str, Header(min_length=1, max_length=64)],
) -> RunResponse:
    steps = [spec.to_step() for spec in body.steps]
    try:
        outcomes = await executor.run(steps)
    except PipelineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    run_id = uuid4().hex
    # Prompts and outputs can contain customer data: log ids and counts only.
    logger.info("run finished run_id=%s team_id=%s steps=%d", run_id, x_team_id, len(steps))
    return RunResponse(
        run_id=run_id,
        team_id=x_team_id,
        steps=[StepResult.from_outcome(outcome) for outcome in outcomes],
    )


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings.from_env()
    async with httpx.AsyncClient(base_url=settings.model_base_url) as http:
        app.state.executor = Executor(
            HttpModelClient(http, api_key=settings.model_api_key),
            max_concurrency=settings.max_concurrency,
            step_timeout_s=settings.step_timeout_s,
        )
        yield


def create_app(*, executor: Executor | None = None) -> FastAPI:
    """Build the app. Tests pass an executor; production builds one from the environment."""
    app = FastAPI(title="relay", version=__version__, lifespan=None if executor else _lifespan)
    if executor is not None:
        app.state.executor = executor
    app.include_router(router)
    return app

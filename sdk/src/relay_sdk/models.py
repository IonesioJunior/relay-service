"""Typed models for the /v1 API. Keep in step with relay.api.schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

type StepStatus = Literal["succeeded", "failed", "upstream_failed", "skipped"]


class StepSpec(BaseModel):
    id: str
    model: str
    prompt: str
    depends_on: list[str] = Field(default_factory=list)
    temperature: float = 0.0
    max_tokens: int = 512
    when: str | None = None


class StepResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    status: StepStatus
    output: str | None = None
    error: str | None = None
    duration_ms: int
    cached: bool = False


class Run(BaseModel):
    model_config = ConfigDict(frozen=True)

    run_id: str
    team_id: str
    steps: tuple[StepResult, ...]

    def step(self, step_id: str) -> StepResult:
        for result in self.steps:
            if result.id == step_id:
                return result
        raise KeyError(step_id)

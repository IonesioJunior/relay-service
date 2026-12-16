"""Wire schemas for /v1. This file is the public contract: see the compatibility policy."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field

from relay.core.executor import StepOutcome, StepStatus
from relay.core.pipeline import Step


class StepSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
    model: str = Field(min_length=1)
    prompt: str = Field(min_length=1, max_length=20_000)
    depends_on: list[str] = Field(default_factory=list)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, gt=0, le=4096)
    when: str | None = Field(default=None, max_length=500)

    def to_step(self) -> Step:
        return Step(
            id=self.id,
            model=self.model,
            prompt=self.prompt,
            depends_on=tuple(self.depends_on),
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            when=self.when,
        )


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    steps: list[StepSpec] = Field(min_length=1, max_length=50)


class StepResult(BaseModel):
    id: str
    status: StepStatus
    output: str | None
    error: str | None
    duration_ms: int
    cached: bool = False

    @classmethod
    def from_outcome(cls, outcome: StepOutcome) -> Self:
        return cls(
            id=outcome.step_id,
            status=outcome.status,
            output=outcome.output,
            error=outcome.error,
            duration_ms=outcome.duration_ms,
            cached=outcome.cached,
        )


class RunResponse(BaseModel):
    run_id: str
    team_id: str
    steps: list[StepResult]

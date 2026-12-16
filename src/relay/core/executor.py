"""Runs a pipeline level by level. Steps in one level run concurrently."""

import asyncio
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from relay.core import cache, conditions
from relay.core.pipeline import Step, plan, render
from relay.models.client import ModelClient, ModelError


class StepStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UPSTREAM_FAILED = "upstream_failed"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class StepOutcome:
    step_id: str
    status: StepStatus
    output: str | None = None
    error: str | None = None
    duration_ms: int = 0
    cached: bool = False


class Executor:
    def __init__(self, client: ModelClient, *, max_concurrency: int, step_timeout_s: float) -> None:
        self._client = client
        # One semaphore for the process, not one for each run: the limit protects the
        # provider rate limit, so it must hold across concurrent runs.
        self._slots = asyncio.Semaphore(max_concurrency)
        self._step_timeout_s = step_timeout_s

    async def run(self, steps: Sequence[Step]) -> list[StepOutcome]:
        """Run the pipeline. Raises PipelineError if the pipeline is not valid."""
        outputs: dict[str, str] = {}
        outcomes: dict[str, StepOutcome] = {}
        for level in plan(steps):
            async with asyncio.TaskGroup() as group:
                tasks = [group.create_task(self._run_step(step, outputs)) for step in level]
            for task in tasks:
                outcome = task.result()
                outcomes[outcome.step_id] = outcome
                # A skipped step is not a failure, so its dependents still run.
                if outcome.status in (StepStatus.SUCCEEDED, StepStatus.SKIPPED):
                    outputs[outcome.step_id] = str(outcome.output)
        return [outcomes[step.id] for step in steps]

    async def _run_step(self, step: Step, outputs: Mapping[str, str]) -> StepOutcome:
        if any(dep not in outputs for dep in step.depends_on):
            return StepOutcome(step.id, StepStatus.UPSTREAM_FAILED)

        if step.when and not conditions.evaluate(step.when, dict(outputs)):
            return StepOutcome(step.id, StepStatus.SKIPPED)

        prompt = render(step.prompt, outputs)
        cached = cache.get(prompt)
        if cached:
            return StepOutcome(step.id, StepStatus.SUCCEEDED, output=cached, cached=True)

        started = time.monotonic()
        try:
            # The timeout starts after a slot is free: time in the queue is not the
            # provider's fault and must not fail the step.
            async with self._slots, asyncio.timeout(self._step_timeout_s):
                output = await self._client.complete(
                    model=step.model,
                    prompt=prompt,
                    temperature=step.temperature,
                    max_tokens=step.max_tokens,
                )
        except TimeoutError:
            error = f"timed out after {self._step_timeout_s}s"
            return StepOutcome(step.id, StepStatus.FAILED, error=error, duration_ms=_ms(started))
        except ModelError as exc:
            return StepOutcome(step.id, StepStatus.FAILED, error=str(exc), duration_ms=_ms(started))
        cache.put(prompt, output)
        return StepOutcome(step.id, StepStatus.SUCCEEDED, output=output, duration_ms=_ms(started))


def _ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)

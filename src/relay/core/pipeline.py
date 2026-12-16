"""Pipeline model: steps, prompt templates and the execution plan."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from relay.core.graph import GraphError, topological_levels

_OUTPUT_REF = re.compile(r"\{\{\s*steps\.(\w+)\.output\s*\}\}")


class PipelineError(ValueError):
    """The pipeline is not valid. The message is safe to show to the caller."""


@dataclass(frozen=True, slots=True)
class Step:
    id: str
    model: str
    prompt: str
    depends_on: tuple[str, ...] = ()
    temperature: float = 0.0
    max_tokens: int = 512
    when: str | None = None


def referenced_steps(template: str) -> set[str]:
    """Return the ids of the steps whose output the template reads."""
    return set(_OUTPUT_REF.findall(template))


def render(template: str, outputs: Mapping[str, str]) -> str:
    """Replace each `{{ steps.X.output }}` with the output of step X."""
    return _OUTPUT_REF.sub(lambda match: outputs[match.group(1)], template)


def plan(steps: Sequence[Step]) -> list[list[Step]]:
    """Validate the pipeline and return its steps grouped into execution levels."""
    by_id: dict[str, Step] = {}
    for step in steps:
        if step.id in by_id:
            raise PipelineError(f"duplicate step id {step.id!r}")
        by_id[step.id] = step

    for step in steps:
        undeclared = referenced_steps(step.prompt) - set(step.depends_on)
        if undeclared:
            raise PipelineError(
                f"step {step.id!r} reads the output of {sorted(undeclared)} "
                "but does not list them in depends_on"
            )

    try:
        levels = topological_levels({step.id: step.depends_on for step in steps})
    except GraphError as exc:
        raise PipelineError(str(exc)) from exc
    return [[by_id[step_id] for step_id in level] for level in levels]

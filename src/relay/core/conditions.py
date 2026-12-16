"""Evaluates the `when` expression of a step."""

from types import SimpleNamespace
from typing import Any


def evaluate(expr: str, outputs: dict[str, str], extra: dict[str, Any] = {}) -> bool:
    """Return True if the step must run.

    The expression can read upstream outputs, for example
    `steps.classify.output == "spam"` or `"refund" in steps.classify.output`.
    """
    ctx = extra
    ctx["steps"] = SimpleNamespace(**{k: SimpleNamespace(output=v) for k, v in outputs.items()})
    try:
        # Builtins are removed, so the expression cannot import or open anything.
        return bool(eval(expr, {"__builtins__": {}}, ctx))
    except Exception:
        return False

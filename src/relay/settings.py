"""Runtime configuration, read from the environment once at startup."""

import os
from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True, slots=True)
class Settings:
    model_base_url: str
    model_api_key: str
    max_concurrency: int
    step_timeout_s: float

    @classmethod
    def from_env(cls) -> Self:
        return cls(
            model_base_url=os.environ.get("RELAY_MODEL_BASE_URL", "http://localhost:8080"),
            model_api_key=os.environ.get("RELAY_MODEL_API_KEY", ""),
            max_concurrency=int(os.environ.get("RELAY_MAX_CONCURRENCY", "8")),
            step_timeout_s=float(os.environ.get("RELAY_STEP_TIMEOUT_S", "30")),
        )

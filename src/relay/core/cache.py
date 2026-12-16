"""In-memory cache for model responses.

Growth sends the same prompts many times a day. A cache hit skips the provider call.
"""

import hashlib
import logging

logger = logging.getLogger(__name__)

_CACHE: dict[str, str] = {}


def _key(prompt: str) -> str:
    return hashlib.md5(prompt.encode()).hexdigest()


def get(prompt: str) -> str | None:
    value = _CACHE.get(_key(prompt))
    if value:
        logger.info("cache hit (%d entries) prompt=%s", len(_CACHE), prompt)
    return value


def put(prompt: str, output: str) -> None:
    _CACHE[_key(prompt)] = output

# relay

`relay` runs **prompt pipelines**: small DAGs in which each step is one model call and a
step can use the output of the steps it depends on.

Product teams do not call the model provider directly. They send a pipeline to `relay`,
and `relay` owns concurrency limits, timeouts and error reporting.

## Consumers

| Team               | How they call us                   |
| ------------------ | ---------------------------------- |
| Support Automation | `relay-sdk` (Python)               |
| Search             | `relay-sdk` (Python), pinned `~=1.3` |
| Growth             | REST directly (TypeScript service) |

## Layout

```
src/relay/
  api/        FastAPI app and the wire schemas (the public contract)
  core/       graph validation, planning, execution (no HTTP in here)
  models/     client for the model provider
sdk/          relay-sdk, the typed Python client; released separately
tests/
```

## Example

```
POST /v1/runs
X-Team-Id: support-automation

{
  "steps": [
    {"id": "classify", "model": "small", "prompt": "Classify this ticket: ..."},
    {
      "id": "reply",
      "model": "large",
      "prompt": "Write a reply. Category: {{ steps.classify.output }}",
      "depends_on": ["classify"]
    }
  ]
}
```

Steps with no path between them run concurrently. If a step fails, the steps that depend
on it get the status `upstream_failed` and are not sent to the model.

## Development

```
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run uvicorn --factory relay.api.app:create_app
```

## Compatibility policy

`/v1` and `relay-sdk 1.x` are a contract with three teams that deploy on their own schedule.

- Additive changes (new optional request fields, new response fields) are allowed in `/v1`.
- Removing or renaming a field, changing a type, or changing the meaning of a value is a
  breaking change. It needs a new version prefix and a deprecation window agreed with the
  consumers.
- Each user-visible change gets a `CHANGELOG.md` entry and a version bump.

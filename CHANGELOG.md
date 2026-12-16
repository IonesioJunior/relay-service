# Changelog

## 1.4.0

- Added `max_tokens` to step specs (optional, default 512).
- The concurrency limit is now shared by all runs in the process. Before, each run had its
  own limit and two large runs could exceed the provider rate limit.

## 1.3.0

- Added `error` to step results (optional).
- Added the `upstream_failed` status. Announced to all consumers two weeks before release,
  because old SDK versions reject unknown status values.

## 1.2.0

- A step that references `{{ steps.X.output }}` must list `X` in `depends_on`. Such
  pipelines are now rejected with 422 at submit time instead of failing at run time.

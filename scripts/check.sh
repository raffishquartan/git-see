#!/bin/sh
# Every check the repository has. Exit 0 means all pass.
set -e
cd "$(dirname "$0")/.."
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest -q
node --test tests/js/*.test.js

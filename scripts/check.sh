#!/bin/sh
# Every check the repository has. Exit 0 means all pass.
set -e
cd "$(dirname "$0")/.."
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest -q
node --test tests/js/*.test.js

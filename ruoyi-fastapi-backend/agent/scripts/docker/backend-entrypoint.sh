#!/bin/sh
set -eu

mkdir -p "${WORKSPACE_ROOT:-data/workspaces}" "${UPLOAD_ROOT:-data/uploads}"

uv run --no-sync alembic upgrade head

exec "$@"

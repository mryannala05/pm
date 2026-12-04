#!/usr/bin/env sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
PROJECT_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"

docker compose --project-directory "$PROJECT_ROOT" -f "$PROJECT_ROOT/compose.yaml" up -d --build
printf '%s\n' 'Kanban Studio is available at http://localhost:8000'

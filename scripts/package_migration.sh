#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_NAME="$(basename "$PROJECT_DIR")"
PARENT_DIR="$(dirname "$PROJECT_DIR")"
OUTPUT_PATH="${1:-"$PROJECT_DIR/${PROJECT_NAME}-migration.zip"}"

cd "$PARENT_DIR"
zip -qr "$OUTPUT_PATH" "$PROJECT_NAME" \
    -x "$PROJECT_NAME/.venv/*" \
    -x "$PROJECT_NAME/**/__pycache__/*" \
    -x "$PROJECT_NAME/.pytest_cache/*" \
    -x "$PROJECT_NAME/llm_eval_workbench.egg-info/*" \
    -x "$PROJECT_NAME/.DS_Store" \
    -x "$PROJECT_NAME/*-migration.zip" \
    -x "$PROJECT_NAME/*-migration.tar.gz"

echo "Created migration package: $OUTPUT_PATH"

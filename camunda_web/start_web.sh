#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

if [ -f "$HOME/vlgdb/activate_rtl.sh" ]; then
  # shellcheck disable=SC1090
  source "$HOME/vlgdb/activate_rtl.sh"
fi

export TKLLS_REMOTE_URL="${TKLLS_REMOTE_URL:-http://127.0.0.1:18080}"
PORT="${PORT:-8000}"

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "[1/2] Starting Camunda 8 Self-Managed (Docker Compose)..."
  docker compose -f "$SCRIPT_DIR/docker-compose.yml" up -d
  echo "      Camunda Operate UI: http://localhost:8080"
else
  export CAMUNDA_ENGINE_MODE="${CAMUNDA_ENGINE_MODE:-embedded}"
  echo "[1/2] Docker not active -> Using Embedded BPMN Engine ($CAMUNDA_ENGINE_MODE mode, zero sudo)."
fi

PY_BIN="${PYTHON_BIN:-python}"
if ! command -v "$PY_BIN" >/dev/null 2>&1; then
  PY_BIN="python3"
fi

if ! "$PY_BIN" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  echo "[ERROR] Missing fastapi/uvicorn in $PY_BIN."
  echo "Run: $PY_BIN -m pip install -r \"$SCRIPT_DIR/requirements_web.txt\""
  exit 1
fi

echo "[2/2] Starting Spec2RTL 14B Web UI on http://0.0.0.0:$PORT (vLLM=$TKLLS_REMOTE_URL)"
exec "$PY_BIN" -m uvicorn camunda_web.app:app --host 0.0.0.0 --port "$PORT"
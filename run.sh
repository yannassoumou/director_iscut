#!/usr/bin/env bash
# Run both backend and frontend. Kills any process already using BACKEND_PORT or FRONTEND_PORT before starting.

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Load ports from .env
if [[ -f .env ]]; then
  BACKEND_PORT=$(grep -E '^BACKEND_PORT=' .env 2>/dev/null | cut -d= -f2 || true)
  FRONTEND_PORT=$(grep -E '^FRONTEND_PORT=' .env 2>/dev/null | cut -d= -f2 || true)
fi
BACKEND_PORT="${BACKEND_PORT:-2222}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"

kill_port() {
  local port="$1"
  local pids
  if command -v lsof >/dev/null 2>&1; then
    pids=$(lsof -ti:"$port" 2>/dev/null) || true
  elif command -v fuser >/dev/null 2>&1; then
    pids=$(fuser "$port"/tcp 2>/dev/null) || true
  else
    echo "Need lsof or fuser to free port $port" >&2
    return 1
  fi
  if [[ -n "$pids" ]]; then
    echo "Killing process(es) on port $port: $pids"
    echo "$pids" | xargs kill -9 2>/dev/null || true
    sleep 1
  fi
}

echo "Freeing ports $BACKEND_PORT (backend) and $FRONTEND_PORT (frontend)..."
kill_port "$BACKEND_PORT"
kill_port "$FRONTEND_PORT"

BACKEND_PID=""
LOG_FILE=""
cleanup() {
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    echo "Stopping backend (PID $BACKEND_PID)..."
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
  [[ -n "$LOG_FILE" ]] && echo "" >> "$LOG_FILE" && echo "\`\`\`" >> "$LOG_FILE"
  exit 0
}
trap cleanup INT TERM EXIT

LOG_FILE="${LOG_FILE:-$SCRIPT_DIR/.logs.md}"
echo "" >> "$LOG_FILE"
echo "## Backend started $(date -Iseconds 2>/dev/null || date)" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
echo "\`\`\`" >> "$LOG_FILE"

echo "Starting backend on port $BACKEND_PORT... (logs → .logs.md)"
(cd backend && "$SCRIPT_DIR/venv/bin/python" run.py >> "$LOG_FILE" 2>&1) &
BACKEND_PID=$!
sleep 2

echo "Starting frontend on port $FRONTEND_PORT..."
(cd frontend && npm run dev)
# Frontend blocks; when it exits, cleanup runs and kills backend

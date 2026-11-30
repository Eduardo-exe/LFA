#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8080}"

echo "Iniciando servidor AFN -> AFD na porta ${PORT}..."
python3 "${DIR}/server.py" &
SERVER_PID=$!

cleanup() {
  echo "Encerrando servidor (PID ${SERVER_PID})..."
  kill "${SERVER_PID}" 2>/dev/null || true
}
trap cleanup EXIT

sleep 1
echo "Abrindo túnel público (Ctrl+C para encerrar)..."
ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R "80:localhost:${PORT}" nokey@localhost.run

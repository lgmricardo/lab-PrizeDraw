#!/usr/bin/env bash
# Inicia as 3 camadas em modo de desenvolvimento (hot-reload)
# Uso: ./dev.sh

set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Backend
echo "▶ Iniciando Backend (FastAPI) na porta 8000..."
cd "$ROOT/backend"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt -q
fi
.venv/bin/uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# BFF
echo "▶ Iniciando BFF (NestJS) na porta 3000..."
cd "$ROOT/bff"
if [ ! -d "node_modules" ]; then
  npm install -q
fi
npm run start:dev &
BFF_PID=$!

# Frontend
echo "▶ Iniciando Frontend (Vite) na porta 5173..."
cd "$ROOT/frontend"
if [ ! -d "node_modules" ]; then
  npm install -q
fi
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✓ PrizeDraw rodando:"
echo "  Frontend → http://localhost:5173"
echo "  BFF      → http://localhost:3000"
echo "  Backend  → http://localhost:8000"
echo "  Docs API → http://localhost:8000/docs"
echo ""
echo "Pressione Ctrl+C para encerrar todos os serviços."

trap "kill $BACKEND_PID $BFF_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM

wait

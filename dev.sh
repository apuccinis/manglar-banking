#!/usr/bin/env bash
# Levanta Manglar desde cero: dependencias, migraciones, datos demo, API (:8000) y frontend (:5173).
set -euo pipefail
cd "$(dirname "$0")"

if command -v uv >/dev/null 2>&1; then UV="uv"; else UV="python -m uv"; fi

echo "==> Backend: dependencias, migraciones y datos demo"
(cd backend && $UV sync && $UV run alembic upgrade head && $UV run python -m app.infraestructura.seed)

echo "==> Frontend: dependencias"
(cd frontend && { [ -d node_modules ] || npm install; })

echo "==> API en http://localhost:8000/docs"
(cd backend && exec $UV run uvicorn app.infraestructura.main:app --reload --port 8000) &
BACKEND=$!
trap 'kill $BACKEND 2>/dev/null || true' EXIT INT TERM

echo "==> Interfaz en http://localhost:5173"
cd frontend && npm run dev

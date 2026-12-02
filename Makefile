# Manglar — atajos de desarrollo. En Windows sin make: .\dev.ps1 (o ./dev.sh desde Git Bash).
UV ?= uv

.PHONY: dev preparar backend frontend test lint cierre reiniciar

dev:
	./dev.sh

preparar:
	cd backend && $(UV) sync && $(UV) run alembic upgrade head && $(UV) run python -m app.infraestructura.seed
	cd frontend && npm install

backend:
	cd backend && $(UV) run uvicorn app.infraestructura.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	cd backend && $(UV) run pytest

lint:
	cd backend && $(UV) run ruff check . && $(UV) run lint-imports
	cd frontend && npm run build

cierre:
	cd backend && $(UV) run python -m app.infraestructura.cierre_diario

reiniciar:
	rm -f backend/manglar.db backend/manglar.db-*
	cd backend && $(UV) run alembic upgrade head && $(UV) run python -m app.infraestructura.seed

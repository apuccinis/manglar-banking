# Imagen del backend de Manglar. En el caso real, cada módulo de casos_uso/ sería un microservicio en Amazon EKS.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY migraciones ./migraciones
COPY app ./app

# La base SQLite y las salidas simuladas viven en un volumen.
ENV DATABASE_URL=sqlite:////datos/manglar.db DIR_SALIDAS=/datos/salidas DIR_RESPALDOS=/datos/respaldos
VOLUME ["/datos"]
EXPOSE 8000

CMD ["sh", "-c", "uv run --no-dev alembic upgrade head && uv run --no-dev python -m app.infraestructura.seed && uv run --no-dev uvicorn app.infraestructura.main:app --host 0.0.0.0 --port 8000"]

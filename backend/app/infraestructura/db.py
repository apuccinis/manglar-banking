"""Motor de base de datos. Cambiar a Aurora PostgreSQL = cambiar DATABASE_URL (driver psycopg)."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.adaptadores.salida.persistencia.sqlite import configurar_sqlite


def crear_motor(url: str) -> Engine:
    if not url.startswith("sqlite"):
        return create_engine(url, pool_pre_ping=True)
    en_memoria = url in ("sqlite://", "sqlite:///:memory:")
    motor = create_engine(
        url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool if en_memoria else None,
    )
    configurar_sqlite(motor)
    return motor


def crear_fabrica_sesiones(motor: Engine) -> sessionmaker[Session]:
    return sessionmaker(motor, expire_on_commit=False, autoflush=True)

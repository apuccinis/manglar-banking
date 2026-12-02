from collections.abc import Iterator
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.adaptadores.salida.persistencia.modelos import Base
from app.adaptadores.salida.plataforma.reloj import RelojFijo
from app.infraestructura.config import Configuracion
from app.infraestructura.contenedor import Contenedor
from app.infraestructura.main import crear_app
from app.infraestructura.seed import CONTRASENA_DEMO, sembrar

BOGOTA = ZoneInfo("America/Bogota")


@pytest.fixture
def contenedor(tmp_path) -> Contenedor:
    """Contenedor contra SQLite en memoria, con reloj fijo y datos demo."""
    config = Configuracion(
        database_url="sqlite://",
        dir_salidas=tmp_path / "salidas",
        dir_respaldos=tmp_path / "respaldos",
    )
    c = Contenedor(config, reloj=RelojFijo(datetime(2026, 11, 2, 9, 0, tzinfo=BOGOTA)))
    Base.metadata.create_all(c.motor)
    sembrar(c)
    return c


@pytest.fixture
def cliente_http(contenedor: Contenedor) -> Iterator[TestClient]:
    with TestClient(crear_app(contenedor)) as tc:
        yield tc


@pytest.fixture
def token(cliente_http: TestClient):
    def _token(username: str) -> dict[str, str]:
        r = cliente_http.post(
            "/api/v1/auth/login", json={"username": username, "contrasena": CONTRASENA_DEMO}
        )
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['token']}"}

    return _token

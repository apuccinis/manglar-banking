"""UC-017: respaldo y restauración sobre un archivo SQLite real (no en memoria)."""

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.adaptadores.salida.persistencia.modelos import Base
from app.adaptadores.salida.plataforma.reloj import RelojFijo
from app.infraestructura.config import Configuracion
from app.infraestructura.contenedor import Contenedor
from app.infraestructura.main import crear_app
from app.infraestructura.seed import CONTRASENA_DEMO, sembrar_base
from tests.api.test_api_nucleo import preparar_cuenta


def test_respaldar_y_restaurar_conserva_la_evidencia_de_auditoria(tmp_path):
    config = Configuracion(
        database_url=f"sqlite:///{(tmp_path / 'm.db').as_posix()}",
        dir_salidas=tmp_path / "salidas",
        dir_respaldos=tmp_path / "respaldos",
    )
    c = Contenedor(config, reloj=RelojFijo(datetime(2026, 11, 2, 9, tzinfo=ZoneInfo("America/Bogota"))))
    Base.metadata.create_all(c.motor)
    sembrar_base(c)
    with TestClient(crear_app(c)) as http:

        def token(u):
            t = http.post("/api/v1/auth/login", json={"username": u, "contrasena": CONTRASENA_DEMO}).json()["token"]
            return {"Authorization": f"Bearer {t}"}

        admin = token("admin.ti")
        respaldo = http.post("/api/v1/plataforma/respaldos", headers=admin, json={"etiqueta": "antes demo"}).json()
        assert respaldo["nombre"].endswith("antes-demo.db")

        preparar_cuenta(http, token)  # cambios posteriores al respaldo
        assert http.get("/api/v1/clientes", headers=token("asesor.bogota")).json()["total"] == 1

        r = http.post(f"/api/v1/plataforma/respaldos/{respaldo['nombre']}/restauracion", headers=admin).json()
        assert (config.dir_salidas / r["auditoria_previa_exportada"]).exists()
        assert http.get("/api/v1/clientes", headers=token("asesor.bogota")).json()["total"] == 0
        v = http.get("/api/v1/auditoria/verificacion", headers=token("auditor")).json()
        assert v["integra"] is True  # la cadena restaurada + el registro de la restauración sigue íntegra

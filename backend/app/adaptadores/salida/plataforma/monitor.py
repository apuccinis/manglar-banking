"""Estado de la plataforma local, presentado contra los componentes AWS de la Figura 5 (caso real)."""

import platform
import time
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, inspect, text

# Componente del prototipo -> componente del caso real (Figura 5 – Infraestructura, Parcial3_Grupo5.pdf p. 7).
EQUIVALENCIAS = [
    ("Base de datos", "SQLite (archivo local)", "Aurora PostgreSQL Multi-AZ (escritor zona A, réplica zona B)"),
    ("Aplicación", "Un proceso uvicorn + FastAPI", "Microservicios en Amazon EKS (nodos EC2 en subredes privadas)"),
    ("Balanceo y API", "Proxy de Vite / CORS", "Amazon API Gateway + Application Load Balancer"),
    ("Seguridad perimetral", "JWT local", "AWS WAF + Shield (DDoS)"),
    ("Eventos", "Bus en memoria", "Amazon MSK (Kafka)"),
    ("Data lake y BI", "salidas/data_lake (JSONL)", "S3 Data Lake + Amazon Redshift"),
    ("Observabilidad", "Logs a consola", "CloudWatch + SIEM"),
    ("Respaldo", "Copias del archivo .db", "AWS Backup + región DR"),
]


class MonitorPlataformaLocal:
    def __init__(self, motor: Engine, carpetas: dict[str, Path], suscriptores: Any):
        self._motor = motor
        self._carpetas = carpetas
        self._suscriptores = suscriptores
        self._inicio = time.monotonic()

    def estado(self) -> dict[str, Any]:
        inicio = time.perf_counter()
        with self._motor.connect() as con:
            con.execute(text("SELECT 1"))
            latencia_ms = round((time.perf_counter() - inicio) * 1000, 2)
            tablas = inspect(con).get_table_names()
            filas = {
                t: con.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar() for t in tablas if t != "alembic_version"
            }
            modo = con.execute(text("PRAGMA journal_mode")).scalar() if self._motor.dialect.name == "sqlite" else None
        ruta_db = self._motor.url.database
        tamano = Path(ruta_db).stat().st_size if ruta_db and Path(ruta_db).exists() else None
        return {
            "servicio": "Manglar API",
            "estado": "OPERATIVO",
            "uptime_segundos": int(time.monotonic() - self._inicio),
            "python": platform.python_version(),
            "base_datos": {
                "motor": self._motor.dialect.name,
                "latencia_ms": latencia_ms,
                "modo_journal": modo,
                "tamano_bytes": tamano,
                "filas_por_tabla": filas,
            },
            "bus_eventos": self._suscriptores(),
            "almacenamiento": {
                nombre: sum(1 for a in carpeta.rglob("*") if a.is_file()) if carpeta.exists() else 0
                for nombre, carpeta in self._carpetas.items()
            },
            "equivalencias_cloud": [{"capa": c, "prototipo": p, "caso_real": r} for c, p, r in EQUIVALENCIAS],
        }

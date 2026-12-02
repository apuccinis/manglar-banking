# Manglar

**Manglar** es el prototipo del **"ERP Bancario Integral Cloud"** del Taller Final de Diseño de Software 1, hecho por el
Grupo 5 (Ernesto Acosta, Andrés Martínez, Alejandro Puccini). Implementa la **Arquitectura Clean** que el grupo modeló
en Enterprise Architect: un Core Banking transaccional (captación, colocación y operaciones) y los módulos de clientes,
riesgos, gestión financiera, canales, BI y gobierno, con los 20 casos de uso del enunciado. El banco "Manglar" es
ficticio y todos los datos son de prueba.

- Enunciado y solución del grupo (diagramas EA): [`docs/referencia/`](docs/referencia/)
- Arquitectura, decisiones y camino a AWS: [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md)
- Matriz de casos de uso UC-001…UC-020: [`docs/CASOS_DE_USO.md`](docs/CASOS_DE_USO.md)
- Guion de demo de 5–7 minutos: [`docs/GUION_DEMO.md`](docs/GUION_DEMO.md)

## Cómo correrlo

**Requisitos** (instalar antes, una sola vez):

- [Python 3.12 o superior](https://www.python.org/downloads/)
- [uv](https://docs.astral.sh/uv/), el gestor de paquetes de Python: `pip install uv`
- [Node.js 20 o superior](https://nodejs.org/) (incluye npm)

**Arranque** (desde la carpeta del proyecto; los puertos 5173 y 8000 deben estar libres):

```bash
git clone https://github.com/apuccinis/manglar-banking.git
cd manglar-banking
git checkout prototipo
```

```powershell
# Windows (PowerShell). El -ExecutionPolicy Bypass evita el error
# "la ejecución de scripts está deshabilitada" sin cambiar la configuración del equipo.
powershell -ExecutionPolicy Bypass -File .\dev.ps1
```

```bash
# Linux / macOS / Git Bash
./dev.sh          # o: make dev
```

El script instala dependencias, crea la base de datos, carga los datos demo (unos 20 s la primera vez) y levanta:

- Interfaz: http://localhost:5173
- API y Swagger (agrupado por módulo): http://localhost:8000/docs

Para detener todo: `Ctrl+C` en la misma terminal. Si `uv` quedó instalado pero no está en el PATH, los scripts usan
`python -m uv` automáticamente.

Con Docker: `docker compose up --build` y abrir http://localhost:8080 (configuración incluida, no probada en la
máquina de desarrollo; el camino verificado es el script anterior).

Otros comandos (desde `backend/`; si `uv` no está en el PATH, usa `python -m uv`):

```bash
uv run pytest                                   # 130 tests: dominio, casos de uso y API
uv run ruff check . && uv run lint-imports      # estilo y regla de dependencia de la Arquitectura Clean
uv run python -m app.infraestructura.cierre_diario   # batch de cierre diario
make reiniciar                                  # desde la raíz: borra la BD y vuelve a sembrar
```

## Usuarios demo

Contraseña de todos: **`Demo2026!`** (credenciales de prueba, solo para uso local). En el login hay botones para elegirlos.

| Usuario | Rol | Qué puede hacer |
|---|---|---|
| `cliente.personal` | Cliente personal | Abrir cuentas, ver productos y movimientos, transferir (interna y ACH), pagar PSE y cuotas, constituir CDT, solicitar crédito |
| `cliente.empresa` | Cliente corporativo | Lo mismo por el portal empresarial (canal CORPORATIVO) |
| `asesor.bogota` (y `.medellin`, `.cali`, `.barranquilla`, `.bucaramanga`) | Asesor comercial | Vincular y actualizar clientes, abrir cuentas, constituir CDT, radicar créditos |
| `cajero.bogota` (y las otras cuatro ciudades) | Cajero | Consignaciones, retiros y pagos de cuotas en oficina |
| `analista.bogota` | Analista de crédito | Evaluar, aprobar hasta $ 50.000.000, desembolsar, cartera y cobranza |
| `gerente.bogota` (y `.medellin`, `.cali`, `.barranquilla`, `.bucaramanga`) | Gerente de oficina | Lo del analista, aprobando hasta $ 200.000.000, solo para clientes de su ciudad |
| `director.financiero` | Director financiero | Contabilidad, balance de prueba, comité de crédito (sin tope), tablero BI |
| `oficial.riesgos` | Oficial de riesgos | Alertas AML, fraude y crédito; informes regulatorios |
| `oficial.seguridad` | Oficial de seguridad | Usuarios y roles |
| `auditor` | Auditor interno | Consulta de auditoría y verificación de la cadena de integridad |
| `admin.ti` | Administrador de TI | Estado de la infraestructura, respaldos, canales, cierre diario |

## Mapa de capas

| Paquete EA (`Parcial3_Grupo5.pdf`) | Carpeta |
|---|---|
| 1. Capa entidades o Entidades | `backend/app/entidades/` |
| 3. Casos de uso o Servicios | `backend/app/casos_uso/` (un módulo por bloque de la Figura 4 + `puertos/`) |
| 2. Adaptadores de Entrada y Salida | `backend/app/adaptadores/entrada/` y `backend/app/adaptadores/salida/` |
| 4. Infraestructura Frameworks, Drivers, Cloud | `backend/app/infraestructura/` |
| Canales de entrada | `frontend/` (React + Vite + Tailwind) |

Las dependencias solo apuntan hacia adentro, y **import-linter** lo verifica en cada commit y en la CI: las entidades y
los casos de uso no importan FastAPI, SQLAlchemy, Pydantic ni JWT.

## Del prototipo al caso real (resumen)

| Prototipo | Caso real (Figura 5 del Grupo 5) | Qué cambia en el código |
|---|---|---|
| SQLite | Aurora PostgreSQL Multi-AZ (escritor + réplica) | `DATABASE_URL` y el adaptador de persistencia; mismas migraciones |
| Bus de eventos en memoria | Amazon MSK (Kafka) | Otra implementación del puerto `PublicadorEventos` |
| Un proceso uvicorn | Microservicios en Amazon EKS detrás de ALB y API Gateway, con WAF + Shield | Dockerfile listo; un microservicio por módulo de `casos_uso/` |
| Mocks de centrales, UIAF, ACH/PSE | Integraciones reales | Nuevos adaptadores con los mismos puertos |
| `salidas/data_lake/` | S3 Data Lake + Redshift | Adaptador S3 |
| Copia del `.db` | AWS Backup + región DR | — |

El detalle completo está en [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md#del-prototipo-al-caso-real).

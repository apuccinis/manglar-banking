# CLAUDE.md — Manglar: prototipo del ERP Bancario Integral Cloud (Grupo 5)

## Contexto

Prototipo del Taller Final de Diseño de Software 1. Implementa la **Arquitectura Clean** que el Grupo 5
(Ernesto Acosta, Andrés Martínez, Alejandro Puccini) modeló en Enterprise Architect.

**Nombre del producto: Manglar** (repositorio y carpeta: `manglar-banking`). Úsalo en la interfaz (logo de texto, título de la pestaña, login),
en el título y la descripción de la API (Swagger), en el README y en los documentos. El banco ficticio que lo usa se llama igual,
"Manglar", sin referencias a bancos reales. La primera vez que aparezca en el README, aclara que es el prototipo
del "ERP Bancario Integral Cloud" del enunciado.

- **Entrega: link de GitHub + rama, 2 de diciembre de 2026, 20:00.** Calificación: 100 % completo / 60 % parcial.
  → Se priorizan flujos completos de punta a punta sobre la amplitud. La rama debe arrancar siempre.

Es un prototipo: **SQLite**, integraciones externas **simuladas** y todo corre en local. Pero la estructura
es la de producción: cambiar SQLite por Aurora PostgreSQL, o el bus en memoria por Kafka, debe ser
**cambiar un adaptador**, sin tocar casos de uso ni entidades. Ese es el punto que se está evaluando.

## Documentos de referencia (`docs/referencia/`)

Los documentos del curso están dentro del proyecto. Son la **fuente de verdad**; este CLAUDE.md es un resumen operativo de ellos.

| Archivo | Qué es | Para qué usarlo |
|---|---|---|
| `Especificaciones del Parcial 2026-30.pdf` | Enunciado del profesor | Requisitos: actores, dominios funcionales, catálogo UC-001…UC-020, componentes cloud esperados |
| `Parcial3_Grupo5.pdf` | Solución del grupo: los 5 diagramas EA explicados | Arquitectura a implementar: capas, entidades con columnas y tipos, adaptadores, módulos, infraestructura AWS |

Reglas:
- **Léelos al empezar** la sesión de trabajo, antes de planear. Los PDFs tienen texto e imágenes: mira las páginas de diagramas, no solo el texto extraído.
- **Prioridad si algo no coincide:** el PDF de la solución del grupo manda sobre este CLAUDE.md en nombres, campos y relaciones;
  el enunciado manda en requisitos. Si encuentras una diferencia, sigue la fuente, anótala en `docs/ARQUITECTURA.md` → "Decisiones" y corrige este archivo.
- **No modifiques ni muevas** nada de `docs/referencia/`. Se commitea tal cual, para que el evaluador lo vea junto al código.
- En la documentación, cita la fuente: por ejemplo, "Figura 2 – Capa entidades, `Parcial3_Grupo5.pdf` p. 3".

## Stack

- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x (estilo tipado `Mapped[]`), Alembic, SQLite,
  PyJWT, hash de contraseñas con argon2 o bcrypt. Gestor de paquetes: **uv**. Calidad: Ruff, pytest, import-linter.
- **Frontend:** React + TypeScript + Vite, Tailwind CSS, React Router, TanStack Query, Recharts. Gestor: npm.
- Usa las versiones estables actuales al instalar; no fijes versiones de memoria.

## Comandos

Mantén esta sección al día si algo cambia.

```bash
# Backend
cd backend && uv sync                                  # sin uv en el PATH: python -m uv …
uv run alembic upgrade head
uv run python -m app.infraestructura.seed            # carga datos demo
uv run uvicorn app.infraestructura.main:app --reload  # API + Swagger en http://localhost:8000/docs
uv run pytest
uv run ruff check . && uv run lint-imports
uv run python -m app.infraestructura.cierre_diario [--fecha AAAA-MM-DD]   # batch de cierre diario

# Frontend
cd frontend && npm install && npm run dev             # http://localhost:5173

# Todo junto (desde la raíz)
make dev        # o ./dev.sh (Git Bash) o .\dev.ps1 (Windows sin make): levanta backend y frontend
```

## Arquitectura: paquetes EA → código

Cada paquete del modelo EA tiene su carpeta. Los nombres son los mismos para que la trazabilidad sea obvia.

| Paquete EA | Carpeta | Contiene |
|---|---|---|
| 1. Capa entidades o Entidades | `backend/app/entidades/` | Entidades, value objects (`Dinero`, `TasaEA`, `Documento`), reglas puras del dominio, errores de dominio, eventos de dominio |
| 3. Casos de uso o Servicios | `backend/app/casos_uso/` | Un módulo por dominio del diagrama "Casos de uso" + `puertos/` (interfaces de entrada y salida) |
| 2. Adaptadores de Entrada y Salida | `backend/app/adaptadores/entrada/` y `backend/app/adaptadores/salida/` | Entrada: controllers REST (routers) y presenters (schemas), consumidores de eventos, batch de cierre diario. Salida: repositorios SQLAlchemy, gateways simulados, bus de eventos |
| 4. Infraestructura Frameworks, Drivers, Cloud | `backend/app/infraestructura/` | Config, motor de BD, seguridad (JWT/hash), contenedor de dependencias (composition root), `main.py`, seed |
| Canales de entrada (diagrama general) | `frontend/` | SPA que simula portal web, portal empresarial, oficinas/cajas y backoffice según el rol |

Fuentes del mapeo: Figura 4 – Casos de uso (`Parcial3_Grupo5.pdf` p. 5), con 9 módulos. La Figura 1 (p. 2) agrupa en 6 módulos
("Riesgos y finanzas", "Gobierno, BI y canales"); se sigue la Figura 4 porque es la del paquete "3. Casos de uso".
La Figura 3 (p. 4) incluye además dos adaptadores de entrada que el prototipo **no implementa** y quedan como `DISEÑADO`:
BFF GraphQL (app móvil) y API Open Banking (OAuth 2.0). El prototipo expone solo REST.

```
backend/app/
├── entidades/            # clientes.py, captacion.py, colocacion.py, operaciones.py, auditoria.py, valores.py, errores.py, eventos.py, parametros.py
├── casos_uso/
│   ├── puertos/          # salida.py: repositorios, UnidadDeTrabajo, CentralRiesgo, ListasRestrictivas, PasarelaPagos, Notificador, PublicadorEventos, AlmacenDataLake, Reloj
│   ├── clientes/         # UC-001
│   ├── captacion/        # UC-002..005
│   ├── colocacion/       # UC-006..009, UC-011
│   ├── operaciones/      # UC-010
│   ├── finanzas/         # UC-012
│   ├── riesgos/          # UC-013
│   ├── bi/               # UC-018
│   ├── canales/          # UC-020
│   └── gobierno/         # UC-014..017, UC-019
├── adaptadores/
│   ├── entrada/
│   │   ├── api_rest/     # routers/ (controllers), schemas/ (presenters), manejo de errores
│   │   ├── eventos/      # consumidores del bus (notificaciones, monitoreo AML, BI)
│   │   └── batch/        # cierre_diario.py
│   └── salida/
│       ├── persistencia/ # modelos ORM, mapeadores ORM <-> entidad, repositorios, UoW
│       ├── centrales_riesgo/  ├── listas_restrictivas/  ├── pagos/
│       ├── reportes/     ├── notificaciones/  ├── data_lake/  └── eventos/   # bus en memoria
└── infraestructura/      # config.py, db.py, seguridad.py, contenedor.py, main.py, seed.py
```

### Regla de dependencia (no negociable)

- `entidades/` solo importa la librería estándar (`dataclasses`, `decimal`, `datetime`, `enum`, `hashlib`...).
- `casos_uso/` importa solo `entidades/` y sus propios `puertos/`.
- `adaptadores/` importa `casos_uso/` y `entidades/`. Nunca al revés.
- `infraestructura/` es lo único que conoce todo: arma las dependencias y arranca FastAPI.
- FastAPI, SQLAlchemy, Pydantic y JWT **no aparecen** en `entidades/` ni en `casos_uso/`.
  Un contrato de **import-linter** en `pyproject.toml` lo verifica y debe pasar siempre.
- Los routers no tienen lógica de negocio: validan la entrada, llaman al caso de uso y presentan la respuesta.
- Los modelos ORM **no son** las entidades. El repositorio mapea entre ambos.

### Patrones

- **Caso de uso** = clase con `ejecutar(comando) -> resultado`. Dependencias por constructor, tipadas con los puertos (`typing.Protocol` o ABC).
- **Unidad de Trabajo:** una operación de negocio = una transacción de BD. `Transaccion` + `AsientoContable` + `RegistroAuditoria`
  se guardan en la misma UoW; si algo falla, se revierte todo. Así se cumple "operación registrada, validada, contabilizada y auditada" (resultado del caso de uso principal).
- **Eventos de dominio** (`ClienteVinculado`, `TransaccionRegistrada`, `CreditoDesembolsado`, `CuotaPagada`, `AlertaRiesgoGenerada`...) se publican **después del commit**
  por el puerto `PublicadorEventos`. Consumidores: notificaciones, monitoreo AML y agregados de BI.
- **Errores de dominio** (`SaldoInsuficiente`, `ClienteSinKYC`, `ExcedeAtribucion`, `CuentaInactiva`...) heredan de `ErrorDominio`
  y se traducen a HTTP 4xx en un único manejador del adaptador REST. Formato: `{"codigo": "...", "mensaje": "..."}`.
- **Reloj como puerto**: nada de `datetime.now()` en entidades o casos de uso; así el batch y los tests pueden simular fechas.

## Modelo de entidades (fuente: diagrama EA "Capa entidades")

Resumen transcrito de `Parcial3_Grupo5.pdf` p. 3.
Respeta nombres de tablas y columnas. `*` = obligatorio.

- **Cliente**: id_cliente PK; *tipo_cliente char(2) (`PN` persona natural / `PJ` empresa); *tipo_documento (CC, CE, NIT, PA, TI); *numero_documento único; *nombre_razon_social; email; telefono; *ciudad; *estado_kyc; *fecha_vinculacion.
- **ExpedienteKYC**: id_expediente PK; *id_cliente FK; *nivel_riesgo_sarlaft (BAJO, MEDIO, ALTO); url_documentos; fecha_verificacion; *estado.
- **EvaluacionRiesgo**: id_evaluacion PK; *id_cliente FK; *tipo_riesgo (CREDITICIO, FRAUDE, AML, OPERACIONAL); puntaje numeric(7,2); alerta boolean; *fecha.
- **CuentaDeposito**: id_cuenta PK; *id_cliente FK; *numero_cuenta único; *tipo (AHORRO, CORRIENTE); *saldo_disponible; cupo_sobregiro; *estado; *fecha_apertura.
- **CDT**: id_cdt PK; *id_cliente FK; *monto; *tasa_ea numeric(7,4); *plazo_dias; *fecha_vencimiento; renovacion_automatica; *estado.
- **Credito**: id_credito PK; *id_cliente FK; id_cuenta_desembolso FK → CuentaDeposito (0..1); *linea (HIPOTECARIO, VEHICULAR, EDUCATIVO, LIBRE_INVERSION); *monto; *tasa_ea; *plazo_meses; *saldo_capital; dias_mora; *estado.
- **CuotaAmortizacion**: id_cuota PK; *id_credito FK; *numero; *fecha_vencimiento; *capital; *interes; *estado (PENDIENTE, PAGADA, VENCIDA).
- **Transaccion**: id_transaccion PK bigint; *id_cuenta FK; *tipo; *canal; *valor; *fecha_hora; referencia; *estado.
- **AsientoContable**: id_asiento PK bigint; *id_transaccion FK (1 transacción → 1..* asientos); *cuenta_puc; debito; credito; *fecha_contable.
- **RegistroAuditoria**: id_evento PK bigint; *entidad; *accion; *usuario; ip_origen; *fecha_hora; *hash_integridad char(64).

Relaciones: Cliente 1—0..* (ExpedienteKYC, EvaluacionRiesgo, CuentaDeposito, CDT, Credito); Credito 1—1..* CuotaAmortizacion;
CuentaDeposito 1—0..* Transaccion; Transaccion 1—1..* AsientoContable.

**Extensiones permitidas** (documéntalas en `docs/ARQUITECTURA.md` como extensiones al modelo EA):
`Usuario` (username, hash, rol, ciudad, id_cliente opcional) para UC-015; `Canal` (código, habilitado) para UC-020;
en `RegistroAuditoria`, `id_afectado` y `detalle` (JSON) para que la auditoría sea útil;
en `CDT`, `id_cuenta_fondeo` (FK opcional a CuentaDeposito), porque la Figura 2 no relaciona CDT con cuenta y hace falta saber dónde abonar al vencimiento.
Desembolsos y pagos de cuota se ligan al crédito por `Transaccion.referencia` (`CRE-<id_credito>`), porque Transaccion no tiene FK a Credito.
Una transferencia entre cuentas = dos `Transaccion` (débito y crédito) con la misma `referencia`.

### Tipos en SQLite (y por qué)

- **Dinero:** siempre `Decimal` en el dominio. **Nunca `float`.** SQLite no tiene decimal exacto, así que un `TypeDecorator`
  `Dinero` guarda **centavos como INTEGER** en SQLite y se mapea a `NUMERIC(18,2)` en PostgreSQL. Las tasas, igual, con 4 decimales.
  Redondeo a centavos con `ROUND_HALF_UP`; la última cuota absorbe el residuo.
- **PK bigint:** `BigInteger().with_variant(Integer, "sqlite")` (SQLite solo autoincrementa `INTEGER PRIMARY KEY`).
- **inet** → `String(45)`.
- En cada conexión: `PRAGMA foreign_keys=ON` (SQLite las trae apagadas) y `PRAGMA journal_mode=WAL`.
- **Alembic** desde el inicio, con `render_as_batch=True` (SQLite no soporta bien `ALTER TABLE`). Las mismas migraciones deben servir para PostgreSQL.
- **Concurrencia:** las operaciones que leen y actualizan saldo, o la cadena de auditoría, abren la transacción con `BEGIN IMMEDIATE` en SQLite.
  En PostgreSQL esto sería `SELECT ... FOR UPDATE` o una columna de versión. Esa decisión vive solo en el adaptador de persistencia.

## Reglas de negocio

Los valores numéricos son ilustrativos y van en un solo módulo, `entidades/parametros.py`, no regados por el código.

- **Vinculación (UC-001):** se consultan listas restrictivas (UIAF simulada). Si el documento aparece, se rechaza y se genera una alerta AML.
  Se crea un ExpedienteKYC con nivel SARLAFT. No se abren productos si `estado_kyc != APROBADO`.
- **Cuentas (UC-002/003):** número de cuenta generado con prefijo por tipo. Ahorro: el saldo nunca queda negativo.
  Corriente: puede bajar hasta `-cupo_sobregiro`. Los intereses de ahorro se causan a diario en el batch: `saldo × ((1+EA)^(1/365) − 1)`.
- **CDT (UC-004):** plazo mínimo 30 días, monto mínimo parametrizable, tasa EA según una tabla de plazos. Se fondea debitando una cuenta del cliente.
  Al vencimiento (batch): interés `monto × ((1+EA)^(días/365) − 1)`. Se renueva si `renovacion_automatica`; si no, se abona capital + interés a la cuenta. No se cancela antes del vencimiento.
- **Crédito (UC-006→009):** estados `SOLICITADO → EN_EVALUACION → APROBADO | RECHAZADO → DESEMBOLSADO → AL_DIA | EN_MORA → PAGADO`.
  - Evaluación: puntaje de la central de riesgo simulada + nivel SARLAFT + alertas → recomendación (≥ 650 aprobar, 500–649 revisión, < 500 rechazar). Queda guardada como EvaluacionRiesgo CREDITICIO.
  - **Atribuciones:** analista aprueba hasta $50.000.000, gerente de oficina hasta $200.000.000, por encima comité (director financiero). Aprobar por encima de la atribución propia lanza `ExcedeAtribucion`.
  - Desembolso: a una cuenta ACTIVA del mismo cliente. Genera la Transaccion de desembolso, los asientos y la tabla de amortización con **sistema francés** (cuota fija):
    `i = (1+EA)^(1/12) − 1`, `cuota = P·i / (1 − (1+i)^−n)`.
  - Pago de cuota: primero interés, luego capital; actualiza `saldo_capital`. Si el saldo llega a 0, el crédito pasa a PAGADO.
  - `dias_mora` = días desde la cuota vencida impaga más antigua (lo recalcula el batch). Cartera por rangos: 1–30, 31–60, 61–90, > 90 (UC-011).
- **Operaciones (UC-010):** consignación, retiro, transferencia interna, transferencia ACH y pago PSE (ambos simulados), pago de cuota. Cada una lleva `canal`
  (OFICINA, WEB, MOVIL, CORPORATIVO, H2H, BATCH); un canal deshabilitado (UC-020) rechaza la operación.
- **Contabilidad (UC-012):** toda Transaccion genera asientos por **partida doble** (Σ débitos = Σ créditos; es un invariante con test).
  Plan de cuentas simplificado tipo CUIF en un archivo de configuración, con códigos marcados como ilustrativos. Vistas: libro diario y balance de prueba que cuadra.
- **Riesgos (UC-013):** una operación en efectivo ≥ umbral (por defecto $10.000.000, configurable) genera EvaluacionRiesgo AML con `alerta=true`.
  Regla de fraude simple: muchas operaciones en poco tiempo o un retiro mucho mayor al promedio del cliente → alerta FRAUDE.
- **Auditoría (UC-019):** toda escritura deja un RegistroAuditoria. `hash_integridad = SHA-256(hash_anterior + JSON canónico del evento)`: una cadena **append-only**.
  Hay un endpoint que recorre la cadena y reporta el primer eslabón alterado.

## Roles (actores del enunciado) y permisos

| Rol | Puede |
|---|---|
| CLIENTE_PERSONAL / CLIENTE_CORPORATIVO | Ver sus productos, saldos y movimientos; transferir; pagar PSE y cuotas; solicitar crédito; constituir CDT (canal WEB/MOVIL/CORPORATIVO) |
| ASESOR | Vincular y actualizar clientes, abrir cuentas, constituir CDT, radicar solicitudes de crédito |
| CAJERO | Consignaciones, retiros y pagos en oficina |
| ANALISTA_CREDITO | Evaluar y aprobar o rechazar hasta su atribución; gestionar cartera y cobranza |
| GERENTE_OFICINA | Lo del analista hasta su atribución; supervisar su ciudad |
| DIRECTOR_FINANCIERO | Contabilidad, balance, comité de crédito, dashboard BI |
| OFICIAL_RIESGOS | Alertas de crédito, fraude y AML; reportes regulatorios |
| OFICIAL_SEGURIDAD | Usuarios y roles (UC-015) |
| AUDITOR | Solo lectura de auditoría y verificación de integridad |
| ADMIN_TI | Estado de la infraestructura, respaldo y restauración, canales |

Actores del enunciado sin rol propio (catálogo de casos de uso) y a qué rol se asignan en el prototipo:
"Operaciones" (UC-008, UC-009) → ANALISTA_CREDITO y GERENTE_OFICINA; "Analista de cartera" (UC-011) → ANALISTA_CREDITO;
"Comité" (UC-007) → DIRECTOR_FINANCIERO; "Cumplimiento" (UC-014) → OFICIAL_RIESGOS; "Gobierno de datos" (UC-018) → DIRECTOR_FINANCIERO;
"Continuidad / TI" (UC-017) y "Administrador de canales" (UC-020) → ADMIN_TI.

Hay un usuario demo por rol, creado en el seed (por ejemplo `cajero.bogota` / `Demo2026!`), y los usuarios están listados en el README. Son credenciales de prueba, solo para local.

## Integraciones simuladas (adaptadores de salida)

Todas deterministas, para que la demo sea repetible:

- **Centrales de riesgo (Datacrédito / TransUnion):** puntaje 150–950 derivado del hash de `numero_documento`.
- **UIAF / listas restrictivas:** archivo JSON con algunos documentos marcados.
- **Pagos (ACH, CENIT, PSE):** aprueba, salvo que la referencia contenga `RECHAZO`.
- **Notificaciones (SMS, correo, push):** se escriben en el log y en una tabla visible en la UI.
- **Reportes Superfinanciera / DIAN:** CSV en `salidas/reportes/`.
- **Data Lake:** JSONL particionado por fecha en `salidas/data_lake/` (simula S3).
- **Event streaming:** bus en memoria (simula Amazon MSK / Kafka).

## Del prototipo al caso real

Esta tabla debe aparecer, ampliada, en `docs/ARQUITECTURA.md` (sección "Del prototipo al caso real"), y resumida en el README.
La columna del caso real sale del diagrama "4. Infraestructura" del grupo (Figura 5, `Parcial3_Grupo5.pdf` p. 7).
Lo marcado con *(complemento)* **no aparece** en la Figura 5 (KMS, ElastiCache, DynamoDB, Cognito / IAM Identity Center,
Secrets Manager, VPN, CronJob / EventBridge): son propuestas para cubrir lo que pide el enunciado y así deben documentarse.

| Prototipo | Caso real (AWS, diagrama Grupo 5) | Qué cambia en el código |
|---|---|---|
| SQLite en un archivo | **Aurora PostgreSQL** Multi-AZ (escritor en zona A, réplica en zona B), cifrado con KMS *(complemento)*; BD separadas para Core Banking y ERP | `DATABASE_URL` + driver psycopg; las mismas migraciones Alembic; `Dinero` → `NUMERIC(18,2)`; `SELECT … FOR UPDATE`; consultas de lectura y BI a la réplica |
| Sin caché ni NoSQL | ElastiCache (Redis) para sesiones y saldos consultados; DynamoDB para expedientes digitales *(complemento: el enunciado pide "RDBMS, NoSQL, caché")* | Nuevos adaptadores detrás de los mismos puertos |
| Bus de eventos en memoria | **Amazon MSK (Kafka)**, un topic por dominio, con *outbox pattern* | Implementar `PublicadorEventos` con un productor Kafka y una tabla outbox |
| Un proceso uvicorn | Microservicios en contenedores en **Amazon EKS** (nodos EC2 en subredes privadas de dos AZ) detrás de un **ALB** | Dockerfile listo; cada módulo de `casos_uso/` es la frontera natural de un microservicio |
| Middleware FastAPI | **Amazon API Gateway** + **AWS WAF** + **Shield** (DDoS) | Rate limiting y validación de tokens en el gateway |
| JWT con secreto local, usuarios en SQLite | IdP corporativo (Cognito / IAM Identity Center) con MFA; OAuth 2.0 / OIDC para la API Open Banking (Figura 3); Secrets Manager *(complemento)* | Un adaptador de autenticación que valida los tokens del IdP |
| Mocks de centrales, UIAF, ACH/PSE, SFC/DIAN | Integraciones reales por VPN o conectividad privada *(complemento)*, H2H | Nuevos adaptadores con los mismos puertos |
| `salidas/data_lake/` | **S3 Data Lake** + **Redshift** para BI | Adaptador S3 (boto3); los dashboards leen de Redshift |
| Logs a consola | **CloudWatch** (logs, métricas, trazas) + **SIEM** | Logs JSON estructurados con correlation-id, listos para enviar |
| Copia del archivo `.db` | **AWS Backup**, snapshots de Aurora, región de recuperación (DR) | — |
| Comando CLI de cierre diario | Kubernetes CronJob o EventBridge Scheduler *(complemento)* | El mismo caso de uso |

Justificación de SQLite: es un prototipo de un solo usuario a la vez. El caso real (260.000 clientes, 500 colaboradores,
5 ciudades, canales 24/7) necesita escrituras concurrentes, replicación y alta disponibilidad, que SQLite no ofrece.

## Plan de trabajo

Se trabaja por fases cerradas. Cada fase termina con algo que corre, `pytest`, `ruff` y `lint-imports` en verde,
`docs/CASOS_DE_USO.md` actualizado y un commit. Si el tiempo no alcanza, es mejor tener menos fases completas que todas a medias.
La fase 5 se hace siempre antes de entregar.

0. **Andamiaje:** monorepo `backend/` + `frontend/`, rama `prototipo`, `.gitignore`, `make dev` o `dev.sh`;
   las 4 carpetas de capas, el contrato de import-linter, SQLite configurado, Alembic y `/health`; frontend con login y menú según el rol.
1. **Núcleo transaccional (P0):** entidades, puertos, UoW, repositorios y bus en memoria; auth JWT por rol; UC-001, UC-002, UC-003, UC-005 y UC-010;
   asientos y auditoría automáticos. Seed: 5 ciudades (Bogotá, Medellín, Cali, Barranquilla, Bucaramanga), unas 40 personas naturales
   y 10 empresas, unos 3 meses de movimientos, un cliente en lista restrictiva. Pantallas: portal del cliente y oficina (vinculación, apertura, caja).
2. **Captación a plazo y colocación (P1):** UC-004 y UC-006 a UC-009 con atribuciones y amortización francesa; batch de cierre diario.
   Pantallas: simulador y solicitud de crédito, bandeja de evaluación, detalle del crédito con su tabla de amortización.
3. **Control y analítica (P1):** UC-012 (libro diario y balance de prueba), UC-013 (bandeja de alertas), UC-019 (consulta y verificación de la cadena)
   y UC-018 (dashboard + exportación al data lake).
4. **Complementos (P2):** UC-011, UC-014, UC-015, UC-016, UC-017 y UC-020; Dockerfile, `docker-compose.yml` y un workflow de GitHub Actions con lint y tests.
5. **Documentación:**
   - `README.md`: qué es, cómo correrlo en 3 comandos, usuarios demo, mapa de capas y "Del prototipo al caso real" resumido.
   - `docs/ARQUITECTURA.md`: diagrama Mermaid de las capas con los nombres de EA, tabla paquete EA → carpeta, regla de dependencia y cómo se verifica,
     extensiones al modelo, "Decisiones" y la sección completa "Del prototipo al caso real".
   - `docs/CASOS_DE_USO.md`: matriz UC-001…UC-020 → clase del caso de uso → endpoint → pantalla → test, con estado `HECHO` / `PARCIAL` / `DISEÑADO`
     (este último con una línea de cómo se haría).
   - `docs/GUION_DEMO.md`: recorrido de 5–7 minutos. Vinculación, cuenta y consignación; solicitud de crédito; el analista intenta aprobar
     por encima de su atribución y se bloquea; el gerente aprueba; desembolso y pago de cuota; el auditor verifica la cadena;
     el director ve el balance y el dashboard.

**Terminado** significa:
- `make dev` levanta todo desde cero, con migraciones y seed.
- El guion de demo corre sin errores.
- `lint-imports` pasa.
- Están en verde los tests, incluidos partida doble, amortización, atribuciones y cadena de auditoría.
- Todo está commiteado en `prototipo`, y la rama se publica (push) si hay remoto.

## Convenciones

- El dominio va en español, con los nombres del modelo EA. Python en snake_case, clases en PascalCase. La UI en español.
  Moneda COP con formato `$ 1.234.567,89`, fechas `dd/mm/aaaa`, zona horaria `America/Bogota`.
- API: `/api/v1/<recurso>`, JSON. Swagger agrupado por módulo (tags = módulos del diagrama de casos de uso).
- **Tests:** cada regla del dominio tiene test unitario. Cada caso de uso tiene al menos el camino feliz y un fallo, con repositorios falsos en memoria.
  Los tests de API corren contra SQLite en memoria. Hay un test que verifica la partida doble y otro la cadena de auditoría.
- Antes de cerrar una fase: `pytest`, `ruff check` y `lint-imports` en verde, y `docs/CASOS_DE_USO.md` actualizado.
- **Git:** se trabaja en la rama `prototipo`. Commits pequeños, en español, con prefijo (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
  No se commitean `*.db`, `.env`, `salidas/` ni `node_modules/`.
- Si tomas una decisión de diseño menor, no preguntes: decide y anótala en `docs/ARQUITECTURA.md` → "Decisiones".

## Qué NO hacer

- Lógica de negocio en routers o en componentes React.
- `float` para dinero o tasas.
- Llamadas a servicios externos reales o credenciales reales.
- Borrar o modificar registros de auditoría.
- Agregar funciones fuera del catálogo UC-001…UC-020 sin anotarlo.
- Dejar la rama sin arrancar: si una fase queda a medias, lo que falta va detrás de un "pendiente" documentado, no roto.

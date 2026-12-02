# Arquitectura de Manglar

Manglar implementa la **Arquitectura Clean** que el Grupo 5 modeló en Enterprise Architect
(`docs/referencia/Parcial3_Grupo5.pdf`). Este documento conecta cada paquete del modelo con el código, explica cómo
se verifica la regla de dependencia y qué cambia para llevar el prototipo a la infraestructura AWS del diagrama.

## Capas: del modelo EA al código

Figura 1 – ArqCleanBanco (`Parcial3_Grupo5.pdf` p. 2), con los nombres de los paquetes EA:

```mermaid
flowchart LR
    subgraph CE["Canales de entrada"]
        W["Portal web / app"]
        O["Oficinas y cajas"]
        E["Portal empresarial"]
    end
    subgraph INF["4. Infraestructura Frameworks, Drivers, Cloud<br/>app/infraestructura"]
        subgraph AD["2. Adaptadores de Entrada y Salida<br/>app/adaptadores"]
            subgraph CU["3. Casos de uso o Servicios<br/>app/casos_uso"]
                subgraph EN["1. Capa entidades<br/>app/entidades"]
                    ENT["Cliente · CuentaDeposito · CDT · Credito<br/>Transaccion · AsientoContable · RegistroAuditoria"]
                end
                MOD["Core Banking: Captación · Colocación · Operaciones<br/>Clientes · Riesgos · Gestión financiera · BI · Canales · Gobierno"]
            end
            IN["Entrada: controllers REST, presenters,<br/>consumidores de eventos, batch"]
            OUT["Salida: repositorios SQLAlchemy, bus de eventos,<br/>gateways ACH/PSE, centrales, UIAF, data lake"]
        end
    end
    subgraph EXT["Sistemas externos (simulados)"]
        DB[("SQLite → Aurora PostgreSQL")]
        PAG["ACH / PSE"]
        CR["Centrales de riesgo"]
        UIAF["UIAF / listas"]
        DL["Data lake (S3)"]
    end
    CE --> IN --> MOD
    MOD --> OUT --> EXT
```

| Paquete EA | Carpeta | Contiene |
|---|---|---|
| 1. Capa entidades o Entidades | `backend/app/entidades/` | Entidades de la Figura 2, value objects (`Dinero`, `TasaEA`, `Documento`), reglas puras, errores y eventos de dominio, `parametros.py`, `plan_cuentas.py` |
| 3. Casos de uso o Servicios | `backend/app/casos_uso/` | Un módulo por bloque de la Figura 4 (`clientes`, `captacion`, `colocacion`, `operaciones`, `finanzas`, `riesgos`, `bi`, `canales`, `gobierno`) y `puertos/salida.py` |
| 2. Adaptadores de Entrada y Salida | `backend/app/adaptadores/entrada/` · `backend/app/adaptadores/salida/` | Entrada: `api_rest` (routers + schemas + manejo de errores), `eventos` (consumidores), `batch` (cierre diario). Salida: `persistencia`, `eventos` (bus), `pagos`, `centrales_riesgo`, `listas_restrictivas`, `notificaciones`, `data_lake`, `reportes`, `plataforma` |
| 4. Infraestructura Frameworks, Drivers, Cloud | `backend/app/infraestructura/` | `config.py`, `db.py`, `seguridad.py` (JWT, argon2), `contenedor.py` (composition root), `main.py`, `seed.py`, `cierre_diario.py` |
| Canales de entrada | `frontend/` | SPA React que, según el rol, hace de portal del cliente, oficina/caja o backoffice |

Los casos de uso son clases con `ejecutar(comando)`, reciben sus dependencias por constructor tipadas con los
puertos (`typing.Protocol`) y los instancia `infraestructura/contenedor.py`, una instancia nueva por petición.

## Regla de dependencia y cómo se verifica

Las dependencias apuntan hacia adentro: `infraestructura → adaptadores → casos_uso → entidades`.

- `entidades/` solo usa la librería estándar.
- `casos_uso/` usa `entidades/` y sus `puertos/`; no conoce FastAPI, SQLAlchemy, Pydantic ni JWT.
- `adaptadores/` implementa los puertos y llama a los casos de uso. Los de entrada y los de salida no se conocen entre sí.
- `infraestructura/` es lo único que conoce todo.

Tres contratos de **import-linter** en `backend/pyproject.toml` lo comprueban en cada commit y en la CI:

```text
Capas Clean: infraestructura -> adaptadores -> casos_uso -> entidades   KEPT
Entidades y casos de uso no dependen de frameworks                      KEPT
Adaptadores de entrada y de salida son independientes                   KEPT
```

Comando: `cd backend && uv run lint-imports`.

## Una operación de punta a punta

El resultado del caso de uso principal del enunciado es "operación financiera registrada, validada, contabilizada y
auditada". En código, una consignación recorre:

```mermaid
sequenceDiagram
    participant UI as Caja (React)
    participant R as Router REST
    participant CU as Consignar (caso de uso)
    participant UoW as Unidad de trabajo
    participant Bus as Bus de eventos
    UI->>R: POST /api/v1/operaciones/consignaciones
    R->>CU: ComandoEfectivo(actor, cuenta, valor)
    CU->>UoW: BEGIN IMMEDIATE
    CU->>UoW: canal habilitado · cuenta activa (validada)
    CU->>UoW: saldo + Transaccion (registrada)
    CU->>UoW: AsientoContable débito/crédito (contabilizada)
    CU->>UoW: RegistroAuditoria con hash encadenado (auditada)
    CU->>UoW: COMMIT
    CU->>Bus: TransaccionRegistrada
    Bus-->>Bus: monitoreo AML/fraude · notificación · data lake
    R-->>UI: 201 {referencia, saldo}
```

Si cualquier paso falla (saldo insuficiente, canal deshabilitado, rechazo de la pasarela), la unidad de trabajo
revierte todo: no queda transacción sin asientos ni asientos sin auditoría.

## Extensiones al modelo EA

El modelo de la Figura 2 – Capa entidades (`docs/referencia/Parcial3_Grupo5.pdf` p. 3) se respeta en nombres de
tablas, columnas y tipos. Estas son las extensiones, todas opcionales (nullable) o en tablas nuevas:

| Dónde | Extensión | Por qué |
|---|---|---|
| Tabla nueva `usuario` | username, hash, rol, nombre, ciudad, id_cliente | UC-015 (identidades y accesos) |
| Tabla nueva `canal` | código, nombre, habilitado | UC-020 (un canal deshabilitado rechaza operaciones) |
| Tabla nueva `notificacion` | bandeja del adaptador de notificaciones simulado | Ver en la UI los SMS/correos que se "enviaron" |
| `registro_auditoria` | `id_afectado`, `detalle` (JSON) | Auditoría útil: qué registro y qué cambió |
| `evaluacion_riesgo` | `descripcion`, `referencia`, `estado_alerta` | Bandeja de alertas (UC-013) y enlace con la transacción o el crédito que la originó |
| `cdt` | `id_cuenta_fondeo` (FK opcional) | La Figura 2 no relaciona CDT con cuenta; hace falta saber dónde abonar al vencimiento |

## Decisiones

1. **Fuente de verdad.** Se siguen los PDFs de `docs/referencia/`. Diferencias encontradas y corregidas en `CLAUDE.md`:
   nombre del archivo del enunciado (con espacios), `Cliente.fecha_vinculacion` es obligatoria (Figura 2), y los
   adaptadores de entrada BFF GraphQL y API Open Banking de la Figura 3 quedan como diseñados (el prototipo expone REST).
2. **Módulos.** La Figura 1 agrupa los casos de uso en 6 módulos y la Figura 4 en 9. Se sigue la Figura 4 (paquete
   "3. Casos de uso"): una carpeta por módulo en `backend/app/casos_uso/`.
3. **Dinero.** `Decimal` en el dominio (value object `Dinero`, `ROUND_HALF_UP` a centavos). En SQLite se guarda en
   centavos como INTEGER con el `TypeDecorator` `DecimalExacto`; en PostgreSQL el mismo tipo es `NUMERIC(18,2)`.
   La API envía el dinero como texto decimal (`"1234.50"`) para no pasar por `float` en el navegador.
4. **Tasas.** `tasa_ea numeric(7,4)` se interpreta como porcentaje (12.5000 = 12,5 % EA).
5. **Concurrencia en SQLite.** Toda unidad de trabajo abre con `BEGIN IMMEDIATE` (adaptador de persistencia,
   `sqlite.py`). Así dos operaciones no leen el mismo saldo ni el mismo último hash de auditoría.
6. **Transferencia interna** = dos `Transaccion` (débito y crédito) con la misma `referencia`; la contrapartida
   contable es una cuenta puente (259595) que queda en cero.
7. **Rechazos de la pasarela (ACH/PSE).** Primero se valida y debita dentro de la UoW; si la pasarela rechaza, se hace
   rollback (no queda `Transaccion`, porque la Figura 2 exige 1..* asientos por transacción) y el intento se registra
   en la auditoría con la acción `RECHAZO_PASARELA`.
8. **Vinculación rechazada.** Si el documento está en lista restrictiva, el cliente queda registrado con
   `estado_kyc = RECHAZADO`, expediente `RECHAZADO` y una `EvaluacionRiesgo` AML con alerta (requiere `id_cliente`),
   y la API responde 422 `CLIENTE_EN_LISTA_RESTRICTIVA`. Las personas expuestas políticamente (PEP) se vinculan con
   riesgo SARLAFT ALTO.
9. **Canales.** Los clientes operan por WEB, MOVIL o CORPORATIVO (este último solo clientes corporativos); los
   funcionarios por OFICINA (y procesos por H2H o BATCH). Regla en `entidades/gobierno.py`.
10. **Eventos.** Se publican después del commit en un bus en memoria. Los consumidores (monitoreo AML/fraude,
    notificaciones, data lake) corren en el mismo proceso y un fallo en ellos no revierte la operación ya confirmada.
11. **Notificaciones.** La tabla `notificacion` es la bandeja del adaptador simulado, no un dato de negocio: no genera
    registro de auditoría.
12. **Batch como adaptador de entrada.** El proceso de cierre diario es un adaptador de entrada
    (`adaptadores/entrada/batch/`); el comando que lo arma con sus dependencias vive en `infraestructura/` para respetar
    la regla de dependencia (los adaptadores no importan la infraestructura).
13. **Seed.** Los ~3 meses de movimientos se generan llamando a los casos de uso reales con un reloj simulado, así todo
    queda contabilizado y auditado igual que en operación.
14. **Fecha-hora.** Se guarda en hora local de Bogotá sin zona (SQLite no guarda zonas) y el adaptador la devuelve con
    zona `America/Bogota`.
15. **Pago de cuota.** Se paga siempre la cuota pendiente más antigua y completa (la Figura 2 no tiene columna para
    abonos parciales). El asiento separa interés (410205) y capital (140505): "primero interés, luego capital".
    No se cobran intereses de mora (fuera del alcance del prototipo).
16. **Renovación de CDT.** Los intereses se capitalizan y se registra una `Transaccion` `CAPITALIZACION_CDT` sobre la
    cuenta que fondeó el CDT, de sentido neutro (no mueve el saldo de la cuenta), para que el asiento
    gasto de intereses / CDT cuelgue de una transacción como exige la Figura 2.
17. **Intentos bloqueados.** Aprobar por encima de la atribución lanza `ExcedeAtribucion` (HTTP 422); el intento queda
    en la auditoría con la acción `INTENTO_BLOQUEADO`.
18. **Cierre diario idempotente.** La causación de intereses usa la referencia `INT-AAAAMMDD`; si la cuenta ya tiene
    esa referencia, no se vuelve a causar.
19. **Quién desembolsa.** El enunciado asigna UC-008/UC-009 a "Operaciones"; en el prototipo lo hacen el analista y el
    gerente (permiso `DESEMBOLSAR_CREDITO`), y el pago de cuotas lo hace el cliente por canal digital o el cajero.
20. **Comité de crédito.** Se representa con el rol DIRECTOR_FINANCIERO (atribución sin tope).
21. **Restauración de respaldos.** Restaurar reemplaza la base (incluida la cadena de auditoría) por la del respaldo.
    Para no perder evidencia, el adaptador exporta antes la cadena vigente completa a `salidas/auditoria/` y la
    restauración se registra como un nuevo eslabón. En el caso real la auditoría se replicaría además a un almacén
    inmutable (CloudWatch Logs / SIEM, S3 con Object Lock).
22. **Reportes regulatorios.** Formatos CSV simplificados e ilustrativos (`;` como separador); no son los formatos
    oficiales de la Superfinanciera ni de la DIAN.
23. **Docker.** `docker-compose.yml` levanta el backend (migraciones + seed + uvicorn) y el frontend servido por nginx,
    que hace de proxy hacia la API. No se probó en la máquina de desarrollo (sin Docker instalado); la CI de GitHub
    Actions corre lint, import-linter, tests, migraciones + seed y el build del frontend.
24. **El gerente supervisa su ciudad.** Un `GERENTE_OFICINA` solo ve en la bandeja y en la cartera los créditos de
    clientes de su ciudad, y solo los puede evaluar, aprobar o rechazar si son de su ciudad (`Actor.exigir_ciudad`,
    en `entidades/gobierno.py`). Analistas y comité (director financiero) no tienen esa restricción. Hay un gerente
    demo por ciudad.
25. **Apertura de cuenta por canal digital.** El cliente abre su propia cuenta de ahorros o corriente desde el portal
    (canal WEB, MOVIL o CORPORATIVO). El cupo de sobregiro solo se otorga en oficina, con un asesor.

## Del prototipo al caso real

La columna "caso real" sale de la Figura 5 – Infraestructura Frameworks, Drivers, Cloud (`Parcial3_Grupo5.pdf` p. 7) y
de la tabla de componentes de la p. 8. Lo marcado como *(complemento)* no aparece en la Figura 5: es una propuesta
para cubrir lo que pide el enunciado (p. 3, "Los componentes esperados").

| Capa del enunciado | Prototipo | Caso real (AWS, diagrama del Grupo 5) | Qué cambia en el código |
|---|---|---|---|
| Bases de datos | SQLite en un archivo, `BEGIN IMMEDIATE`, dinero en centavos | **Aurora PostgreSQL** Multi-AZ: escritor en la zona A, réplica en la zona B; cifrado con KMS *(complemento)*; BD separadas para Core Banking y ERP (Figura 3) | `DATABASE_URL` con driver psycopg; las mismas migraciones Alembic; `DecimalExacto` pasa solo a `NUMERIC(18,2)`; `SELECT … FOR UPDATE` en el adaptador de persistencia; lecturas de BI contra la réplica. Casos de uso y entidades no cambian |
| Bases de datos (NoSQL, caché) | — | ElastiCache (Redis) para sesiones y saldos consultados; DynamoDB para expedientes digitales *(complemento)* | Nuevos adaptadores detrás de los mismos puertos (p. ej. un `RepositorioExpedientes` en DynamoDB) |
| Integración: event streaming | `BusEnMemoria` en el mismo proceso | **Amazon MSK (Kafka)**, un topic por dominio, con patrón *outbox* | Otra implementación de `PublicadorEventos` (productor Kafka + tabla outbox escrita en la misma UoW); los consumidores de `adaptadores/entrada/eventos/` pasan a ser consumidores Kafka |
| Aplicaciones | Un proceso uvicorn | Microservicios en contenedores en **Amazon EKS**, nodos EC2 en subredes privadas de dos zonas, detrás de un **Application Load Balancer** | `backend/Dockerfile` listo; cada módulo de `casos_uso/` es la frontera natural de un microservicio (comparten solo `entidades/`) |
| Balanceo y API management | Proxy de Vite / nginx | **Amazon API Gateway** + ALB | Rate limiting, cuotas y validación de tokens en el gateway |
| Seguridad perimetral | Middleware CORS | **AWS WAF + Shield** (DDoS) | Configuración de infraestructura, sin cambios en el código |
| Identidades y accesos | JWT con secreto local, usuarios en SQLite, argon2 | IdP corporativo (Cognito / IAM Identity Center) con MFA; OAuth 2.0 / OIDC para la API Open Banking (Figura 3); secretos en Secrets Manager *(complemento)* | Un `ServicioTokens` que valide los JWT del IdP; el RBAC de `entidades/gobierno.py` se mantiene |
| Integraciones externas | Mocks deterministas: centrales (hash del documento), UIAF (JSON), ACH/PSE (aprueba salvo `RECHAZO`) | Datacrédito / TransUnion, UIAF, ACH, CENIT, PSE, Superfinanciera y DIAN por VPN o conectividad privada *(complemento)* y H2H | Nuevas implementaciones de `CentralRiesgo`, `ListasRestrictivas`, `PasarelaPagos`, `GeneradorReportes` |
| Data lake y BI | JSONL particionado por fecha en `salidas/data_lake/` | **S3 Data Lake** + **Amazon Redshift** | `AlmacenDataLake` con boto3; el tablero lee de Redshift |
| Observabilidad | Logs a consola | **CloudWatch** (logs, métricas, trazas) + **SIEM** | Logs JSON con correlation-id; la auditoría se replica a un almacén inmutable |
| Respaldo | Copias del `.db` con la API de backup de SQLite | **AWS Backup**, snapshots y réplica de Aurora, región de recuperación (DR) | `GestorRespaldos` se reemplaza por la política de AWS Backup |
| Procesos batch | `python -m app.infraestructura.cierre_diario` o `POST /api/v1/batch/cierre-diario` | Kubernetes CronJob o EventBridge Scheduler *(complemento)* | El mismo caso de uso `EjecutarCierreDiario` |
| Canales | SPA React según el rol | Portal web, app móvil (BFF GraphQL, Figura 3), portal empresarial, oficinas de las cinco ciudades | Nuevos adaptadores de entrada (BFF GraphQL, API Open Banking) que llaman a los mismos casos de uso |

**Por qué SQLite en el prototipo.** Es un prototipo de un usuario a la vez que debe arrancar con un comando. El caso
real (260.000 clientes, 500 colaboradores, cinco ciudades, canales 24/7) necesita escrituras concurrentes, replicación
y alta disponibilidad que SQLite no ofrece; por eso el diagrama del grupo usa Aurora PostgreSQL Multi-AZ. El punto que
demuestra el prototipo es que ese cambio queda confinado al adaptador de persistencia y a `DATABASE_URL`.

# Arquitectura de Manglar

> Documento en construcción por fases; se completa en la fase 5 (diagrama de capas, regla de dependencia,
> "Del prototipo al caso real"). Las decisiones se registran a medida que se toman.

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

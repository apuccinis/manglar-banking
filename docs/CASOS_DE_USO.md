# Casos de uso: trazabilidad

Catálogo UC-001…UC-020 del enunciado (`docs/referencia/Especificaciones del Parcial 2026-30.pdf` p. 2-3) y su ubicación
por módulo según la Figura 4 – Casos de uso (`docs/referencia/Parcial3_Grupo5.pdf` p. 5-6).

Estados: `HECHO` (funciona de punta a punta, con test), `PARCIAL` (funciona una parte), `DISEÑADO` (no implementado; se indica cómo se haría).

Las clases están en `backend/app/casos_uso/`; los tests en `backend/tests/unitarios/` (casos de uso con repositorios falsos
en memoria) y `backend/tests/api/` (API contra SQLite en memoria). Resumen: 19 `HECHO`, 1 `PARCIAL` (UC-016), 0 `DISEÑADO`;
las partes no implementadas de algunos casos se anotan en su fila.

| UC | Caso de uso | Módulo | Clase del caso de uso | Endpoint | Pantalla | Test | Estado |
|---|---|---|---|---|---|---|---|
| UC-001 | Registrar y administrar clientes | Gestión de clientes | `clientes.vincular.VincularCliente`, `clientes.administrar.{BuscarClientes, ConsultarCliente, ActualizarCliente}` | `POST/GET /api/v1/clientes`, `GET/PATCH /api/v1/clientes/{id}` | Oficina › Clientes, Vincular cliente, Ficha | `test_casos_uso_nucleo.py` (vincular, duplicado, lista restrictiva, permisos), `test_api_nucleo.py` | HECHO |
| UC-002 | Abrir cuenta de ahorro | Captación | `captacion.cuentas.AbrirCuenta` | `POST /api/v1/cuentas` (tipo `AHORRO`) | Ficha del cliente › Abrir cuenta (asesor); Portal › Abrir cuenta (cliente, canal digital) | `test_reglas_dominio.py`, `test_casos_uso_nucleo.py`, `test_api_gobierno.py` | HECHO |
| UC-003 | Abrir cuenta corriente | Captación | `captacion.cuentas.AbrirCuenta` | `POST /api/v1/cuentas` (tipo `CORRIENTE`, `cupo_sobregiro`) | Ficha del cliente › Abrir cuenta (asesor, con sobregiro); Portal › Abrir cuenta (cliente, sin sobregiro) | `test_reglas_dominio.py` (sobregiro), `test_casos_uso_nucleo.py` | HECHO |
| UC-004 | Constituir y administrar CDT | Captación | `captacion.cdt.{ConstituirCDT, VencerCDTs}` | `GET /api/v1/cdts/tasas`, `POST /api/v1/cdts`; vencimiento en el batch | Portal › Constituir CDT; Ficha › Constituir CDT | `test_colocacion_y_cdt.py` (tasa, interés, renovación), `test_casos_uso_colocacion.py`, `test_api_colocacion.py` | HECHO |
| UC-005 | Consultar saldos y movimientos | Captación | `captacion.cuentas.{ConsultarProductos, ConsultarMovimientos}` | `GET /api/v1/clientes/{id}/productos`, `GET /api/v1/cuentas/{numero}/movimientos` | Portal › Mis productos, detalle de cuenta | `test_casos_uso_nucleo.py`, `test_api_nucleo.py` | HECHO |
| UC-006 | Solicitar crédito | Colocación | `colocacion.creditos.{SimularCredito, SolicitarCredito}` | `GET /api/v1/creditos/simulacion`, `POST /api/v1/creditos` | Simulador y solicitud | `test_colocacion_y_cdt.py`, `test_api_colocacion.py` | HECHO |
| UC-007 | Evaluar y aprobar crédito | Colocación | `colocacion.creditos.{EvaluarCredito, DecidirCredito}` | `POST /api/v1/creditos/{id}/evaluacion`, `POST /api/v1/creditos/{id}/decision` | Bandeja de créditos › Detalle | `test_colocacion_y_cdt.py` (recomendación, atribuciones), `test_casos_uso_colocacion.py` (intento bloqueado auditado; el gerente solo decide créditos de su ciudad) | HECHO |
| UC-008 | Desembolsar crédito | Colocación | `colocacion.creditos.DesembolsarCredito` | `POST /api/v1/creditos/{id}/desembolso` | Detalle del crédito | `test_colocacion_y_cdt.py` (amortización francesa), `test_casos_uso_colocacion.py` | HECHO |
| UC-009 | Administrar cuotas y amortizaciones | Colocación | `colocacion.creditos.{PagarCuota, ConsultarCredito}`, `operaciones.cierre_diario.ActualizarMora` | `POST /api/v1/creditos/{id}/pagos`, `GET /api/v1/creditos/{id}` | Detalle del crédito (tabla de amortización, pago) | `test_colocacion_y_cdt.py` (mora, pago hasta PAGADO), `test_casos_uso_colocacion.py` | HECHO |
| UC-010 | Gestionar pagos y recaudos | Operaciones y pagos | `operaciones.pagos.{Consignar, Retirar, TransferirEntreCuentas, TransferirACH, PagarPSE}` | `POST /api/v1/operaciones/{consignaciones, retiros, transferencias, ach, pse}` | Oficina › Caja; Portal › Transferencias, Pagos PSE | `test_casos_uso_nucleo.py` (saldo, rollback, canal, pasarela), `test_api_nucleo.py` (partida doble en BD) | HECHO (incluye pago de cuota y batch de cierre diario: `POST /api/v1/batch/cierre-diario`, `python -m app.infraestructura.cierre_diario`) |
| UC-011 | Gestionar cartera y cobranza | Colocación | `colocacion.cartera.{ConsultarCartera, GestionarCobranza}` (+ `entidades.colocacion.cartera_por_rangos`) | `GET /api/v1/cartera`, `POST /api/v1/cartera/{id}/cobranza` | Colocación › Cartera y cobranza; Tablero BI | `test_colocacion_y_cdt.py` (rangos), `test_casos_uso_control_gobierno.py`, `test_api_gobierno.py` | HECHO |
| UC-012 | Gestionar contabilidad bancaria | Gestión financiera | `finanzas.contabilidad.{ConsultarLibroDiario, ConsultarBalancePrueba}` (+ `entidades.operaciones.contabilizar`) | `GET /api/v1/contabilidad/{libro-diario, balance-prueba, plan-cuentas}` | Control › Contabilidad | `test_reglas_dominio.py` (partida doble por tipo), `test_api_nucleo.py` (partida doble en BD), `test_api_control.py` (balance cuadra) | HECHO (tesorería y presupuesto: DISEÑADO, serían nuevos módulos de `finanzas/` sobre los mismos asientos) |
| UC-013 | Administrar riesgos financieros | Riesgos | `riesgos.monitoreo.MonitorearTransaccion` (consumidor de eventos), `riesgos.alertas.{ListarAlertas, AtenderAlerta}` | `GET /api/v1/riesgos/alertas`, `POST /api/v1/riesgos/alertas/{id}/atender` | Control › Alertas de riesgo | `test_casos_uso_nucleo.py` (AML, fraude), `test_api_control.py` | HECHO (riesgo operacional: DISEÑADO, nueva regla sobre los eventos) |
| UC-014 | Generar informes regulatorios | Gobierno y seguridad | `gobierno.administracion.{GenerarReporteRegulatorio, ListarReportes}` | `POST /api/v1/reportes/{SFC_CAPTACIONES, SFC_CARTERA, DIAN_EXOGENA}`, `GET /api/v1/reportes` | Gobierno › Informes regulatorios | `test_api_gobierno.py` | HECHO (formatos simplificados, ilustrativos) |
| UC-015 | Gestionar identidades y accesos | Gobierno y seguridad | `gobierno.autenticacion.IniciarSesion`, `gobierno.administracion.AdministrarUsuarios` | `POST /api/v1/auth/login`, `GET /api/v1/auth/yo`, `GET/POST /api/v1/usuarios`, `PATCH /api/v1/usuarios/{id}`, `GET /api/v1/usuarios/roles` | Login, menú por rol, Gobierno › Usuarios y roles | `test_sistema_y_auth.py`, `test_casos_uso_control_gobierno.py`, `test_api_gobierno.py` | HECHO (MFA e IdP corporativo: DISEÑADO, adaptador de autenticación que valida tokens de Cognito) |
| UC-016 | Administrar infraestructura Cloud | Gobierno y seguridad | `gobierno.administracion.ConsultarEstadoPlataforma` | `GET /health`, `GET /api/v1/plataforma/estado` | Gobierno › Infraestructura y canales | `test_sistema_y_auth.py`, `test_api_gobierno.py` | PARCIAL (estado y equivalencias cloud; el aprovisionamiento real se haría con IaC: Terraform/CDK sobre la Figura 5) |
| UC-017 | Gestionar respaldo y recuperación | Gobierno y seguridad | `gobierno.administracion.GestionarRespaldos` | `GET/POST /api/v1/plataforma/respaldos`, `POST /api/v1/plataforma/respaldos/{nombre}/restauracion` | Gobierno › Infraestructura y canales | `test_respaldos.py` | HECHO (SQLite; en Aurora: AWS Backup y región DR) |
| UC-018 | Gestionar Data Lake y BI | BI y analítica | `bi.tablero.{ConsultarTablero, ExportarDataLake, ListarDataLake}`, `bi.data_lake.RegistrarEventoEnDataLake` (consumidor) | `GET /api/v1/bi/tablero`, `POST /api/v1/bi/exportaciones`, `GET /api/v1/bi/data-lake` | Control › Tablero BI | `test_api_control.py` | HECHO (modelos predictivos: DISEÑADO, se entrenarían sobre `salidas/data_lake/curado`) |
| UC-019 | Gestionar auditoría y trazabilidad | Gobierno y seguridad | `gobierno.auditoria.{ConsultarAuditoria, VerificarCadenaAuditoria}` (+ `casos_uso.comun.Auditor` en cada escritura) | `GET /api/v1/auditoria`, `GET /api/v1/auditoria/verificacion` | Control › Auditoría | `test_reglas_dominio.py` (cadena, alteración, borrado), `test_api_control.py` (alteración en BD) | HECHO |
| UC-020 | Administrar canales digitales | Canales digitales | `canales.administrar.AdministrarCanales`, `canales.notificaciones.{NotificarCliente, ConsultarNotificaciones}` | `GET /api/v1/canales`, `PATCH /api/v1/canales/{codigo}`, `GET /api/v1/notificaciones` | Gobierno › Infraestructura y canales; Portal › notificaciones | `test_casos_uso_nucleo.py` (canal deshabilitado), `test_api_gobierno.py` | HECHO |

## Caso de uso principal

"Gestionar integralmente las operaciones bancarias" → resultado: *operación financiera registrada, validada,
contabilizada y auditada*. Se cumple en `casos_uso/comun.py::registrar_movimiento`, que usan todas las operaciones
(UC-004, UC-008, UC-009, UC-010 y el batch): dentro de una sola unidad de trabajo valida canal y cuenta, mueve el
saldo, registra la `Transaccion`, genera los `AsientoContable` por partida doble y agrega el `RegistroAuditoria`
encadenado. Lo prueban `test_api_nucleo.py::test_partida_doble_se_cumple_en_toda_la_base` y
`test_casos_uso_nucleo.py::test_retiro_sin_saldo_falla_y_no_deja_rastro`.

## Adaptadores de entrada de la Figura 3 no implementados

| Adaptador | Estado | Cómo se haría |
|---|---|---|
| BFF GraphQL (app móvil) | DISEÑADO | Un adaptador de entrada con Strawberry que expone queries/mutations y llama a los mismos casos de uso |
| API Open Banking (OAuth 2.0) | DISEÑADO | Routers `/open-banking/v1` con scopes OAuth validados por un `ServicioTokens` del IdP; solo lectura de saldos y movimientos con consentimiento |

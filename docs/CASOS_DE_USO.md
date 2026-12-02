# Casos de uso: trazabilidad

Catálogo UC-001…UC-020 del enunciado (`docs/referencia/Especificaciones del Parcial 2026-30.pdf` p. 2-3) y su ubicación
por módulo según la Figura 4 – Casos de uso (`docs/referencia/Parcial3_Grupo5.pdf` p. 5-6).

Estados: `HECHO` (funciona de punta a punta, con test), `PARCIAL` (funciona una parte), `DISEÑADO` (no implementado; se indica cómo se haría).

| UC | Caso de uso | Módulo | Clase del caso de uso | Endpoint | Pantalla | Test | Estado |
|---|---|---|---|---|---|---|---|
| UC-001 | Registrar y administrar clientes | Gestión de clientes | `clientes.vincular.VincularCliente`, `clientes.administrar.{BuscarClientes, ConsultarCliente, ActualizarCliente}` | `POST/GET /api/v1/clientes`, `GET/PATCH /api/v1/clientes/{id}` | Oficina › Clientes, Vincular cliente, Ficha | `test_casos_uso_nucleo.py` (vincular, duplicado, lista restrictiva, permisos), `test_api_nucleo.py` | HECHO |
| UC-002 | Abrir cuenta de ahorro | Captación | `captacion.cuentas.AbrirCuenta` | `POST /api/v1/cuentas` (tipo `AHORRO`) | Ficha del cliente › Abrir cuenta | `test_reglas_dominio.py`, `test_casos_uso_nucleo.py` | HECHO |
| UC-003 | Abrir cuenta corriente | Captación | `captacion.cuentas.AbrirCuenta` | `POST /api/v1/cuentas` (tipo `CORRIENTE`, `cupo_sobregiro`) | Ficha del cliente › Abrir cuenta | `test_reglas_dominio.py` (sobregiro), `test_casos_uso_nucleo.py` | HECHO |
| UC-004 | Constituir y administrar CDT | Captación | — | — | — | — | DISEÑADO (fase 2) |
| UC-005 | Consultar saldos y movimientos | Captación | `captacion.cuentas.{ConsultarProductos, ConsultarMovimientos}` | `GET /api/v1/clientes/{id}/productos`, `GET /api/v1/cuentas/{numero}/movimientos` | Portal › Mis productos, detalle de cuenta | `test_casos_uso_nucleo.py`, `test_api_nucleo.py` | HECHO |
| UC-006 | Solicitar crédito | Colocación | — | — | — | — | DISEÑADO (fase 2) |
| UC-007 | Evaluar y aprobar crédito | Colocación | — | — | — | — | DISEÑADO (fase 2) |
| UC-008 | Desembolsar crédito | Colocación | — | — | — | — | DISEÑADO (fase 2) |
| UC-009 | Administrar cuotas y amortizaciones | Colocación | — | — | — | — | DISEÑADO (fase 2) |
| UC-010 | Gestionar pagos y recaudos | Operaciones y pagos | `operaciones.pagos.{Consignar, Retirar, TransferirEntreCuentas, TransferirACH, PagarPSE}` | `POST /api/v1/operaciones/{consignaciones, retiros, transferencias, ach, pse}` | Oficina › Caja; Portal › Transferencias, Pagos PSE | `test_casos_uso_nucleo.py` (saldo, rollback, canal, pasarela), `test_api_nucleo.py` (partida doble en BD) | HECHO (pago de cuota: fase 2) |
| UC-011 | Gestionar cartera y cobranza | Colocación | — | — | — | — | DISEÑADO (fase 4) |
| UC-012 | Gestionar contabilidad bancaria | Gestión financiera | — | — | — | — | DISEÑADO (fase 3) |
| UC-013 | Administrar riesgos financieros | Riesgos | `riesgos.monitoreo.MonitorearTransaccion` (consumidor de eventos) | — | — | `test_casos_uso_nucleo.py` (AML, fraude) | PARCIAL (reglas AML y fraude; bandeja en fase 3) |
| UC-014 | Generar informes regulatorios | Gobierno y seguridad | — | — | — | — | DISEÑADO (fase 4) |
| UC-015 | Gestionar identidades y accesos | Gobierno y seguridad | `gobierno.autenticacion.IniciarSesion` | `POST /api/v1/auth/login`, `GET /api/v1/auth/yo` | Login, menú por rol | `tests/api/test_sistema_y_auth.py` | PARCIAL (login y roles; falta administrar usuarios) |
| UC-016 | Administrar infraestructura Cloud | Gobierno y seguridad | — | `GET /health` | — | `tests/api/test_sistema_y_auth.py` | PARCIAL (solo health) |
| UC-017 | Gestionar respaldo y recuperación | Gobierno y seguridad | — | — | — | — | DISEÑADO (fase 4) |
| UC-018 | Gestionar Data Lake y BI | BI y analítica | — | — | — | — | DISEÑADO (fase 3) |
| UC-019 | Gestionar auditoría y trazabilidad | Gobierno y seguridad | — | — | — | — | DISEÑADO (fase 3) |
| UC-020 | Administrar canales digitales | Canales digitales | — | — | — | — | DISEÑADO (fase 4) |

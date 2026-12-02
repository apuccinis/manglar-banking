# Guion de demo (5–7 minutos)

Recorrido de punta a punta del caso de uso principal: *"operación financiera registrada, validada, contabilizada y
auditada"*. Contraseña de todos los usuarios: `Demo2026!` (en el login hay botones para elegir el usuario).

**Antes de empezar:** base recién sembrada (`make reiniciar`, o borrar `backend/manglar.db` y correr `.\dev.ps1`).
Interfaz en http://localhost:5173 y Swagger en http://localhost:8000/docs. Este guion se ensayó completo contra una
base nueva: todos los pasos responden como se describe.

| # | Usuario | Qué hacer | Qué se ve / qué decir |
|---|---|---|---|
| 0 | — | Mostrar el login y el menú lateral | El menú cambia según el rol: portal del cliente, oficina, colocación, control, gobierno (canales de entrada de la Figura 1). |
| 1 | `asesor.bogota` | **Oficina › Vincular cliente**: persona natural, CC `1012345679`, "Carolina Méndez Ruiz", Bogotá | Se consulta la UIAF simulada, se crea el expediente KYC con riesgo SARLAFT **BAJO** y se abre la ficha. *(Opcional: con el documento `79999001` la vinculación se rechaza por lista restrictiva y nace una alerta AML.)* |
| 2 | `asesor.bogota` | En la ficha, **Abrir cuenta** de ahorros | Número con prefijo `40…`. UC-002. |
| 3 | `cajero.bogota` | **Oficina › Caja**: buscar la cuenta nueva y **consignar** $ 3.000.000 | La operación se valida (canal y cuenta), se registra, se contabiliza y se audita en una sola transacción de BD. |
| 4 | `asesor.bogota` | En la ficha, **Radicar crédito**: libre inversión, $ 80.000.000, 36 meses | El simulador muestra la cuota fija y la tabla de amortización (sistema francés). |
| 5 | `analista.bogota` | **Colocación › Bandeja de créditos › Por evaluar**, abrir el crédito y **Evaluar** | Puntaje de la central simulada (947), SARLAFT y alertas → recomendación **APROBAR**. |
| 6 | `analista.bogota` | Pulsar **Aprobar** | Se bloquea: `EXCEDE_ATRIBUCION` — el analista aprueba hasta $ 50.000.000. El intento queda auditado. |
| 7 | `gerente.bogota` | Abrir el mismo crédito y **Aprobar** | El gerente tiene atribución hasta $ 200.000.000: pasa a **APROBADO**. |
| 8 | `analista.bogota` | **Desembolsar** a la cuenta de ahorros | Se genera la transacción de desembolso, sus asientos y la tabla de 36 cuotas (cuota ≈ $ 3.005.725). |
| 9 | `cajero.bogota` | Desde el detalle del crédito (Clientes › ficha › crédito), **Pagar cuota 1** | Primero interés, luego capital: baja el saldo de capital y el crédito queda **AL DÍA**. |
| 10 | `auditor` | **Control › Auditoría › Verificar integridad** | "Cadena íntegra". Filtrar por entidad `Credito` para ver `INTENTO_BLOQUEADO`, `APROBAR`, `DESEMBOLSAR`. *(Opcional: alterar un registro en la BD y volver a verificar: señala el primer eslabón alterado.)* |
| 11 | `director.financiero` | **Control › Contabilidad** (balance de prueba) y **Tablero BI** | El balance cuadra (débitos = créditos). El tablero muestra captación, cartera, mora y movimientos; **Exportar al data lake** escribe JSONL en `salidas/data_lake/` (simula S3). |

## Extras si sobra tiempo

- `gerente.medellin` → **Bandeja de créditos**: solo ve clientes de Medellín; el crédito de Carolina (Bogotá) no aparece.
- `cliente.personal` → **Abrir cuenta** desde el portal, **Mis productos**, **Transferencias** (con referencia `RECHAZO` la pasarela ACH rechaza) y
  notificaciones simuladas.
- `admin.ti` → **Infraestructura y canales**: deshabilitar el canal `WEB` y mostrar que una transferencia del cliente
  se rechaza con `CANAL_DESHABILITADO`; ejecutar el cierre diario; crear un respaldo.
- `oficial.riesgos` → **Alertas de riesgo** (AML por efectivo ≥ $ 10.000.000 y fraude por ráfaga de débitos) e
  **Informes regulatorios** (CSV para SFC y DIAN).
- Terminal: `cd backend && uv run lint-imports` para mostrar que la regla de dependencia se cumple.

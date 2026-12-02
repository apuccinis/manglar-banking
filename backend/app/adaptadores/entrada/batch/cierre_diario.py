"""Adaptador de entrada batch: cierre diario por línea de comandos.

Uso: `uv run python -m app.infraestructura.cierre_diario [--fecha AAAA-MM-DD]`
(el módulo de infraestructura arma las dependencias y llama a `ejecutar_desde_consola`).
En el caso real lo dispararía un Kubernetes CronJob o EventBridge Scheduler.
"""

import argparse
from collections.abc import Sequence
from datetime import date

from app.casos_uso.operaciones.cierre_diario import EjecutarCierreDiario, ResumenCierre
from app.entidades.valores import cop


def presentar(r: ResumenCierre) -> str:
    return "\n".join(
        [
            f"Cierre diario {r.fecha:%d/%m/%Y}",
            f"  Intereses de ahorro causados: {r.intereses.cuentas} cuentas, {cop(r.intereses.total)}",
            f"  CDT vencidos: {r.cdts.procesados} (renovados {r.cdts.renovados}, pagados {r.cdts.pagados}), "
            f"intereses {cop(r.cdts.intereses)}",
            f"  Cartera: {r.mora.revisados} créditos revisados, {r.mora.en_mora} en mora, "
            f"{r.mora.cambios_de_estado} cambios de estado",
        ]
    )


def ejecutar_desde_consola(caso_uso: EjecutarCierreDiario, hoy: date, argv: Sequence[str] | None = None) -> str:
    parser = argparse.ArgumentParser(description="Cierre diario de Manglar")
    parser.add_argument("--fecha", type=date.fromisoformat, default=hoy, help="Fecha a cerrar (AAAA-MM-DD)")
    args = parser.parse_args(argv)
    salida = presentar(caso_uso.ejecutar(args.fecha))
    print(salida)
    return salida

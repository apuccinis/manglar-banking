"""Colocación: UC-006 Solicitar, UC-007 Evaluar y aprobar, UC-008 Desembolsar y UC-009 Administrar cuotas."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.casos_uso.clientes.administrar import obtener_cliente
from app.casos_uso.comun import Auditor, cuenta_por_numero, exigir_canal, registrar_movimiento
from app.casos_uso.puertos.salida import CentralRiesgo, PublicadorEventos, Reloj, UnidadDeTrabajo
from app.entidades.clientes import Cliente, EstadoAlerta, EvaluacionRiesgo, NivelSarlaft, TipoRiesgo
from app.entidades.colocacion import (
    Credito,
    CuotaAmortizacion,
    EstadoCredito,
    LineaCredito,
    Recomendacion,
    condiciones,
    cuota_fija,
    proxima_cuota,
    recomendar,
    tabla_francesa,
)
from app.entidades.errores import DatoInvalido, ErrorDominio, NoEncontrado
from app.entidades.eventos import (
    CreditoDecidido,
    CreditoDesembolsado,
    CreditoEvaluado,
    CreditoSolicitado,
    CuotaPagada,
)
from app.entidades.gobierno import Actor, CodigoCanal, Permiso
from app.entidades.operaciones import Desglose, TipoTransaccion
from app.entidades.valores import Dinero, TasaEA


def referencia_credito(id_credito: int | None) -> str:
    """Transaccion no tiene FK a Credito: desembolsos y pagos se ligan por referencia."""
    return f"CRE-{id_credito}"


def obtener_credito(uow: UnidadDeTrabajo, id_credito: int) -> Credito:
    credito = uow.creditos.obtener(id_credito)
    if credito is None:
        raise NoEncontrado(f"No existe el crédito {id_credito}.")
    return credito


@dataclass(frozen=True)
class Simulacion:
    linea: LineaCredito
    monto: Dinero
    tasa_ea: TasaEA
    plazo_meses: int
    cuota: Dinero
    total_intereses: Dinero
    tabla: list[CuotaAmortizacion]


class SimularCredito:
    def __init__(self, reloj: Reloj):
        self._reloj = reloj

    def ejecutar(self, linea: LineaCredito, monto: Dinero, plazo_meses: int) -> Simulacion:
        c = condiciones(linea)
        if not c.plazo_min <= plazo_meses <= c.plazo_max:
            raise DatoInvalido(f"Para {linea} el plazo debe estar entre {c.plazo_min} y {c.plazo_max} meses.")
        tabla = tabla_francesa(0, monto, c.tasa, plazo_meses, self._reloj.hoy())
        intereses = sum((q.interes for q in tabla), Dinero.cero())
        return Simulacion(linea, monto, c.tasa, plazo_meses, cuota_fija(monto, c.tasa, plazo_meses), intereses, tabla)


@dataclass(frozen=True)
class ComandoSolicitarCredito:
    actor: Actor
    id_cliente: int
    linea: LineaCredito
    monto: Dinero
    plazo_meses: int


class SolicitarCredito:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoSolicitarCredito) -> Credito:
        c.actor.exigir(Permiso.SOLICITAR_CREDITO)
        c.actor.exigir_dueno(c.id_cliente)
        with self._uow as uow:
            cliente = obtener_cliente(uow, c.id_cliente)
            credito = uow.creditos.agregar(Credito.solicitar(cliente, c.linea, c.monto, c.plazo_meses))
            self._auditor.registrar(
                uow,
                c.actor,
                "Credito",
                "SOLICITAR",
                credito.id_credito,
                {"linea": c.linea.value, "monto": str(c.monto), "plazo_meses": c.plazo_meses},
            )
            uow.commit()
        self._publicador.publicar(
            [CreditoSolicitado(self._reloj.ahora(), c.id_cliente, credito.id_credito or 0, c.linea.value, str(c.monto))]
        )
        return credito


@dataclass(frozen=True)
class ResultadoEvaluacion:
    credito: Credito
    evaluacion: EvaluacionRiesgo
    recomendacion: Recomendacion


class EvaluarCredito:
    """Puntaje de la central de riesgo + nivel SARLAFT + alertas abiertas → recomendación."""

    def __init__(self, uow: UnidadDeTrabajo, central: CentralRiesgo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._central = central
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, actor: Actor, id_credito: int) -> ResultadoEvaluacion:
        actor.exigir(Permiso.EVALUAR_CREDITO)
        with self._uow as uow:
            credito = obtener_credito(uow, id_credito)
            cliente = obtener_cliente(uow, credito.id_cliente)
            actor.exigir_ciudad(cliente.ciudad)
            credito.iniciar_evaluacion()
            puntaje = self._central.consultar_puntaje(cliente.tipo_documento, cliente.numero_documento)
            expedientes = uow.expedientes.por_cliente(cliente.id_cliente or 0)
            nivel = expedientes[-1].nivel_riesgo_sarlaft if expedientes else NivelSarlaft.MEDIO
            alertas = uow.evaluaciones.contar_alertas_abiertas(cliente.id_cliente or 0)
            rec = recomendar(puntaje, nivel, alertas)
            evaluacion = uow.evaluaciones.agregar(
                EvaluacionRiesgo(
                    id_evaluacion=None,
                    id_cliente=credito.id_cliente,
                    tipo_riesgo=TipoRiesgo.CREDITICIO,
                    fecha=self._reloj.ahora(),
                    puntaje=Decimal(puntaje),
                    alerta=rec == Recomendacion.RECHAZAR,
                    descripcion=f"Recomendación: {rec.value}. Puntaje central {puntaje}, SARLAFT {nivel.value}, "
                    f"{alertas} alertas AML/fraude abiertas.",
                    referencia=referencia_credito(id_credito),
                    estado_alerta=EstadoAlerta.ABIERTA if rec == Recomendacion.RECHAZAR else None,
                )
            )
            uow.creditos.actualizar(credito)
            self._auditor.registrar(
                uow,
                actor,
                "Credito",
                "EVALUAR",
                id_credito,
                {"puntaje": puntaje, "sarlaft": nivel.value, "alertas": alertas, "recomendacion": rec.value},
            )
            uow.commit()
        self._publicador.publicar(
            [CreditoEvaluado(self._reloj.ahora(), credito.id_cliente, id_credito, puntaje, rec.value)]
        )
        return ResultadoEvaluacion(credito, evaluacion, rec)


@dataclass(frozen=True)
class ComandoDecidirCredito:
    actor: Actor
    id_credito: int
    aprobar: bool
    motivo: str = ""


class DecidirCredito:
    """Aprobar exige atribución suficiente (analista ≤ 50 M, gerente ≤ 200 M, comité sin tope)."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoDecidirCredito) -> Credito:
        c.actor.exigir(Permiso.EVALUAR_CREDITO)
        try:
            with self._uow as uow:
                credito = obtener_credito(uow, c.id_credito)
                c.actor.exigir_ciudad(obtener_cliente(uow, credito.id_cliente).ciudad)
                if c.aprobar:
                    credito.aprobar(c.actor.rol)
                else:
                    credito.rechazar()
                uow.creditos.actualizar(credito)
                self._auditor.registrar(
                    uow,
                    c.actor,
                    "Credito",
                    "APROBAR" if c.aprobar else "RECHAZAR",
                    c.id_credito,
                    {"monto": str(credito.monto), "rol": c.actor.rol.value, "motivo": c.motivo},
                )
                uow.commit()
        except ErrorDominio as e:
            # El intento bloqueado (p. ej. ExcedeAtribucion) también queda en la auditoría.
            with self._uow as uow:
                self._auditor.registrar(
                    uow,
                    c.actor,
                    "Credito",
                    "INTENTO_BLOQUEADO",
                    c.id_credito,
                    {"accion": "APROBAR" if c.aprobar else "RECHAZAR", "codigo": e.codigo, "mensaje": e.mensaje},
                )
                uow.commit()
            raise
        self._publicador.publicar(
            [CreditoDecidido(self._reloj.ahora(), credito.id_cliente, c.id_credito, c.aprobar, c.actor.username)]
        )
        return credito


@dataclass(frozen=True)
class ComandoDesembolsar:
    actor: Actor
    id_credito: int
    numero_cuenta: str


class DesembolsarCredito:
    """A una cuenta ACTIVA del mismo cliente. Genera la transacción, los asientos y la tabla de amortización."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoDesembolsar) -> tuple[Credito, list[CuotaAmortizacion]]:
        c.actor.exigir(Permiso.DESEMBOLSAR_CREDITO)
        with self._uow as uow:
            exigir_canal(uow, c.actor, CodigoCanal.OFICINA)
            credito = obtener_credito(uow, c.id_credito)
            cuenta = cuenta_por_numero(uow, c.numero_cuenta)
            cuotas = credito.desembolsar(cuenta, self._reloj.hoy())
            uow.creditos.actualizar(credito)
            uow.creditos.agregar_cuotas(cuotas)
            _, ev = registrar_movimiento(
                uow,
                self._reloj,
                c.actor,
                cuenta,
                TipoTransaccion.DESEMBOLSO_CREDITO,
                CodigoCanal.OFICINA,
                credito.monto,
                referencia_credito(c.id_credito),
            )
            self._auditor.registrar(
                uow,
                c.actor,
                "Credito",
                "DESEMBOLSAR",
                c.id_credito,
                {"monto": str(credito.monto), "numero_cuenta": cuenta.numero_cuenta, "cuotas": len(cuotas)},
            )
            uow.commit()
        self._publicador.publicar(
            [
                ev,
                CreditoDesembolsado(
                    self._reloj.ahora(), credito.id_cliente, c.id_credito, str(credito.monto), cuenta.numero_cuenta
                ),
            ]
        )
        return credito, cuotas


@dataclass(frozen=True)
class ComandoPagarCuota:
    actor: Actor
    id_credito: int
    numero_cuenta: str
    canal: CodigoCanal


@dataclass(frozen=True)
class ResultadoPagoCuota:
    credito: Credito
    cuota: CuotaAmortizacion
    referencia: str


class PagarCuota:
    """Paga la cuota pendiente más antigua debitando una cuenta; primero interés, luego capital."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoPagarCuota) -> ResultadoPagoCuota:
        c.actor.exigir(Permiso.OPERAR_CANAL_DIGITAL if c.actor.es_cliente else Permiso.OPERAR_CAJA)
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            credito = obtener_credito(uow, c.id_credito)
            cuenta = cuenta_por_numero(uow, c.numero_cuenta)
            c.actor.exigir_dueno(cuenta.id_cliente)
            cuotas = uow.creditos.cuotas(c.id_credito)
            cuota = proxima_cuota(cuotas)
            if cuota is None:
                raise DatoInvalido("El crédito no tiene cuotas pendientes.")
            credito.registrar_pago(cuota, cuotas, self._reloj.hoy())
            referencia = referencia_credito(c.id_credito)
            _, ev = registrar_movimiento(
                uow,
                self._reloj,
                c.actor,
                cuenta,
                TipoTransaccion.PAGO_CUOTA,
                c.canal,
                cuota.valor,
                referencia,
                Desglose(cuota.capital, cuota.interes),
            )
            for q in cuotas:
                uow.creditos.actualizar_cuota(q)
            uow.creditos.actualizar(credito)
            self._auditor.registrar(
                uow,
                c.actor,
                "CuotaAmortizacion",
                "PAGAR",
                cuota.id_cuota,
                {
                    "credito": c.id_credito,
                    "numero": cuota.numero,
                    "capital": str(cuota.capital),
                    "interes": str(cuota.interes),
                    "saldo_capital": str(credito.saldo_capital),
                },
            )
            uow.commit()
        self._publicador.publicar(
            [
                ev,
                CuotaPagada(
                    self._reloj.ahora(),
                    credito.id_cliente,
                    c.id_credito,
                    cuota.numero,
                    str(cuota.valor),
                    str(credito.saldo_capital),
                ),
            ]
        )
        return ResultadoPagoCuota(credito, cuota, referencia)


@dataclass(frozen=True)
class DetalleCredito:
    credito: Credito
    cliente: Cliente
    cuotas: list[CuotaAmortizacion]
    evaluaciones: list[EvaluacionRiesgo]
    cuota_mensual: Dinero


class ConsultarCredito:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor, id_credito: int) -> DetalleCredito:
        with self._uow as uow:
            credito = obtener_credito(uow, id_credito)
            if not actor.es_cliente:
                actor.exigir(Permiso.VER_CREDITOS)
            actor.exigir_dueno(credito.id_cliente)
            cliente = obtener_cliente(uow, credito.id_cliente)
            actor.exigir_ciudad(cliente.ciudad)
            return DetalleCredito(
                credito,
                cliente,
                uow.creditos.cuotas(id_credito),
                uow.evaluaciones.por_referencia(referencia_credito(id_credito)),
                cuota_fija(credito.monto, credito.tasa_ea, credito.plazo_meses),
            )


@dataclass(frozen=True)
class ItemBandeja:
    credito: Credito
    cliente: Cliente


class ListarCreditos:
    """Bandeja de evaluación y consulta de créditos por estado."""

    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor, estados: Sequence[EstadoCredito] | None) -> list[ItemBandeja]:
        actor.exigir(Permiso.VER_CREDITOS)
        with self._uow as uow:
            creditos = uow.creditos.listar(estados)
            clientes = {i: uow.clientes.obtener(i) for i in {c.id_cliente for c in creditos}}
            ciudad = actor.ciudad_supervisada
            return [
                ItemBandeja(c, cl)
                for c in creditos
                if (cl := clientes[c.id_cliente]) is not None and (ciudad is None or cl.ciudad == ciudad)
            ]

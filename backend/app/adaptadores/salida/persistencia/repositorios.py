"""Repositorios SQLAlchemy: implementan los puertos `Repositorio*` de casos_uso/puertos/salida.py."""

from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import Date, case, cast, func, or_, select
from sqlalchemy.orm import Session

from app.adaptadores.salida.persistencia import mapeadores as mp
from app.adaptadores.salida.persistencia import modelos as m
from app.casos_uso.puertos.salida import FiltroTransacciones, Pagina
from app.entidades.auditoria import HASH_GENESIS, RegistroAuditoria
from app.entidades.captacion import CDT, CuentaDeposito, EstadoCDT, EstadoCuenta, TipoCuenta
from app.entidades.clientes import Cliente, EstadoAlerta, EvaluacionRiesgo, ExpedienteKYC, TipoRiesgo
from app.entidades.colocacion import Credito, CuotaAmortizacion, EstadoCredito
from app.entidades.gobierno import Canal, CodigoCanal, Usuario
from app.entidades.operaciones import SENTIDO, AsientoContable, Sentido, Transaccion
from app.entidades.valores import Dinero


class _Repo:
    def __init__(self, sesion: Session):
        self._s = sesion

    def _pagina(self, consulta: Any, mapear: Any, limite: int, desplazamiento: int) -> Pagina[Any]:
        total = self._s.scalar(select(func.count()).select_from(consulta.order_by(None).subquery())) or 0
        filas = self._s.scalars(consulta.limit(limite).offset(desplazamiento))
        return Pagina([mapear(f) for f in filas], total)


class RepositorioClientesSQL(_Repo):
    def agregar(self, cliente: Cliente) -> Cliente:
        o = mp.cliente_a_orm(cliente)
        self._s.add(o)
        self._s.flush()
        cliente.id_cliente = o.id_cliente
        return cliente

    def obtener(self, id_cliente: int) -> Cliente | None:
        o = self._s.get(m.ClienteORM, id_cliente)
        return mp.cliente_a_entidad(o) if o else None

    def por_documento(self, numero_documento: str) -> Cliente | None:
        o = self._s.scalar(select(m.ClienteORM).where(m.ClienteORM.numero_documento == numero_documento))
        return mp.cliente_a_entidad(o) if o else None

    def buscar(self, texto: str | None, ciudad: str | None, limite: int, desplazamiento: int) -> Pagina[Cliente]:
        q = select(m.ClienteORM)
        if texto:
            patron = f"%{texto.strip()}%"
            q = q.where(or_(m.ClienteORM.nombre_razon_social.ilike(patron), m.ClienteORM.numero_documento.like(patron)))
        if ciudad:
            q = q.where(m.ClienteORM.ciudad == ciudad)
        return self._pagina(q.order_by(m.ClienteORM.id_cliente.desc()), mp.cliente_a_entidad, limite, desplazamiento)

    def actualizar(self, cliente: Cliente) -> None:
        o = self._s.get(m.ClienteORM, cliente.id_cliente)
        assert o is not None
        mp.cliente_a_orm(cliente, o)

    def contar_por(self, campo: str) -> dict[str, int]:
        columna = getattr(m.ClienteORM, campo)
        return {k: v for k, v in self._s.execute(select(columna, func.count()).group_by(columna))}


class RepositorioExpedientesSQL(_Repo):
    def agregar(self, expediente: ExpedienteKYC) -> ExpedienteKYC:
        o = mp.expediente_a_orm(expediente)
        self._s.add(o)
        self._s.flush()
        expediente.id_expediente = o.id_expediente
        return expediente

    def por_cliente(self, id_cliente: int) -> list[ExpedienteKYC]:
        q = select(m.ExpedienteKYCORM).where(m.ExpedienteKYCORM.id_cliente == id_cliente)
        return [mp.expediente_a_entidad(o) for o in self._s.scalars(q.order_by(m.ExpedienteKYCORM.id_expediente))]


class RepositorioEvaluacionesSQL(_Repo):
    def agregar(self, evaluacion: EvaluacionRiesgo) -> EvaluacionRiesgo:
        o = mp.evaluacion_a_orm(evaluacion)
        self._s.add(o)
        self._s.flush()
        evaluacion.id_evaluacion = o.id_evaluacion
        return evaluacion

    def obtener(self, id_evaluacion: int) -> EvaluacionRiesgo | None:
        o = self._s.get(m.EvaluacionRiesgoORM, id_evaluacion)
        return mp.evaluacion_a_entidad(o) if o else None

    def actualizar(self, evaluacion: EvaluacionRiesgo) -> None:
        o = self._s.get(m.EvaluacionRiesgoORM, evaluacion.id_evaluacion)
        assert o is not None
        mp.evaluacion_a_orm(evaluacion, o)

    def por_cliente(self, id_cliente: int) -> list[EvaluacionRiesgo]:
        q = select(m.EvaluacionRiesgoORM).where(m.EvaluacionRiesgoORM.id_cliente == id_cliente)
        return [mp.evaluacion_a_entidad(o) for o in self._s.scalars(q.order_by(m.EvaluacionRiesgoORM.fecha.desc()))]

    def por_referencia(self, referencia: str) -> list[EvaluacionRiesgo]:
        q = select(m.EvaluacionRiesgoORM).where(m.EvaluacionRiesgoORM.referencia == referencia)
        return [mp.evaluacion_a_entidad(o) for o in self._s.scalars(q.order_by(m.EvaluacionRiesgoORM.fecha.desc()))]

    def alertas(
        self, tipo: TipoRiesgo | None, solo_abiertas: bool, limite: int, desplazamiento: int
    ) -> Pagina[EvaluacionRiesgo]:
        q = select(m.EvaluacionRiesgoORM).where(m.EvaluacionRiesgoORM.alerta.is_(True))
        if tipo:
            q = q.where(m.EvaluacionRiesgoORM.tipo_riesgo == tipo.value)
        if solo_abiertas:
            q = q.where(m.EvaluacionRiesgoORM.estado_alerta == EstadoAlerta.ABIERTA.value)
        q = q.order_by(m.EvaluacionRiesgoORM.fecha.desc(), m.EvaluacionRiesgoORM.id_evaluacion.desc())
        return self._pagina(q, mp.evaluacion_a_entidad, limite, desplazamiento)

    def contar_alertas_abiertas(self, id_cliente: int) -> int:
        q = select(func.count()).where(
            m.EvaluacionRiesgoORM.id_cliente == id_cliente,
            m.EvaluacionRiesgoORM.alerta.is_(True),
            m.EvaluacionRiesgoORM.estado_alerta == EstadoAlerta.ABIERTA.value,
            m.EvaluacionRiesgoORM.tipo_riesgo.in_([TipoRiesgo.AML.value, TipoRiesgo.FRAUDE.value]),
        )
        return self._s.scalar(q) or 0


class RepositorioCuentasSQL(_Repo):
    def agregar(self, cuenta: CuentaDeposito) -> CuentaDeposito:
        o = mp.cuenta_a_orm(cuenta)
        self._s.add(o)
        self._s.flush()
        cuenta.id_cuenta = o.id_cuenta
        return cuenta

    def obtener(self, id_cuenta: int) -> CuentaDeposito | None:
        o = self._s.get(m.CuentaDepositoORM, id_cuenta)
        return mp.cuenta_a_entidad(o) if o else None

    def por_numero(self, numero_cuenta: str) -> CuentaDeposito | None:
        o = self._s.scalar(select(m.CuentaDepositoORM).where(m.CuentaDepositoORM.numero_cuenta == numero_cuenta))
        return mp.cuenta_a_entidad(o) if o else None

    def por_cliente(self, id_cliente: int) -> list[CuentaDeposito]:
        q = select(m.CuentaDepositoORM).where(m.CuentaDepositoORM.id_cliente == id_cliente)
        return [mp.cuenta_a_entidad(o) for o in self._s.scalars(q.order_by(m.CuentaDepositoORM.id_cuenta))]

    def siguiente_consecutivo(self, tipo: TipoCuenta) -> int:
        q = select(func.count()).where(m.CuentaDepositoORM.tipo == tipo.value)
        return (self._s.scalar(q) or 0) + 1

    def activas_de_ahorro(self) -> list[CuentaDeposito]:
        q = select(m.CuentaDepositoORM).where(
            m.CuentaDepositoORM.tipo == TipoCuenta.AHORRO.value,
            m.CuentaDepositoORM.estado == EstadoCuenta.ACTIVA.value,
        )
        return [mp.cuenta_a_entidad(o) for o in self._s.scalars(q.order_by(m.CuentaDepositoORM.id_cuenta))]

    def actualizar(self, cuenta: CuentaDeposito) -> None:
        o = self._s.get(m.CuentaDepositoORM, cuenta.id_cuenta)
        assert o is not None
        mp.cuenta_a_orm(cuenta, o)


class RepositorioCDTSQL(_Repo):
    def agregar(self, cdt: CDT) -> CDT:
        o = mp.cdt_a_orm(cdt)
        self._s.add(o)
        self._s.flush()
        cdt.id_cdt = o.id_cdt
        return cdt

    def obtener(self, id_cdt: int) -> CDT | None:
        o = self._s.get(m.CDTORM, id_cdt)
        return mp.cdt_a_entidad(o) if o else None

    def por_cliente(self, id_cliente: int) -> list[CDT]:
        q = select(m.CDTORM).where(m.CDTORM.id_cliente == id_cliente).order_by(m.CDTORM.id_cdt)
        return [mp.cdt_a_entidad(o) for o in self._s.scalars(q)]

    def vencidos_a(self, fecha: date) -> list[CDT]:
        q = select(m.CDTORM).where(m.CDTORM.estado == EstadoCDT.VIGENTE.value, m.CDTORM.fecha_vencimiento <= fecha)
        return [mp.cdt_a_entidad(o) for o in self._s.scalars(q.order_by(m.CDTORM.id_cdt))]

    def actualizar(self, cdt: CDT) -> None:
        o = self._s.get(m.CDTORM, cdt.id_cdt)
        assert o is not None
        mp.cdt_a_orm(cdt, o)


class RepositorioCreditosSQL(_Repo):
    def agregar(self, credito: Credito) -> Credito:
        o = mp.credito_a_orm(credito)
        self._s.add(o)
        self._s.flush()
        credito.id_credito = o.id_credito
        return credito

    def obtener(self, id_credito: int) -> Credito | None:
        o = self._s.get(m.CreditoORM, id_credito)
        return mp.credito_a_entidad(o) if o else None

    def por_cliente(self, id_cliente: int) -> list[Credito]:
        q = select(m.CreditoORM).where(m.CreditoORM.id_cliente == id_cliente).order_by(m.CreditoORM.id_credito)
        return [mp.credito_a_entidad(o) for o in self._s.scalars(q)]

    def listar(self, estados: Sequence[EstadoCredito] | None) -> list[Credito]:
        q = select(m.CreditoORM)
        if estados:
            q = q.where(m.CreditoORM.estado.in_([e.value for e in estados]))
        return [mp.credito_a_entidad(o) for o in self._s.scalars(q.order_by(m.CreditoORM.id_credito.desc()))]

    def actualizar(self, credito: Credito) -> None:
        o = self._s.get(m.CreditoORM, credito.id_credito)
        assert o is not None
        mp.credito_a_orm(credito, o)

    def agregar_cuotas(self, cuotas: list[CuotaAmortizacion]) -> None:
        objetos = [mp.cuota_a_orm(c) for c in cuotas]
        self._s.add_all(objetos)
        self._s.flush()
        for c, o in zip(cuotas, objetos, strict=True):
            c.id_cuota = o.id_cuota

    def cuotas(self, id_credito: int) -> list[CuotaAmortizacion]:
        q = select(m.CuotaAmortizacionORM).where(m.CuotaAmortizacionORM.id_credito == id_credito)
        return [mp.cuota_a_entidad(o) for o in self._s.scalars(q.order_by(m.CuotaAmortizacionORM.numero))]

    def actualizar_cuota(self, cuota: CuotaAmortizacion) -> None:
        o = self._s.get(m.CuotaAmortizacionORM, cuota.id_cuota)
        assert o is not None
        mp.cuota_a_orm(cuota, o)


_TIPOS_DEBITO = [t.value for t, s in SENTIDO.items() if s == Sentido.DEBITO]
_TIPOS_CREDITO = [t.value for t, s in SENTIDO.items() if s == Sentido.CREDITO]


class RepositorioTransaccionesSQL(_Repo):
    def agregar(self, tx: Transaccion) -> Transaccion:
        o = mp.transaccion_a_orm(tx)
        self._s.add(o)
        self._s.flush()
        tx.id_transaccion = o.id_transaccion
        return tx

    def obtener(self, id_transaccion: int) -> Transaccion | None:
        o = self._s.get(m.TransaccionORM, id_transaccion)
        return mp.transaccion_a_entidad(o) if o else None

    def buscar(self, filtro: FiltroTransacciones) -> Pagina[Transaccion]:
        t = m.TransaccionORM
        q = select(t)
        if filtro.id_cuenta is not None:
            q = q.where(t.id_cuenta == filtro.id_cuenta)
        if filtro.desde is not None:
            q = q.where(t.fecha_hora >= mp.a_local(filtro.desde))
        if filtro.hasta is not None:
            q = q.where(t.fecha_hora < mp.a_local(filtro.hasta))
        if filtro.solo_debitos:
            q = q.where(t.tipo.in_(_TIPOS_DEBITO))
        q = q.order_by(t.fecha_hora.desc(), t.id_transaccion.desc())
        return self._pagina(q, mp.transaccion_a_entidad, filtro.limite, filtro.desplazamiento)

    def por_referencia(self, referencia: str) -> list[Transaccion]:
        q = select(m.TransaccionORM).where(m.TransaccionORM.referencia == referencia)
        return [mp.transaccion_a_entidad(o) for o in self._s.scalars(q.order_by(m.TransaccionORM.id_transaccion))]

    def resumen_por_dia(self, desde: date, hasta: date) -> list[dict[str, Any]]:
        t = m.TransaccionORM
        # En SQLite CAST(... AS DATE) no sirve: se usa date().
        es_sqlite = self._s.get_bind().dialect.name == "sqlite"
        dia = func.date(t.fecha_hora) if es_sqlite else cast(t.fecha_hora, Date)
        q = (
            select(
                dia.label("dia"),
                func.count().label("cantidad"),
                func.sum(case((t.tipo.in_(_TIPOS_CREDITO), t.valor), else_=0)).label("creditos"),
                func.sum(case((t.tipo.in_(_TIPOS_DEBITO), t.valor), else_=0)).label("debitos"),
            )
            .where(t.fecha_hora >= desde, t.fecha_hora < hasta + timedelta(days=1))
            .group_by(dia)
            .order_by(dia)
        )
        # sum() conserva el tipo DecimalExacto de la columna: el resultado ya viene en pesos.
        return [
            {
                "dia": str(f.dia),
                "cantidad": f.cantidad,
                "creditos": Dinero(Decimal(f.creditos or 0)),
                "debitos": Dinero(Decimal(f.debitos or 0)),
            }
            for f in self._s.execute(q)
        ]


class RepositorioAsientosSQL(_Repo):
    def agregar_varios(self, asientos: list[AsientoContable]) -> None:
        objetos = [mp.asiento_a_orm(a) for a in asientos]
        self._s.add_all(objetos)
        self._s.flush()
        for a, o in zip(asientos, objetos, strict=True):
            a.id_asiento = o.id_asiento

    def por_transaccion(self, id_transaccion: int) -> list[AsientoContable]:
        q = select(m.AsientoContableORM).where(m.AsientoContableORM.id_transaccion == id_transaccion)
        return [mp.asiento_a_entidad(o) for o in self._s.scalars(q.order_by(m.AsientoContableORM.id_asiento))]

    def libro_diario(self, desde: date, hasta: date, limite: int, desplazamiento: int) -> Pagina[AsientoContable]:
        a = m.AsientoContableORM
        q = select(a).where(a.fecha_contable >= desde, a.fecha_contable <= hasta).order_by(a.id_asiento.desc())
        return self._pagina(q, mp.asiento_a_entidad, limite, desplazamiento)

    def saldos_por_cuenta(self, hasta: date) -> list[tuple[str, Dinero, Dinero]]:
        """Sumas de débitos y créditos por cuenta PUC (sum() conserva el tipo DecimalExacto)."""
        a = m.AsientoContableORM
        q = (
            select(a.cuenta_puc, func.sum(a.debito), func.sum(a.credito))
            .where(a.fecha_contable <= hasta)
            .group_by(a.cuenta_puc)
            .order_by(a.cuenta_puc)
        )
        return [(puc, Dinero(Decimal(d or 0)), Dinero(Decimal(c or 0))) for puc, d, c in self._s.execute(q)]


class RepositorioAuditoriaSQL(_Repo):
    """Append-only: no expone actualizar ni borrar."""

    def ultimo_hash(self) -> str:
        q = select(m.RegistroAuditoriaORM.hash_integridad).order_by(m.RegistroAuditoriaORM.id_evento.desc()).limit(1)
        return self._s.scalar(q) or HASH_GENESIS

    def agregar(self, registro: RegistroAuditoria) -> RegistroAuditoria:
        o = mp.auditoria_a_orm(registro)
        self._s.add(o)
        self._s.flush()
        registro.id_evento = o.id_evento
        return registro

    def buscar(
        self, entidad: str | None, usuario: str | None, limite: int, desplazamiento: int
    ) -> Pagina[RegistroAuditoria]:
        r = m.RegistroAuditoriaORM
        q = select(r)
        if entidad:
            q = q.where(r.entidad == entidad)
        if usuario:
            q = q.where(r.usuario == usuario)
        return self._pagina(q.order_by(r.id_evento.desc()), mp.auditoria_a_entidad, limite, desplazamiento)

    def cadena_completa(self) -> list[RegistroAuditoria]:
        q = select(m.RegistroAuditoriaORM).order_by(m.RegistroAuditoriaORM.id_evento)
        return [mp.auditoria_a_entidad(o) for o in self._s.scalars(q)]


class RepositorioUsuariosSQL(_Repo):
    def agregar(self, usuario: Usuario) -> Usuario:
        o = mp.usuario_a_orm(usuario)
        self._s.add(o)
        self._s.flush()
        usuario.id_usuario = o.id_usuario
        return usuario

    def obtener(self, id_usuario: int) -> Usuario | None:
        o = self._s.get(m.UsuarioORM, id_usuario)
        return mp.usuario_a_entidad(o) if o else None

    def por_username(self, username: str) -> Usuario | None:
        o = self._s.scalar(select(m.UsuarioORM).where(m.UsuarioORM.username == username))
        return mp.usuario_a_entidad(o) if o else None

    def listar(self) -> list[Usuario]:
        filas = self._s.scalars(select(m.UsuarioORM).order_by(m.UsuarioORM.rol, m.UsuarioORM.username))
        return [mp.usuario_a_entidad(o) for o in filas]

    def actualizar(self, usuario: Usuario) -> None:
        o = self._s.get(m.UsuarioORM, usuario.id_usuario)
        assert o is not None
        mp.usuario_a_orm(usuario, o)


class RepositorioCanalesSQL(_Repo):
    def obtener(self, codigo: CodigoCanal) -> Canal | None:
        o = self._s.get(m.CanalORM, codigo.value)
        return mp.canal_a_entidad(o) if o else None

    def listar(self) -> list[Canal]:
        return [mp.canal_a_entidad(o) for o in self._s.scalars(select(m.CanalORM).order_by(m.CanalORM.codigo))]

    def guardar(self, canal: Canal) -> None:
        o = self._s.get(m.CanalORM, canal.codigo.value) or m.CanalORM(codigo=canal.codigo.value)
        o.nombre = canal.nombre
        o.habilitado = canal.habilitado
        self._s.add(o)

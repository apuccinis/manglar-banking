"""Datos demo: `uv run python -m app.infraestructura.seed`. Credenciales de prueba, solo para local.

Los movimientos históricos se generan llamando a los mismos casos de uso que usa la API, con un reloj
simulado que avanza por los últimos ~90 días. Así todo queda contabilizado y auditado como en operación real.
"""

import logging
import random
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from app.adaptadores.salida.plataforma.reloj import RelojFijo, RelojSistema
from app.casos_uso.captacion.cdt import ComandoConstituirCDT
from app.casos_uso.captacion.cuentas import ComandoAbrirCuenta
from app.casos_uso.clientes.vincular import ComandoVincularCliente
from app.casos_uso.colocacion.creditos import (
    ComandoDecidirCredito,
    ComandoDesembolsar,
    ComandoPagarCuota,
    ComandoSolicitarCredito,
)
from app.casos_uso.operaciones.pagos import ComandoEfectivo, ComandoPSE, ComandoTransferencia
from app.entidades.captacion import CuentaDeposito, TipoCuenta
from app.entidades.clientes import Cliente, TipoCliente
from app.entidades.colocacion import LineaCredito, Recomendacion
from app.entidades.errores import ErrorDominio
from app.entidades.gobierno import Actor, Canal, CodigoCanal, Rol, Usuario
from app.entidades.parametros import CIUDADES
from app.entidades.valores import Dinero, TipoDocumento
from app.infraestructura.config import obtener_configuracion
from app.infraestructura.contenedor import Contenedor

log = logging.getLogger("manglar.seed")

CONTRASENA_DEMO = "Demo2026!"
DIAS_HISTORIA = 90

_SLUG = {
    "Bogotá": "bogota",
    "Medellín": "medellin",
    "Cali": "cali",
    "Barranquilla": "barranquilla",
    "Bucaramanga": "bucaramanga",
}

# (username, rol, nombre, ciudad)
USUARIOS_INTERNOS: list[tuple[str, Rol, str, str | None]] = [
    ("asesor.bogota", Rol.ASESOR, "Laura Gómez (asesora)", "Bogotá"),
    ("asesor.medellin", Rol.ASESOR, "Santiago Restrepo (asesor)", "Medellín"),
    ("asesor.cali", Rol.ASESOR, "Natalia Caicedo (asesora)", "Cali"),
    ("asesor.barranquilla", Rol.ASESOR, "Óscar Fontalvo (asesor)", "Barranquilla"),
    ("asesor.bucaramanga", Rol.ASESOR, "Lina Serrano (asesora)", "Bucaramanga"),
    ("cajero.bogota", Rol.CAJERO, "Andrés Pérez (cajero)", "Bogotá"),
    ("cajero.medellin", Rol.CAJERO, "Juliana Zapata (cajera)", "Medellín"),
    ("cajero.cali", Rol.CAJERO, "Valentina Ríos (cajera)", "Cali"),
    ("cajero.barranquilla", Rol.CAJERO, "Kelly Barrios (cajera)", "Barranquilla"),
    ("cajero.bucaramanga", Rol.CAJERO, "Diego Pinzón (cajero)", "Bucaramanga"),
    ("analista.bogota", Rol.ANALISTA_CREDITO, "Camilo Torres (analista de crédito)", "Bogotá"),
    ("gerente.bogota", Rol.GERENTE_OFICINA, "Marcela Díaz (gerente de oficina)", "Bogotá"),
    ("gerente.medellin", Rol.GERENTE_OFICINA, "Alejandro Uribe (gerente de oficina)", "Medellín"),
    ("gerente.cali", Rol.GERENTE_OFICINA, "Carolina Lozano (gerente de oficina)", "Cali"),
    ("gerente.barranquilla", Rol.GERENTE_OFICINA, "Rafael Charris (gerente de oficina)", "Barranquilla"),
    ("gerente.bucaramanga", Rol.GERENTE_OFICINA, "Adriana Rueda (gerente de oficina)", "Bucaramanga"),
    ("director.financiero", Rol.DIRECTOR_FINANCIERO, "Ricardo Méndez (director financiero)", None),
    ("oficial.riesgos", Rol.OFICIAL_RIESGOS, "Paula Herrera (oficial de riesgos)", None),
    ("oficial.seguridad", Rol.OFICIAL_SEGURIDAD, "Julián Castro (oficial de seguridad)", None),
    ("auditor", Rol.AUDITOR, "Diana Morales (auditora interna)", None),
    ("admin.ti", Rol.ADMIN_TI, "Felipe Ortiz (administrador de TI)", None),
]

CANALES = [
    (CodigoCanal.OFICINA, "Oficinas y cajas"),
    (CodigoCanal.WEB, "Portal web"),
    (CodigoCanal.MOVIL, "App móvil"),
    (CodigoCanal.CORPORATIVO, "Portal empresarial"),
    (CodigoCanal.H2H, "Integraciones H2H"),
    (CodigoCanal.BATCH, "Procesos batch"),
]

NOMBRES = [
    "Ana María",
    "Juan Carlos",
    "Luisa Fernanda",
    "Carlos Andrés",
    "Paola Andrea",
    "Jorge Iván",
    "Daniela",
    "Sebastián",
    "Catalina",
    "Felipe",
    "Manuela",
    "Alejandro",
    "Valeria",
    "Mateo",
    "Isabella",
    "Nicolás",
    "Sara",
    "Esteban",
    "Gabriela",
    "Tomás",
    "Mariana",
    "David",
    "Laura Sofía",
    "Julián",
]
APELLIDOS = [
    "García",
    "Rodríguez",
    "Martínez",
    "López",
    "González",
    "Hernández",
    "Ramírez",
    "Moreno",
    "Jiménez",
    "Vargas",
    "Castro",
    "Ortiz",
    "Rojas",
    "Muñoz",
    "Salazar",
    "Ospina",
    "Arango",
    "Cárdenas",
    "Mejía",
    "Quintero",
]
EMPRESAS = [
    "Café de los Andes S.A.S.",
    "Logística del Caribe S.A.S.",
    "Textiles Antioquia S.A.",
    "Agroindustrias del Valle S.A.S.",
    "Construcciones Santander S.A.",
    "Distribuidora Magdalena S.A.S.",
    "Tecnología Pacífico S.A.S.",
    "Alimentos La Sabana S.A.",
    "Transportes Cordillera S.A.S.",
    "Farmacéutica Guayacán S.A.S.",
]
COMERCIOS_PSE = [
    "Empresa de Energía",
    "Acueducto Municipal",
    "Operador Móvil",
    "Universidad Nacional",
    "Aerolínea Cóndor",
]

# Clientes de los usuarios demo (documentos ficticios elegidos con buen puntaje en la central simulada).
DEMO_PERSONAL = ("CC", "1020304050", "María Fernanda Rojas Castaño", "Bogotá", "mariaf.rojas@correo.example")
DEMO_EMPRESA = ("NIT", "900123456", "Café de los Andes S.A.S.", "Medellín", "tesoreria@cafeandes.example")
DOC_PEP = "52888004"
DOC_BLOQUEADO = "79999001"


def sembrar_base(c: Contenedor) -> bool:
    """Canales y usuarios internos. Devuelve False si ya existían."""
    with c.uow() as uow:
        if uow.usuarios.por_username("admin.ti") is not None:
            return False
        for codigo, nombre in CANALES:
            uow.canales.guardar(Canal(codigo, nombre, True))
        hash_demo = c.hasher.hashear(CONTRASENA_DEMO)
        for username, rol, nombre, ciudad in USUARIOS_INTERNOS:
            uow.usuarios.agregar(Usuario(None, username, hash_demo, rol, nombre, ciudad))
        uow.commit()
    return True


def actor_de(username: str, rol: Rol, ciudad: str | None = None, id_cliente: int | None = None) -> Actor:
    return Actor(username=username, rol=rol, ciudad=ciudad, id_cliente=id_cliente, ip_origen="10.0.0.10")


@dataclass
class ClienteDemo:
    cliente: Cliente
    actor: Actor
    cuentas: list[CuentaDeposito]


class Sembrador:
    def __init__(self, c: Contenedor, reloj: RelojFijo, inicio: datetime):
        self.c = c
        self.reloj = reloj
        self.inicio = inicio
        self.azar = random.Random(2026)
        self.clientes: list[ClienteDemo] = []
        self.hash_demo = c.hasher.hashear(CONTRASENA_DEMO)

    # ---------------- vinculación y cuentas
    def _asesor(self, ciudad: str) -> Actor:
        return actor_de(f"asesor.{_SLUG[ciudad]}", Rol.ASESOR, ciudad)

    def _cajero(self, ciudad: str) -> Actor:
        return actor_de(f"cajero.{_SLUG[ciudad]}", Rol.CAJERO, ciudad)

    def vincular(
        self,
        tipo: TipoCliente,
        tipo_doc: str,
        numero: str,
        nombre: str,
        ciudad: str,
        email: str | None,
        username: str | None = None,
    ) -> ClienteDemo | None:
        comando = ComandoVincularCliente(
            self._asesor(ciudad),
            tipo,
            TipoDocumento(tipo_doc),
            numero,
            nombre,
            ciudad,
            email,
            f"3{self.azar.randint(100000000, 199999999)}",
        )
        try:
            r = self.c.vincular_cliente().ejecutar(comando)
        except ErrorDominio as e:
            log.info("Vinculación rechazada (esperado en la demo): %s", e.mensaje)
            return None
        cliente = r.cliente
        assert cliente.id_cliente is not None
        rol = Rol.CLIENTE_CORPORATIVO if tipo == TipoCliente.PJ else Rol.CLIENTE_PERSONAL
        username = username or f"cliente.{numero}"
        with self.c.uow() as uow:
            uow.usuarios.agregar(
                Usuario(None, username, self.hash_demo, rol, nombre, ciudad, id_cliente=cliente.id_cliente)
            )
            uow.commit()
        demo = ClienteDemo(cliente, actor_de(username, rol, ciudad, cliente.id_cliente), [])
        self.clientes.append(demo)
        return demo

    def abrir(self, demo: ClienteDemo, tipo: TipoCuenta, cupo: str | None = None) -> CuentaDeposito:
        cuenta = self.c.abrir_cuenta().ejecutar(
            ComandoAbrirCuenta(
                self._asesor(demo.cliente.ciudad), demo.cliente.id_cliente or 0, tipo, Dinero.de(cupo) if cupo else None
            )
        )
        demo.cuentas.append(cuenta)
        return cuenta

    def en(self, momento: datetime) -> None:
        self.reloj.fijar(momento)

    def ejecutar(self, momento: datetime, accion: Callable[[], object]) -> None:
        self.en(momento)
        try:
            accion()
        except ErrorDominio as e:
            log.debug("Operación omitida en el seed: %s", e.mensaje)

    # ---------------- operaciones
    def consignar(self, demo: ClienteDemo, cuenta: CuentaDeposito, valor: Decimal) -> Callable[[], object]:
        return lambda: self.c.consignar().ejecutar(
            ComandoEfectivo(self._cajero(demo.cliente.ciudad), cuenta.numero_cuenta, Dinero(valor))
        )

    def retirar(self, demo: ClienteDemo, cuenta: CuentaDeposito, valor: Decimal) -> Callable[[], object]:
        return lambda: self.c.retirar().ejecutar(
            ComandoEfectivo(self._cajero(demo.cliente.ciudad), cuenta.numero_cuenta, Dinero(valor))
        )

    def transferir(self, demo: ClienteDemo, origen: str, destino: str, valor: Decimal) -> Callable[[], object]:
        canal = (
            CodigoCanal.CORPORATIVO
            if demo.actor.rol == Rol.CLIENTE_CORPORATIVO
            else self.azar.choice([CodigoCanal.WEB, CodigoCanal.MOVIL])
        )
        return lambda: self.c.transferir_entre_cuentas().ejecutar(
            ComandoTransferencia(demo.actor, origen, destino, Dinero(valor), canal)
        )

    def pse(self, demo: ClienteDemo, cuenta: CuentaDeposito, valor: Decimal) -> Callable[[], object]:
        canal = CodigoCanal.CORPORATIVO if demo.actor.rol == Rol.CLIENTE_CORPORATIVO else CodigoCanal.WEB
        comercio = self.azar.choice(COMERCIOS_PSE)
        return lambda: self.c.pagar_pse().ejecutar(
            ComandoPSE(demo.actor, cuenta.numero_cuenta, comercio, Dinero(valor), canal)
        )

    def _valor(self, minimo: int, maximo: int, multiplo: int = 1000) -> Decimal:
        return Decimal(self.azar.randint(minimo // multiplo, maximo // multiplo) * multiplo)

    def _momento(self, dia: int) -> datetime:
        base = self.inicio + timedelta(days=dia)
        return base.replace(
            hour=self.azar.randint(8, 17), minute=self.azar.randint(0, 59), second=self.azar.randint(0, 59)
        )

    # ---------------- guion del seed
    def clientes_y_cuentas(self) -> None:
        self.en(self.inicio)
        personal = self.vincular(TipoCliente.PN, *DEMO_PERSONAL[:4], DEMO_PERSONAL[4], username="cliente.personal")
        empresa = self.vincular(TipoCliente.PJ, *DEMO_EMPRESA[:4], DEMO_EMPRESA[4], username="cliente.empresa")
        assert personal and empresa
        self.abrir(personal, TipoCuenta.AHORRO)
        self.abrir(personal, TipoCuenta.CORRIENTE, "2000000")
        self.abrir(empresa, TipoCuenta.CORRIENTE, "30000000")
        self.abrir(empresa, TipoCuenta.AHORRO)

        for i in range(38):
            self.en(self.inicio + timedelta(hours=i))
            nombre = f"{self.azar.choice(NOMBRES)} {self.azar.choice(APELLIDOS)} {self.azar.choice(APELLIDOS)}"
            numero = DOC_PEP if i == 7 else str(self.azar.randint(10_000_000, 1_099_999_999))
            ciudad = CIUDADES[i % len(CIUDADES)]
            correo = f"{nombre.split()[0].lower()}.{i}@correo.example" if i % 3 else None
            demo = self.vincular(TipoCliente.PN, "CC", numero, nombre, ciudad, correo)
            if demo:
                self.abrir(demo, TipoCuenta.AHORRO)
                if i % 4 == 0:
                    self.abrir(demo, TipoCuenta.CORRIENTE, "1000000")

        for i, razon in enumerate(EMPRESAS[1:]):
            self.en(self.inicio + timedelta(days=1, hours=i))
            ciudad = CIUDADES[(i + 2) % len(CIUDADES)]
            nit = str(900_200_000 + i * 7919)
            demo = self.vincular(TipoCliente.PJ, "NIT", nit, razon, ciudad, f"finanzas{i}@empresa.example")
            if demo:
                self.abrir(demo, TipoCuenta.CORRIENTE, "20000000")

        # Un documento reportado en lista restrictiva: se rechaza y genera alerta AML.
        self.en(self.inicio + timedelta(days=2, hours=3))
        self.vincular(TipoCliente.PN, "CC", DOC_BLOQUEADO, "Hernán Darío Quiceno Pardo", "Cali", None)

    def movimientos(self) -> None:
        plan: list[tuple[datetime, Callable[[], object]]] = []
        todas = [(d, cu) for d in self.clientes for cu in d.cuentas]
        for demo, cuenta in todas:
            es_empresa = demo.cliente.tipo_cliente == TipoCliente.PJ
            escala = 8 if es_empresa else 1
            efectivo = 2 if es_empresa else 1  # las empresas mueven más por transferencia que en efectivo
            plan.append(
                (self._momento(2), self.consignar(demo, cuenta, self._valor(800_000 * efectivo, 4_500_000 * efectivo)))
            )
            for semana in range(DIAS_HISTORIA // 7):
                dia = 3 + semana * 7
                if self.azar.random() < 0.6:
                    plan.append(
                        (
                            self._momento(dia),
                            self.consignar(demo, cuenta, self._valor(200_000 * efectivo, 2_500_000 * efectivo)),
                        )
                    )
                if self.azar.random() < 0.45:
                    plan.append(
                        (self._momento(dia + 2), self.retirar(demo, cuenta, self._valor(50_000, 600_000 * efectivo)))
                    )
                if self.azar.random() < 0.35:
                    destino = self.azar.choice(todas)[1]
                    if destino.numero_cuenta != cuenta.numero_cuenta:
                        plan.append(
                            (
                                self._momento(dia + 3),
                                self.transferir(
                                    demo,
                                    cuenta.numero_cuenta,
                                    destino.numero_cuenta,
                                    self._valor(30_000, 900_000 * escala),
                                ),
                            )
                        )
                if self.azar.random() < 0.3:
                    plan.append((self._momento(dia + 4), self.pse(demo, cuenta, self._valor(40_000, 450_000 * escala))))

        # Operaciones en efectivo por encima del umbral AML (alertas para la bandeja del oficial de riesgos).
        for demo, cuenta in self.azar.sample(todas, 4):
            plan.append(
                (
                    self._momento(self.azar.randint(20, DIAS_HISTORIA - 5)),
                    self.consignar(demo, cuenta, self._valor(12_000_000, 35_000_000)),
                )
            )
        # Ráfaga de débitos (regla de fraude: 5 débitos en menos de 10 minutos).
        demo, cuenta = todas[10]
        base = self._momento(60)
        plan.append((base - timedelta(hours=1), self.consignar(demo, cuenta, Decimal("3000000"))))
        for k in range(5):
            plan.append((base + timedelta(minutes=k), self.pse(demo, cuenta, Decimal(120_000 + k * 10_000))))

        self.colocacion_y_cdt(plan)
        for momento, accion in sorted(plan, key=lambda p: p[0]):
            self.ejecutar(momento, accion)
        log.info("Movimientos históricos: %s operaciones programadas.", len(plan))

    # ---------------- CDT y créditos
    def credito(
        self,
        plan: list[tuple[datetime, Callable[[], object]]],
        demo: ClienteDemo,
        linea: LineaCredito,
        monto: int,
        plazo: int,
        dia: int,
        pagos: int,
        hasta: str = "DESEMBOLSADO",
    ) -> None:
        analista = actor_de("analista.bogota", Rol.ANALISTA_CREDITO, "Bogotá")
        ciudad = demo.cliente.ciudad
        aprobador = (
            analista
            if monto <= 50_000_000
            else actor_de(f"gerente.{_SLUG[ciudad]}", Rol.GERENTE_OFICINA, ciudad)
            if monto <= 200_000_000
            else actor_de("director.financiero", Rol.DIRECTOR_FINANCIERO)
        )
        cuenta = demo.cuentas[0]
        creado: list[int] = []

        def originar() -> None:
            cred = self.c.solicitar_credito().ejecutar(
                ComandoSolicitarCredito(
                    self._asesor(demo.cliente.ciudad),
                    demo.cliente.id_cliente or 0,
                    linea,
                    Dinero(Decimal(monto)),
                    plazo,
                )
            )
            creado.append(cred.id_credito or 0)
            if hasta == "SOLICITADO":
                return
            self.reloj.avanzar(hours=2)
            evaluacion = self.c.evaluar_credito().ejecutar(analista, creado[0])
            if hasta == "EN_EVALUACION":
                return
            self.reloj.avanzar(hours=3)
            aprobar = evaluacion.recomendacion != Recomendacion.RECHAZAR
            motivo = "Cumple política de crédito" if aprobar else "Puntaje por debajo del mínimo"
            self.c.decidir_credito().ejecutar(ComandoDecidirCredito(aprobador, creado[0], aprobar, motivo))
            if aprobar and hasta == "DESEMBOLSADO":
                self.reloj.avanzar(days=1)
                self.c.desembolsar_credito().ejecutar(ComandoDesembolsar(analista, creado[0], cuenta.numero_cuenta))

        inicio = self._momento(dia)
        plan.append((inicio, originar))
        for k in range(pagos):
            momento = inicio + timedelta(days=30 * (k + 1) + self.azar.randint(0, 2))
            plan.append(
                (
                    momento,
                    lambda: (
                        self.c.pagar_cuota().ejecutar(
                            ComandoPagarCuota(
                                self._cajero(demo.cliente.ciudad), creado[0], cuenta.numero_cuenta, CodigoCanal.OFICINA
                            )
                        )
                        if creado
                        else None
                    ),
                )
            )

    def cdt(
        self,
        plan: list[tuple[datetime, Callable[[], object]]],
        demo: ClienteDemo,
        monto: int,
        plazo: int,
        renovar: bool,
        dia: int,
    ) -> None:
        cuenta = demo.cuentas[0]

        def constituir() -> None:
            # El cliente consigna el dinero en la oficina y con él constituye el CDT.
            self.consignar(demo, cuenta, Decimal(monto))()
            self.reloj.avanzar(minutes=20)
            self.c.constituir_cdt().ejecutar(
                ComandoConstituirCDT(
                    self._asesor(demo.cliente.ciudad),
                    demo.cliente.id_cliente or 0,
                    cuenta.numero_cuenta,
                    Dinero(Decimal(monto)),
                    plazo,
                    renovar,
                    CodigoCanal.OFICINA,
                )
            )

        plan.append((self._momento(dia), constituir))

    def colocacion_y_cdt(self, plan: list[tuple[datetime, Callable[[], object]]]) -> None:
        personal, empresa = self.clientes[0], self.clientes[1]
        otros = [d for d in self.clientes[2:] if d.cuentas]
        L = LineaCredito
        # Créditos vigentes y al día, en mora (sin pagos) y la cartera de la empresa demo.
        self.credito(plan, empresa, L.VEHICULAR, 120_000_000, 60, 5, 2)
        self.credito(plan, personal, L.EDUCATIVO, 12_000_000, 24, 6, 2)
        for i, (linea, monto, plazo, pagos) in enumerate(
            [
                (L.LIBRE_INVERSION, 18_000_000, 36, 2),
                (L.VEHICULAR, 45_000_000, 60, 2),
                (L.HIPOTECARIO, 260_000_000, 180, 2),
                (L.LIBRE_INVERSION, 9_000_000, 24, 0),  # en mora > 60 días
                (L.EDUCATIVO, 6_500_000, 18, 1),  # en mora 1-30
                (L.LIBRE_INVERSION, 35_000_000, 48, 0),  # en mora 31-60
                (L.VEHICULAR, 70_000_000, 72, 1),
                (L.LIBRE_INVERSION, 4_000_000, 12, 2),
            ]
        ):
            dia = 8 + i * 3 if pagos or i != 5 else 40
            self.credito(plan, otros[i * 3 % len(otros)], linea, monto, plazo, dia, pagos)
        # Bandeja de evaluación para la demo.
        self.credito(plan, otros[4], L.VEHICULAR, 38_000_000, 48, DIAS_HISTORIA - 3, 0, hasta="SOLICITADO")
        self.credito(plan, otros[9], L.LIBRE_INVERSION, 150_000_000, 60, DIAS_HISTORIA - 2, 0, hasta="SOLICITADO")
        self.credito(plan, otros[12], L.EDUCATIVO, 15_000_000, 36, DIAS_HISTORIA - 1, 0, hasta="EN_EVALUACION")
        # CDT: algunos vencen durante la historia y los liquida el cierre diario.
        self.cdt(plan, personal, 5_000_000, 360, False, 4)
        self.cdt(plan, empresa, 60_000_000, 180, True, 7)
        for i, (monto, plazo, renovar) in enumerate(
            [
                (2_000_000, 30, False),
                (3_500_000, 60, True),
                (8_000_000, 90, False),
                (1_500_000, 540, False),
                (4_000_000, 30, True),
            ]
        ):
            self.cdt(plan, otros[(i * 5 + 1) % len(otros)], monto, plazo, renovar, 5 + i * 4)


def sembrar_demo(c: Contenedor, reloj: RelojFijo) -> None:
    hoy = RelojSistema(c.config.zona_horaria).ahora()
    inicio = (hoy - timedelta(days=DIAS_HISTORIA)).replace(hour=8, minute=0, second=0)
    s = Sembrador(c, reloj, inicio)
    s.clientes_y_cuentas()
    s.movimientos()
    # Cierre diario de los últimos días: causa intereses, liquida CDT vencidos y marca la mora.
    for dias_atras in (2, 1):
        reloj.fijar((hoy - timedelta(days=dias_atras)).replace(hour=23, minute=30, second=0))
        c.cierre_diario().ejecutar(reloj.hoy())
    reloj.fijar(hoy)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("manglar.notificaciones").setLevel(logging.WARNING)
    logging.getLogger("manglar.pagos").setLevel(logging.WARNING)
    config = obtener_configuracion()
    reloj = RelojFijo(RelojSistema(config.zona_horaria).ahora())
    c = Contenedor(config, reloj=reloj)
    if not sembrar_base(c):
        log.info("La base ya tiene datos; no se cargó nada. Para empezar de cero: make reiniciar (o borra manglar.db).")
        return
    sembrar_demo(c, reloj)
    log.info("Datos demo cargados. Contraseña de todos los usuarios demo: %s", CONTRASENA_DEMO)


if __name__ == "__main__":
    main()

"""Composition root: el único lugar que conoce todas las capas y arma las dependencias.

Cambiar un adaptador (SQLite -> Aurora PostgreSQL, bus en memoria -> Kafka, mocks -> integraciones reales)
es cambiar una línea aquí; los casos de uso y las entidades no se tocan.
"""

from app.adaptadores.entrada.eventos.consumidores import registrar_consumidores
from app.adaptadores.salida.centrales_riesgo.simulada import CentralRiesgoSimulada
from app.adaptadores.salida.data_lake.archivos_jsonl import DataLakeArchivos
from app.adaptadores.salida.eventos.bus_memoria import BusEnMemoria
from app.adaptadores.salida.listas_restrictivas.archivo_json import ListasRestrictivasArchivo
from app.adaptadores.salida.notificaciones.bandeja_bd import NotificadorBandeja
from app.adaptadores.salida.pagos.pasarela_simulada import PasarelaPagosSimulada
from app.adaptadores.salida.persistencia.uow import UnidadDeTrabajoSQL
from app.adaptadores.salida.plataforma.monitor import MonitorPlataformaLocal
from app.adaptadores.salida.plataforma.reloj import RelojSistema
from app.adaptadores.salida.plataforma.respaldos_sqlite import RespaldosSQLite
from app.adaptadores.salida.reportes.csv_archivos import GeneradorReportesCSV
from app.casos_uso.bi.data_lake import RegistrarEventoEnDataLake
from app.casos_uso.bi.tablero import ConsultarTablero, ExportarDataLake, ListarDataLake
from app.casos_uso.canales.administrar import AdministrarCanales
from app.casos_uso.canales.notificaciones import ConsultarNotificaciones, NotificarCliente
from app.casos_uso.captacion.cdt import ConstituirCDT, VencerCDTs
from app.casos_uso.captacion.cuentas import AbrirCuenta, ConsultarMovimientos, ConsultarProductos
from app.casos_uso.clientes.administrar import ActualizarCliente, BuscarClientes, ConsultarCliente
from app.casos_uso.clientes.vincular import VincularCliente
from app.casos_uso.colocacion.cartera import ConsultarCartera, GestionarCobranza
from app.casos_uso.colocacion.creditos import (
    ConsultarCredito,
    DecidirCredito,
    DesembolsarCredito,
    EvaluarCredito,
    ListarCreditos,
    PagarCuota,
    SimularCredito,
    SolicitarCredito,
)
from app.casos_uso.finanzas.contabilidad import ConsultarBalancePrueba, ConsultarLibroDiario
from app.casos_uso.gobierno.administracion import (
    AdministrarUsuarios,
    ConsultarEstadoPlataforma,
    GenerarReporteRegulatorio,
    GestionarRespaldos,
    ListarReportes,
)
from app.casos_uso.gobierno.auditoria import ConsultarAuditoria, VerificarCadenaAuditoria
from app.casos_uso.gobierno.autenticacion import IniciarSesion
from app.casos_uso.operaciones.cierre_diario import ActualizarMora, CausarInteresesAhorro, EjecutarCierreDiario
from app.casos_uso.operaciones.pagos import (
    Consignar,
    PagarPSE,
    Retirar,
    TransferirACH,
    TransferirEntreCuentas,
)
from app.casos_uso.puertos.salida import Reloj
from app.casos_uso.riesgos.alertas import AtenderAlerta, ListarAlertas
from app.casos_uso.riesgos.monitoreo import MonitorearTransaccion
from app.infraestructura.config import Configuracion
from app.infraestructura.db import crear_fabrica_sesiones, crear_motor
from app.infraestructura.seguridad import HasherArgon2, ServicioTokensJWT


class Contenedor:
    def __init__(self, config: Configuracion, reloj: Reloj | None = None):
        self.config = config
        self.motor = crear_motor(config.database_url)
        self.sesiones = crear_fabrica_sesiones(self.motor)
        self.reloj: Reloj = reloj or RelojSistema(config.zona_horaria)
        self.hasher = HasherArgon2()
        self._tokens = ServicioTokensJWT(config.jwt_secreto, config.jwt_minutos)
        # Adaptadores de salida (simulados)
        self.listas = ListasRestrictivasArchivo()
        self.central_riesgo = CentralRiesgoSimulada()
        self.pasarela = PasarelaPagosSimulada()
        self.notificador = NotificadorBandeja(self.sesiones)
        self.data_lake = DataLakeArchivos(config.dir_salidas / "data_lake")
        self.bus = BusEnMemoria()
        self.reportes = GeneradorReportesCSV(config.dir_salidas / "reportes")
        self.respaldos = RespaldosSQLite(self.motor, config.dir_respaldos, config.dir_salidas / "auditoria")
        self.monitor = MonitorPlataformaLocal(
            self.motor,
            {
                "data_lake": config.dir_salidas / "data_lake",
                "reportes": config.dir_salidas / "reportes",
                "respaldos": config.dir_respaldos,
            },
            self.bus.resumen,
        )
        registrar_consumidores(self.bus, self)

    # --- puertos de salida ---
    def uow(self) -> UnidadDeTrabajoSQL:
        return UnidadDeTrabajoSQL(self.sesiones)

    def tokens(self) -> ServicioTokensJWT:
        return self._tokens

    # --- casos de uso: una instancia nueva por petición ---
    def iniciar_sesion(self) -> IniciarSesion:
        return IniciarSesion(self.uow(), self.hasher, self._tokens)

    # Gestión de clientes (UC-001)
    def vincular_cliente(self) -> VincularCliente:
        return VincularCliente(self.uow(), self.listas, self.reloj, self.bus)

    def buscar_clientes(self) -> BuscarClientes:
        return BuscarClientes(self.uow())

    def consultar_cliente(self) -> ConsultarCliente:
        return ConsultarCliente(self.uow())

    def actualizar_cliente(self) -> ActualizarCliente:
        return ActualizarCliente(self.uow(), self.reloj)

    # Captación (UC-002, UC-003, UC-005)
    def abrir_cuenta(self) -> AbrirCuenta:
        return AbrirCuenta(self.uow(), self.reloj, self.bus)

    def consultar_productos(self) -> ConsultarProductos:
        return ConsultarProductos(self.uow())

    def consultar_movimientos(self) -> ConsultarMovimientos:
        return ConsultarMovimientos(self.uow())

    # Operaciones y pagos (UC-010)
    def consignar(self) -> Consignar:
        return Consignar(self.uow(), self.reloj, self.bus)

    def retirar(self) -> Retirar:
        return Retirar(self.uow(), self.reloj, self.bus)

    def transferir_entre_cuentas(self) -> TransferirEntreCuentas:
        return TransferirEntreCuentas(self.uow(), self.reloj, self.bus)

    def transferir_ach(self) -> TransferirACH:
        return TransferirACH(self.uow(), self.reloj, self.bus, self.pasarela)

    def pagar_pse(self) -> PagarPSE:
        return PagarPSE(self.uow(), self.reloj, self.bus, self.pasarela)

    # CDT (UC-004)
    def constituir_cdt(self) -> ConstituirCDT:
        return ConstituirCDT(self.uow(), self.reloj, self.bus)

    # Colocación (UC-006 a UC-009)
    def simular_credito(self) -> SimularCredito:
        return SimularCredito(self.reloj)

    def solicitar_credito(self) -> SolicitarCredito:
        return SolicitarCredito(self.uow(), self.reloj, self.bus)

    def evaluar_credito(self) -> EvaluarCredito:
        return EvaluarCredito(self.uow(), self.central_riesgo, self.reloj, self.bus)

    def decidir_credito(self) -> DecidirCredito:
        return DecidirCredito(self.uow(), self.reloj, self.bus)

    def desembolsar_credito(self) -> DesembolsarCredito:
        return DesembolsarCredito(self.uow(), self.reloj, self.bus)

    def pagar_cuota(self) -> PagarCuota:
        return PagarCuota(self.uow(), self.reloj, self.bus)

    def consultar_credito(self) -> ConsultarCredito:
        return ConsultarCredito(self.uow())

    def listar_creditos(self) -> ListarCreditos:
        return ListarCreditos(self.uow())

    # Batch de cierre diario
    def cierre_diario(self) -> EjecutarCierreDiario:
        return EjecutarCierreDiario(
            CausarInteresesAhorro(self.uow(), self.reloj, self.bus),
            VencerCDTs(self.uow(), self.reloj, self.bus),
            ActualizarMora(self.uow(), self.reloj),
        )

    # Gestión financiera (UC-012)
    def consultar_libro_diario(self) -> ConsultarLibroDiario:
        return ConsultarLibroDiario(self.uow())

    def consultar_balance_prueba(self) -> ConsultarBalancePrueba:
        return ConsultarBalancePrueba(self.uow())

    # Riesgos (UC-013)
    def listar_alertas(self) -> ListarAlertas:
        return ListarAlertas(self.uow())

    def atender_alerta(self) -> AtenderAlerta:
        return AtenderAlerta(self.uow(), self.reloj)

    # Auditoría (UC-019)
    def consultar_auditoria(self) -> ConsultarAuditoria:
        return ConsultarAuditoria(self.uow())

    def verificar_cadena_auditoria(self) -> VerificarCadenaAuditoria:
        return VerificarCadenaAuditoria(self.uow())

    # BI (UC-018)
    def consultar_tablero(self) -> ConsultarTablero:
        return ConsultarTablero(self.uow(), self.reloj)

    def exportar_data_lake(self) -> ExportarDataLake:
        return ExportarDataLake(self.uow(), self.data_lake, self.reloj)

    def listar_data_lake(self) -> ListarDataLake:
        return ListarDataLake(self.data_lake)

    # Cartera y cobranza (UC-011)
    def consultar_cartera(self) -> ConsultarCartera:
        return ConsultarCartera(self.uow())

    def gestionar_cobranza(self) -> GestionarCobranza:
        return GestionarCobranza(self.uow(), self.notificador, self.reloj)

    # Gobierno y seguridad (UC-014 a UC-017) y canales (UC-020)
    def generar_reporte(self) -> GenerarReporteRegulatorio:
        return GenerarReporteRegulatorio(self.uow(), self.reportes, self.reloj)

    def listar_reportes(self) -> ListarReportes:
        return ListarReportes(self.reportes)

    def administrar_usuarios(self) -> AdministrarUsuarios:
        return AdministrarUsuarios(self.uow(), self.hasher, self.reloj)

    def consultar_estado_plataforma(self) -> ConsultarEstadoPlataforma:
        return ConsultarEstadoPlataforma(self.monitor)

    def gestionar_respaldos(self) -> GestionarRespaldos:
        return GestionarRespaldos(self.uow(), self.respaldos, self.reloj)

    def administrar_canales(self) -> AdministrarCanales:
        return AdministrarCanales(self.uow(), self.reloj)

    # Riesgos (UC-013), canales y BI: consumidores de eventos
    def monitorear_transaccion(self) -> MonitorearTransaccion:
        return MonitorearTransaccion(self.uow(), self.reloj, self.bus)

    def notificar_cliente(self) -> NotificarCliente:
        return NotificarCliente(self.uow(), self.notificador, self.reloj)

    def consultar_notificaciones(self) -> ConsultarNotificaciones:
        return ConsultarNotificaciones(self.notificador)

    def registrar_evento_data_lake(self) -> RegistrarEventoEnDataLake:
        return RegistrarEventoEnDataLake(self.data_lake)

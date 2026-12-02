"""UC-001 Registrar y administrar clientes: vinculación con KYC y consulta a listas restrictivas."""

from dataclasses import dataclass

from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import ListasRestrictivas, PublicadorEventos, Reloj, UnidadDeTrabajo
from app.entidades.clientes import (
    CategoriaLista,
    Cliente,
    EstadoExpediente,
    EvaluacionRiesgo,
    ExpedienteKYC,
    TipoCliente,
    TipoRiesgo,
    nivel_sarlaft,
)
from app.entidades.errores import ClienteEnListaRestrictiva, Duplicado
from app.entidades.eventos import AlertaRiesgoGenerada, ClienteVinculado, VinculacionRechazada
from app.entidades.gobierno import Actor, Permiso
from app.entidades.valores import Documento, TipoDocumento


@dataclass(frozen=True)
class ComandoVincularCliente:
    actor: Actor
    tipo_cliente: TipoCliente
    tipo_documento: TipoDocumento
    numero_documento: str
    nombre_razon_social: str
    ciudad: str
    email: str | None = None
    telefono: str | None = None


@dataclass(frozen=True)
class ClienteVinculadoResultado:
    cliente: Cliente
    expediente: ExpedienteKYC


class VincularCliente:
    def __init__(self, uow: UnidadDeTrabajo, listas: ListasRestrictivas, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._listas = listas
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoVincularCliente) -> ClienteVinculadoResultado:
        c.actor.exigir(Permiso.GESTIONAR_CLIENTES)
        documento = Documento(c.tipo_documento, c.numero_documento)
        hoy = self._reloj.hoy()
        cliente = Cliente.nuevo(c.tipo_cliente, documento, c.nombre_razon_social, c.ciudad, hoy, c.email, c.telefono)
        consulta = self._listas.consultar(documento.tipo, documento.numero)
        nivel = nivel_sarlaft(cliente.tipo_cliente, consulta.categoria)
        bloqueado = consulta.categoria == CategoriaLista.BLOQUEO

        with self._uow as uow:
            if uow.clientes.por_documento(documento.numero) is not None:
                raise Duplicado(f"Ya existe un cliente con documento {documento.numero}.")
            if bloqueado:
                cliente.rechazar_kyc()
            else:
                cliente.aprobar_kyc()
            cliente = uow.clientes.agregar(cliente)
            assert cliente.id_cliente is not None
            expediente = uow.expedientes.agregar(
                ExpedienteKYC(
                    id_expediente=None,
                    id_cliente=cliente.id_cliente,
                    nivel_riesgo_sarlaft=nivel,
                    estado=EstadoExpediente.RECHAZADO if bloqueado else EstadoExpediente.VERIFICADO,
                    url_documentos=f"s3://manglar-expedientes/{cliente.id_cliente}/",
                    fecha_verificacion=hoy,
                )
            )
            self._auditor.registrar(
                uow,
                c.actor,
                "Cliente",
                "VINCULAR" if not bloqueado else "RECHAZAR_VINCULO",
                cliente.id_cliente,
                {
                    "documento": f"{documento.tipo} {documento.numero}",
                    "tipo_cliente": cliente.tipo_cliente.value,
                    "estado_kyc": cliente.estado_kyc.value,
                    "nivel_sarlaft": nivel.value,
                    "listas": consulta.categoria.value,
                },
            )
            eventos: list = []
            if bloqueado:
                alerta = uow.evaluaciones.agregar(
                    EvaluacionRiesgo.alerta_de(
                        cliente.id_cliente,
                        TipoRiesgo.AML,
                        self._reloj.ahora(),
                        f"Documento {documento.numero} reportado en lista restrictiva {consulta.lista}. "
                        "Vinculación rechazada.",
                        f"CLI-{cliente.id_cliente}",
                    )
                )
                self._auditor.registrar(uow, c.actor, "EvaluacionRiesgo", "ALERTA_AML", alerta.id_evaluacion)
                eventos = [
                    VinculacionRechazada(self._reloj.ahora(), cliente.id_cliente, "Lista restrictiva"),
                    AlertaRiesgoGenerada(
                        self._reloj.ahora(),
                        cliente.id_cliente,
                        alerta.id_evaluacion or 0,
                        "AML",
                        alerta.descripcion or "",
                    ),
                ]
            else:
                eventos = [
                    ClienteVinculado(
                        self._reloj.ahora(), cliente.id_cliente, cliente.tipo_cliente.value, cliente.ciudad, nivel.value
                    )
                ]
            uow.commit()

        self._publicador.publicar(eventos)
        if bloqueado:
            raise ClienteEnListaRestrictiva(
                f"El documento {documento.numero} aparece en listas restrictivas. Vinculación rechazada; "
                "se generó una alerta AML para el oficial de riesgos."
            )
        return ClienteVinculadoResultado(cliente, expediente)

"""Clientes (CRM): Cliente, ExpedienteKYC y EvaluacionRiesgo. Figura 2 – Capa entidades."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from app.entidades import parametros
from app.entidades.errores import ClienteSinKYC, DatoInvalido
from app.entidades.valores import Documento, TipoDocumento


class TipoCliente(StrEnum):
    PN = "PN"  # persona natural
    PJ = "PJ"  # persona jurídica (empresa)


class EstadoKYC(StrEnum):
    PENDIENTE = "PENDIENTE"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"


class NivelSarlaft(StrEnum):
    BAJO = "BAJO"
    MEDIO = "MEDIO"
    ALTO = "ALTO"


class EstadoExpediente(StrEnum):
    VERIFICADO = "VERIFICADO"
    RECHAZADO = "RECHAZADO"


class TipoRiesgo(StrEnum):
    CREDITICIO = "CREDITICIO"
    FRAUDE = "FRAUDE"
    AML = "AML"
    OPERACIONAL = "OPERACIONAL"


class EstadoAlerta(StrEnum):
    ABIERTA = "ABIERTA"
    ATENDIDA = "ATENDIDA"


class CategoriaLista(StrEnum):
    """Resultado de la consulta a listas restrictivas (UIAF / SARLAFT)."""

    LIMPIO = "LIMPIO"
    PEP = "PEP"  # persona expuesta políticamente: se vincula con riesgo ALTO
    BLOQUEO = "BLOQUEO"  # lista restrictiva: no se vincula


@dataclass
class Cliente:
    id_cliente: int | None
    tipo_cliente: TipoCliente
    tipo_documento: TipoDocumento
    numero_documento: str
    nombre_razon_social: str
    ciudad: str
    estado_kyc: EstadoKYC
    fecha_vinculacion: date
    email: str | None = None
    telefono: str | None = None

    @classmethod
    def nuevo(
        cls,
        tipo_cliente: TipoCliente,
        documento: Documento,
        nombre_razon_social: str,
        ciudad: str,
        fecha: date,
        email: str | None = None,
        telefono: str | None = None,
    ) -> "Cliente":
        if tipo_cliente == TipoCliente.PJ and documento.tipo != TipoDocumento.NIT:
            raise DatoInvalido("Una persona jurídica se identifica con NIT.")
        if tipo_cliente == TipoCliente.PN and documento.tipo == TipoDocumento.NIT:
            raise DatoInvalido("Una persona natural no se identifica con NIT.")
        nombre = " ".join(nombre_razon_social.split())
        if len(nombre) < 3:
            raise DatoInvalido("El nombre o razón social es obligatorio.")
        cliente = cls(
            id_cliente=None,
            tipo_cliente=tipo_cliente,
            tipo_documento=documento.tipo,
            numero_documento=documento.numero,
            nombre_razon_social=nombre[:150],
            ciudad=ciudad,
            estado_kyc=EstadoKYC.PENDIENTE,
            fecha_vinculacion=fecha,
        )
        cliente.actualizar_contacto(email, telefono, ciudad)
        return cliente

    def actualizar_contacto(self, email: str | None, telefono: str | None, ciudad: str | None) -> None:
        if email is not None:
            email = email.strip().lower() or None
            if email and ("@" not in email or "." not in email.split("@")[-1]):
                raise DatoInvalido("El correo electrónico no es válido.")
            self.email = email
        if telefono is not None:
            self.telefono = telefono.strip() or None
        if ciudad is not None:
            if ciudad not in parametros.CIUDADES:
                raise DatoInvalido(f"Ciudad no atendida. Opciones: {', '.join(parametros.CIUDADES)}.")
            self.ciudad = ciudad

    def aprobar_kyc(self) -> None:
        self.estado_kyc = EstadoKYC.APROBADO

    def rechazar_kyc(self) -> None:
        self.estado_kyc = EstadoKYC.RECHAZADO

    def exigir_kyc_aprobado(self) -> None:
        """No se abren productos si estado_kyc != APROBADO."""
        if self.estado_kyc != EstadoKYC.APROBADO:
            raise ClienteSinKYC(
                f"El cliente {self.numero_documento} tiene KYC {self.estado_kyc}; no se le pueden abrir productos."
            )


def nivel_sarlaft(tipo_cliente: TipoCliente, categoria: CategoriaLista) -> NivelSarlaft:
    """Nivel de riesgo SARLAFT inicial (regla simplificada e ilustrativa)."""
    if categoria != CategoriaLista.LIMPIO:
        return NivelSarlaft.ALTO
    return NivelSarlaft.MEDIO if tipo_cliente == TipoCliente.PJ else NivelSarlaft.BAJO


@dataclass
class ExpedienteKYC:
    id_expediente: int | None
    id_cliente: int
    nivel_riesgo_sarlaft: NivelSarlaft
    estado: EstadoExpediente
    url_documentos: str | None = None
    fecha_verificacion: date | None = None


@dataclass
class EvaluacionRiesgo:
    id_evaluacion: int | None
    id_cliente: int
    tipo_riesgo: TipoRiesgo
    fecha: datetime
    puntaje: Decimal | None = None
    alerta: bool = False
    # Extensiones al modelo EA: para que la bandeja de alertas sea útil.
    descripcion: str | None = None
    referencia: str | None = None
    estado_alerta: EstadoAlerta | None = None

    @classmethod
    def alerta_de(
        cls, id_cliente: int, tipo: TipoRiesgo, fecha: datetime, descripcion: str, referencia: str | None
    ) -> "EvaluacionRiesgo":
        return cls(
            id_evaluacion=None,
            id_cliente=id_cliente,
            tipo_riesgo=tipo,
            fecha=fecha,
            puntaje=None,
            alerta=True,
            descripcion=descripcion[:255],
            referencia=referencia,
            estado_alerta=EstadoAlerta.ABIERTA,
        )

    def atender(self) -> None:
        if not self.alerta:
            raise DatoInvalido("La evaluación no es una alerta.")
        self.estado_alerta = EstadoAlerta.ATENDIDA

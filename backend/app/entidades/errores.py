"""Errores de dominio. El adaptador REST los traduce a HTTP 4xx en un único manejador."""


class ErrorDominio(Exception):
    codigo = "ERROR_DOMINIO"

    def __init__(self, mensaje: str):
        super().__init__(mensaje)
        self.mensaje = mensaje


class NoEncontrado(ErrorDominio):
    codigo = "NO_ENCONTRADO"


class DatoInvalido(ErrorDominio):
    codigo = "DATO_INVALIDO"


class Duplicado(ErrorDominio):
    codigo = "DUPLICADO"


class CredencialesInvalidas(ErrorDominio):
    codigo = "CREDENCIALES_INVALIDAS"


class AccesoDenegado(ErrorDominio):
    codigo = "ACCESO_DENEGADO"


class ClienteSinKYC(ErrorDominio):
    codigo = "CLIENTE_SIN_KYC"


class ClienteEnListaRestrictiva(ErrorDominio):
    codigo = "CLIENTE_EN_LISTA_RESTRICTIVA"


class CuentaInactiva(ErrorDominio):
    codigo = "CUENTA_INACTIVA"


class SaldoInsuficiente(ErrorDominio):
    codigo = "SALDO_INSUFICIENTE"


class CanalDeshabilitado(ErrorDominio):
    codigo = "CANAL_DESHABILITADO"


class OperacionRechazada(ErrorDominio):
    """La pasarela externa (ACH, PSE) rechazó la operación."""

    codigo = "OPERACION_RECHAZADA"


class TransicionInvalida(ErrorDominio):
    codigo = "TRANSICION_INVALIDA"


class ExcedeAtribucion(ErrorDominio):
    codigo = "EXCEDE_ATRIBUCION"


class ProductoNoCancelable(ErrorDominio):
    codigo = "PRODUCTO_NO_CANCELABLE"


class PartidaDobleDescuadrada(ErrorDominio):
    codigo = "PARTIDA_DOBLE_DESCUADRADA"

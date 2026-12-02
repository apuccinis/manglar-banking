// Tipos de las respuestas de la API (presenters del backend). El dinero llega como texto decimal.

export type Cliente = {
  id_cliente: number
  tipo_cliente: 'PN' | 'PJ'
  tipo_documento: string
  numero_documento: string
  nombre_razon_social: string
  email: string | null
  telefono: string | null
  ciudad: string
  estado_kyc: string
  fecha_vinculacion: string
}

export type Expediente = {
  id_expediente: number
  nivel_riesgo_sarlaft: string
  estado: string
  url_documentos: string | null
  fecha_verificacion: string | null
}

export type Evaluacion = {
  id_evaluacion: number
  id_cliente: number
  tipo_riesgo: string
  puntaje: string | null
  alerta: boolean
  fecha: string
  descripcion: string | null
  referencia: string | null
  estado_alerta: string | null
}

export type Cuenta = {
  id_cuenta: number
  id_cliente: number
  numero_cuenta: string
  tipo: 'AHORRO' | 'CORRIENTE'
  saldo_disponible: string
  cupo_sobregiro: string
  disponible_para_retiro: string
  estado: string
  fecha_apertura: string
}

export type CDT = {
  id_cdt: number
  id_cliente: number
  monto: string
  tasa_ea: string
  plazo_dias: number
  fecha_constitucion: string
  fecha_vencimiento: string
  renovacion_automatica: boolean
  estado: string
  interes_estimado: string
  id_cuenta_fondeo: number | null
}

export type Credito = {
  id_credito: number
  id_cliente: number
  linea: string
  monto: string
  tasa_ea: string
  plazo_meses: number
  saldo_capital: string
  dias_mora: number
  rango_mora: string
  estado: string
  id_cuenta_desembolso: number | null
}

export type Transaccion = {
  id_transaccion: number
  id_cuenta: number
  tipo: string
  sentido: 'DEBITO' | 'CREDITO' | 'NEUTRO'
  canal: string
  valor: string
  fecha_hora: string
  referencia: string | null
  estado: string
}

export type Posicion = { cliente: Cliente; saldo_total_cuentas: string; cuentas: Cuenta[]; cdts: CDT[]; creditos: Credito[] }
export type Ficha = { cliente: Cliente; expedientes: Expediente[]; evaluaciones: Evaluacion[] }
export type Extracto = { cuenta: Cuenta; titular: Cliente; total: number; movimientos: Transaccion[] }
export type Operacion = { referencia: string; saldo_resultante: string; autorizacion: string | null; transacciones: Transaccion[] }
export type Notificacion = { id_cliente: number | null; canal: string; destinatario: string; asunto: string; mensaje: string; fecha_hora: string }
export type Pagina<T> = { total: number; elementos: T[] }

export type Cuota = { id_cuota: number; numero: number; fecha_vencimiento: string; capital: string; interes: string; valor: string; estado: string }
export type Linea = { linea: string; tasa_ea: string; plazo_min: number; plazo_max: number; monto_min: string; monto_max: string }
export type Simulacion = { linea: string; monto: string; tasa_ea: string; plazo_meses: number; cuota: string; total_intereses: string; tabla: Cuota[] }
export type DetalleCredito = { credito: Credito; cliente: Cliente; cuota_mensual: string; cuotas: Cuota[]; evaluaciones: Evaluacion[] }
export type ItemBandeja = { credito: Credito; cliente: Cliente }
export type TasaCDT = { plazo_desde_dias: number; tasa_ea: string }

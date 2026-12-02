// Cliente HTTP del backend. El token viaja como Bearer; los errores de dominio llegan como {codigo, mensaje}.

export class ErrorApi extends Error {
  codigo: string
  estado: number

  constructor(estado: number, codigo: string, mensaje: string) {
    super(mensaje)
    this.estado = estado
    this.codigo = codigo
  }
}

let tokenActual: string | null = null
let alExpirar: (() => void) | null = null

export function fijarToken(token: string | null) {
  tokenActual = token
}

export function alExpirarSesion(fn: () => void) {
  alExpirar = fn
}

async function pedir<T>(metodo: string, ruta: string, cuerpo?: unknown): Promise<T> {
  const cabeceras: Record<string, string> = {}
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json'
  if (tokenActual) cabeceras.Authorization = `Bearer ${tokenActual}`
  const r = await fetch(ruta, {
    method: metodo,
    headers: cabeceras,
    body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
  })
  if (r.status === 204) return undefined as T
  const datos = await r.json().catch(() => null)
  if (!r.ok) {
    if (r.status === 401 && tokenActual && alExpirar) alExpirar()
    throw new ErrorApi(r.status, datos?.codigo ?? 'ERROR', datos?.mensaje ?? `Error ${r.status}`)
  }
  return datos as T
}

export const api = {
  get: <T>(ruta: string) => pedir<T>('GET', ruta),
  post: <T>(ruta: string, cuerpo?: unknown) => pedir<T>('POST', ruta, cuerpo ?? {}),
  patch: <T>(ruta: string, cuerpo?: unknown) => pedir<T>('PATCH', ruta, cuerpo ?? {}),
}

export function conParametros(ruta: string, params: Record<string, string | number | undefined | null>) {
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== '') q.set(k, String(v))
  const s = q.toString()
  return s ? `${ruta}?${s}` : ruta
}

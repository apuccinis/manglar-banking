import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from 'react'
import { ErrorApi } from '../api/cliente'
import { texto } from './formato'

export function Titulo({ children, sub, acciones }: { children: ReactNode; sub?: ReactNode; acciones?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-manglar-950">{children}</h1>
        {sub && <p className="mt-1 text-sm text-manglar-800/70">{sub}</p>}
      </div>
      {acciones && <div className="flex gap-2">{acciones}</div>}
    </div>
  )
}

export function Tarjeta({ titulo, children, acciones, className = '' }: { titulo?: ReactNode; children: ReactNode; acciones?: ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-arena-200 bg-white shadow-[0_1px_0_rgba(15,61,54,0.04)] ${className}`}>
      {(titulo || acciones) && (
        <header className="flex items-center justify-between gap-2 border-b border-arena-100 px-5 py-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-manglar-800">{titulo}</h2>
          {acciones}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  )
}

type Variante = 'primario' | 'secundario' | 'peligro' | 'fantasma'
const VARIANTES: Record<Variante, string> = {
  primario: 'bg-manglar-800 text-white hover:bg-manglar-700 disabled:bg-manglar-800/40',
  secundario: 'border border-manglar-700/30 bg-white text-manglar-900 hover:bg-manglar-50',
  peligro: 'bg-red-700 text-white hover:bg-red-600',
  fantasma: 'text-manglar-800 hover:bg-manglar-50',
}

export function Boton({ variante = 'primario', className = '', ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante }) {
  return (
    <button
      {...p}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition disabled:cursor-not-allowed ${VARIANTES[variante]} ${className}`}
    />
  )
}

export function Campo({ etiqueta, children, ayuda }: { etiqueta: string; children: ReactNode; ayuda?: string }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium uppercase tracking-wide text-manglar-800/80">{etiqueta}</span>
      {children}
      {ayuda && <span className="mt-1 block text-xs text-manglar-800/60">{ayuda}</span>}
    </label>
  )
}

const estiloEntrada =
  'w-full rounded-lg border border-arena-200 bg-white px-3 py-2 text-sm outline-none transition focus:border-manglar-600 focus:ring-2 focus:ring-manglar-300/40'

export function Entrada(p: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...p} className={`${estiloEntrada} ${p.className ?? ''}`} />
}

export function Selector({ opciones, ...p }: SelectHTMLAttributes<HTMLSelectElement> & { opciones: (string | [string, string])[] }) {
  return (
    <select {...p} className={`${estiloEntrada} ${p.className ?? ''}`}>
      {opciones.map((o) => {
        const [v, t] = Array.isArray(o) ? o : [o, texto(o)]
        return (
          <option key={v} value={v}>
            {t}
          </option>
        )
      })}
    </select>
  )
}

export function Aviso({ error, exito }: { error?: unknown; exito?: ReactNode }) {
  if (error) {
    const e = error as Error
    const codigo = error instanceof ErrorApi ? error.codigo : null
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
        {codigo && <span className="mr-2 font-mono text-xs font-semibold">{codigo}</span>}
        {e.message}
      </div>
    )
  }
  if (exito) return <div className="rounded-lg border border-manglar-300 bg-manglar-50 px-4 py-3 text-sm text-manglar-900">{exito}</div>
  return null
}

const COLORES_ESTADO: Record<string, string> = {
  ACTIVA: 'bg-manglar-100 text-manglar-900',
  APROBADO: 'bg-manglar-100 text-manglar-900',
  AL_DIA: 'bg-manglar-100 text-manglar-900',
  PAGADA: 'bg-manglar-100 text-manglar-900',
  PAGADO: 'bg-manglar-100 text-manglar-900',
  APLICADA: 'bg-manglar-100 text-manglar-900',
  VIGENTE: 'bg-manglar-100 text-manglar-900',
  DESEMBOLSADO: 'bg-sky-100 text-sky-900',
  SOLICITADO: 'bg-arena-100 text-arena-400',
  EN_EVALUACION: 'bg-amber-100 text-amber-900',
  PENDIENTE: 'bg-amber-100 text-amber-900',
  EN_MORA: 'bg-red-100 text-red-800',
  VENCIDA: 'bg-red-100 text-red-800',
  RECHAZADO: 'bg-red-100 text-red-800',
  RECHAZADA: 'bg-red-100 text-red-800',
  BLOQUEADA: 'bg-red-100 text-red-800',
  INACTIVA: 'bg-stone-200 text-stone-700',
  ALTO: 'bg-red-100 text-red-800',
  MEDIO: 'bg-amber-100 text-amber-900',
  BAJO: 'bg-manglar-100 text-manglar-900',
}

export function Estado({ valor }: { valor: string | null | undefined }) {
  if (!valor) return <span>—</span>
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${COLORES_ESTADO[valor] ?? 'bg-stone-100 text-stone-700'}`}>
      {texto(valor)}
    </span>
  )
}

export type Columna<T> = { titulo: string; celda: (fila: T) => ReactNode; derecha?: boolean }

export function Tabla<T>({ columnas, filas, vacio = 'Sin registros.', clave, alClic }: { columnas: Columna<T>[]; filas: T[] | undefined; vacio?: string; clave: (f: T) => string | number; alClic?: (f: T) => void }) {
  if (!filas) return <Cargando />
  if (filas.length === 0) return <p className="py-6 text-center text-sm text-manglar-800/60">{vacio}</p>
  return (
    <div className="-mx-5 overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-arena-100 text-left text-xs uppercase tracking-wide text-manglar-800/60">
            {columnas.map((c) => (
              <th key={c.titulo} className={`px-5 py-2 font-medium ${c.derecha ? 'text-right' : ''}`}>
                {c.titulo}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((f) => (
            <tr
              key={clave(f)}
              onClick={alClic ? () => alClic(f) : undefined}
              className={`border-b border-arena-100/70 last:border-0 ${alClic ? 'cursor-pointer hover:bg-manglar-50/60' : ''}`}
            >
              {columnas.map((c) => (
                <td key={c.titulo} className={`px-5 py-2.5 ${c.derecha ? 'text-right' : ''}`}>
                  {c.celda(f)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Cargando() {
  return <p className="py-6 text-center text-sm text-manglar-800/60">Cargando…</p>
}

export function Cifra({ etiqueta, valor, nota }: { etiqueta: string; valor: ReactNode; nota?: ReactNode }) {
  return (
    <div className="rounded-xl border border-arena-200 bg-white px-5 py-4">
      <div className="text-xs font-medium uppercase tracking-wide text-manglar-800/60">{etiqueta}</div>
      <div className="cifra mt-1 text-2xl font-medium text-manglar-950">{valor}</div>
      {nota && <div className="mt-1 text-xs text-manglar-800/60">{nota}</div>}
    </div>
  )
}

import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from 'react'
import { ErrorApi } from '../api/cliente'
import { texto } from './formato'

export function Titulo({ children, sub, acciones }: { children: ReactNode; sub?: ReactNode; acciones?: ReactNode }) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-x-6 gap-y-3 border-b border-bruma-200 pb-5">
      <div className="min-w-0">
        <h1 className="font-display text-[1.875rem] leading-[1.15] font-semibold tracking-[-0.01em] text-manglar-950">{children}</h1>
        {sub && <p className="mt-1.5 max-w-[72ch] text-[0.9375rem] text-tenue">{sub}</p>}
      </div>
      {acciones && <div className="flex flex-wrap gap-2">{acciones}</div>}
    </div>
  )
}

export function Tarjeta({ titulo, children, acciones, className = '' }: { titulo?: ReactNode; children: ReactNode; acciones?: ReactNode; className?: string }) {
  return (
    <section className={`rounded-[10px] border border-bruma-200 bg-white ${className}`}>
      {(titulo || acciones) && (
        <header className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-bruma-100 px-5 py-3.5">
          <h2 className="text-[0.9375rem] font-semibold text-tinta">{titulo}</h2>
          {acciones}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  )
}

type Variante = 'primario' | 'secundario' | 'peligro' | 'fantasma'
const VARIANTES: Record<Variante, string> = {
  primario: 'bg-manglar-700 text-white hover:bg-manglar-800 active:bg-manglar-900 disabled:bg-bruma-200 disabled:text-tenue',
  secundario: 'border border-bruma-300 bg-white text-tinta hover:border-manglar-500 hover:bg-manglar-50 disabled:border-bruma-200 disabled:bg-bruma-50 disabled:text-bruma-400',
  peligro: 'border border-red-300 bg-white text-red-800 hover:border-red-500 hover:bg-red-50 disabled:opacity-50',
  fantasma: 'text-manglar-700 hover:bg-manglar-50 hover:text-manglar-900 disabled:text-bruma-400',
}

/** Los botones de las filas de una tabla llegan con `text-xs`: se dibujan compactos. */
function tamanoBoton(className: string) {
  const compacto = /\btext-xs\b/.test(className)
  const resto = compacto ? className.replace(/\b(px|py)-\S+|\btext-xs\b/g, '') : className
  return { base: compacto ? 'h-7 px-2.5 text-[0.8125rem]' : 'h-9 px-4 text-sm', resto }
}

export function Boton({ variante = 'primario', className = '', ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante }) {
  const { base, resto } = tamanoBoton(className)
  return (
    <button
      {...p}
      className={`inline-flex shrink-0 items-center justify-center gap-2 rounded-md font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed ${base} ${VARIANTES[variante]} ${resto}`}
    />
  )
}

export function Campo({ etiqueta, children, ayuda }: { etiqueta: string; children: ReactNode; ayuda?: string }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-[0.8125rem] font-medium text-tinta/80">{etiqueta}</span>
      {children}
      {ayuda && <span className="mt-1.5 block text-xs text-tenue">{ayuda}</span>}
    </label>
  )
}

const estiloEntrada =
  'w-full rounded-md border border-bruma-300 bg-white px-3 text-sm text-tinta transition-colors outline-none placeholder:text-bruma-400 hover:border-bruma-400 focus:border-agua-600 focus:ring-3 focus:ring-agua-100 disabled:bg-bruma-50 disabled:text-tenue'

function alto(className: string | undefined) {
  return /\btext-xs\b/.test(className ?? '') ? 'h-8' : 'h-9'
}

export function Entrada(p: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...p} className={`${estiloEntrada} ${alto(p.className)} ${p.className ?? ''}`} />
}

export function Selector({ opciones, ...p }: SelectHTMLAttributes<HTMLSelectElement> & { opciones: (string | [string, string])[] }) {
  return (
    <select {...p} className={`selector ${estiloEntrada} ${alto(p.className)} pr-8 ${p.className ?? ''}`}>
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
      <div className="flex gap-3 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900" role="alert">
        <Icono tipo="error" />
        <div className="min-w-0">
          {codigo && <div className="mb-0.5 font-mono text-[0.75rem] font-semibold text-red-700">{codigo}</div>}
          {e.message}
        </div>
      </div>
    )
  }
  if (exito)
    return (
      <div className="flex gap-3 rounded-md border border-manglar-300 bg-manglar-50 px-4 py-3 text-sm text-manglar-950" role="status">
        <Icono tipo="ok" />
        <div className="min-w-0">{exito}</div>
      </div>
    )
  return null
}

/** Marca de resultado: círculo con visto bueno o con equis. Sustituye los caracteres ✓ y ✗. */
export function Icono({ tipo, className = '' }: { tipo: 'ok' | 'error'; className?: string }) {
  const color = tipo === 'ok' ? 'text-manglar-600' : 'text-red-600'
  return (
    <svg viewBox="0 0 20 20" className={`mt-px h-[1.125rem] w-[1.125rem] shrink-0 ${color} ${className}`} fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="10" cy="10" r="8.25" />
      {tipo === 'ok' ? <path d="m6.4 10.3 2.4 2.4 4.8-5.2" strokeLinecap="round" strokeLinejoin="round" /> : <path d="m7.2 7.2 5.6 5.6m0-5.6-5.6 5.6" strokeLinecap="round" />}
    </svg>
  )
}

type Tono = 'bien' | 'info' | 'atencion' | 'riesgo' | 'neutro'
const TONO_ESTADO: Record<string, Tono> = {
  ACTIVA: 'bien',
  APROBADO: 'bien',
  AL_DIA: 'bien',
  PAGADA: 'bien',
  PAGADO: 'bien',
  APLICADA: 'bien',
  VIGENTE: 'bien',
  BAJO: 'bien',
  DESEMBOLSADO: 'info',
  SOLICITADO: 'neutro',
  INACTIVA: 'neutro',
  EN_EVALUACION: 'atencion',
  PENDIENTE: 'atencion',
  MEDIO: 'atencion',
  EN_MORA: 'riesgo',
  VENCIDA: 'riesgo',
  RECHAZADO: 'riesgo',
  RECHAZADA: 'riesgo',
  BLOQUEADA: 'riesgo',
  ALTO: 'riesgo',
}
const ESTILO_TONO: Record<Tono, { punto: string; texto: string }> = {
  bien: { punto: 'bg-manglar-500', texto: 'text-manglar-900' },
  info: { punto: 'bg-agua-600', texto: 'text-tinta' },
  atencion: { punto: 'bg-amber-500', texto: 'text-amber-900' },
  riesgo: { punto: 'bg-red-600', texto: 'text-red-800' },
  neutro: { punto: 'bg-bruma-400', texto: 'text-tenue' },
}

export function Estado({ valor }: { valor: string | null | undefined }) {
  if (!valor) return <span className="text-tenue">—</span>
  const e = ESTILO_TONO[TONO_ESTADO[valor] ?? 'neutro']
  return (
    <span className={`inline-flex items-center gap-1.5 align-middle font-sans text-[0.8125rem] leading-none font-medium tracking-normal whitespace-nowrap ${e.texto}`}>
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${e.punto}`} aria-hidden="true" />
      {texto(valor)}
    </span>
  )
}

export type Columna<T> = { titulo: string; celda: (fila: T) => ReactNode; derecha?: boolean }

export function Tabla<T>({ columnas, filas, vacio = 'Sin registros.', clave, alClic }: { columnas: Columna<T>[]; filas: T[] | undefined; vacio?: string; clave: (f: T) => string | number; alClic?: (f: T) => void }) {
  if (!filas) return <Cargando />
  if (filas.length === 0) return <p className="py-8 text-center text-sm text-tenue">{vacio}</p>
  return (
    <div className="-mx-5 overflow-x-auto">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-bruma-200 text-left">
            {columnas.map((c) => (
              <th key={c.titulo} scope="col" className={`px-5 pt-0.5 pb-2.5 text-[0.75rem] font-medium whitespace-nowrap text-tenue ${c.derecha ? 'text-right' : ''}`}>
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
              className={`border-b border-bruma-100 last:border-0 ${alClic ? 'cursor-pointer transition-colors hover:bg-manglar-50/70' : ''}`}
            >
              {columnas.map((c) => (
                <td key={c.titulo} className={`px-5 py-2.5 align-middle ${c.derecha ? 'text-right tabular-nums' : ''}`}>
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
  return (
    <div className="space-y-2.5 py-6" role="status" aria-label="Cargando">
      <div className="h-3 w-2/5 animate-pulse rounded bg-bruma-100" />
      <div className="h-3 w-4/5 animate-pulse rounded bg-bruma-100" />
      <div className="h-3 w-3/5 animate-pulse rounded bg-bruma-100" />
    </div>
  )
}

export function Cifra({ etiqueta, valor, nota }: { etiqueta: string; valor: ReactNode; nota?: ReactNode }) {
  return (
    <div className="rounded-[10px] border border-bruma-200 bg-white px-5 pt-4 pb-4">
      <div className="text-[0.8125rem] text-tenue">{etiqueta}</div>
      {/* El tamaño de la cifra se ajusta al ancho de la tarjeta para que los montos largos no se partan. */}
      <div className="@container">
        <div className="cifra mt-1.5 leading-[1.1] font-semibold whitespace-nowrap text-manglar-950" style={{ fontSize: 'clamp(1.125rem, 10.5cqi, 1.75rem)' }}>
          {valor}
        </div>
      </div>
      {nota && <div className="mt-1.5 text-xs text-tenue">{nota}</div>}
    </div>
  )
}

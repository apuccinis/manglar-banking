import { useMutation, useQuery } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../../api/cliente'
import { Aviso, Boton, Cargando, Cifra, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fecha, porcentaje, texto } from '../../ui/formato'

type Tablero = {
  fecha: string
  clientes_por_ciudad: Record<string, number>
  clientes_por_tipo: Record<string, number>
  depositos_ahorro: string
  depositos_corriente: string
  cdt: string
  cartera_bruta: string
  cartera_en_mora: string
  indicador_mora: string
  ingresos_intereses: string
  gastos_intereses: string
  creditos_por_estado: Record<string, number>
  cartera_por_rangos: { rango: string; creditos: number; saldo_capital: string }[]
  movimientos_por_dia: { dia: string; cantidad: number; creditos: string; debitos: string }[]
  alertas_abiertas: Record<string, number>
}

// Paleta validada (dataviz/validate_palette.js): entradas y salidas; una sola serie usa el verde de marca.
const ENTRADAS = '#1baf7a'
const SALIDAS = '#eb6834'
const SERIE_UNICA = '#237361'
const TINTA_SECUNDARIA = '#5b6b65'
const REJILLA = '#e3e8e5'

const millones = (v: number) => `${(v / 1_000_000).toLocaleString('es-CO', { maximumFractionDigits: 0 })} M`

function Consejo({ active, payload, label, formato }: { active?: boolean; payload?: { name: string; value: number; color: string }[]; label?: string; formato: (v: number) => string }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-md border border-bruma-200 bg-white px-3 py-2 text-xs shadow-[0_4px_16px_-6px_rgba(21,33,29,0.18)]">
      <div className="mb-1 font-medium text-tinta">{label}</div>
      {payload.map((p) => (
        <div key={p.name} className="flex items-center gap-2 text-manglar-950">
          <span className="inline-block h-2 w-2 rounded-full" style={{ background: p.color }} />
          {p.name}: <span className="cifra">{formato(p.value)}</span>
        </div>
      ))}
    </div>
  )
}

export function TableroBI() {
  const q = useQuery({ queryKey: ['tablero'], queryFn: () => api.get<Tablero>('/api/v1/bi/tablero?dias=30') })
  const exportar = useMutation({ mutationFn: () => api.post<{ archivos: string[]; registros: number }>('/api/v1/bi/exportaciones') })
  const t = q.data
  if (q.error) return <Aviso error={q.error} />
  if (!t) return <Cargando />

  const movimientos = t.movimientos_por_dia.map((d) => ({ dia: fecha(d.dia).slice(0, 5), Entradas: Number(d.creditos), Salidas: Number(d.debitos), cantidad: d.cantidad }))
  const ciudades = Object.entries(t.clientes_por_ciudad).map(([ciudad, n]) => ({ ciudad, Clientes: n }))
  const cartera = t.cartera_por_rangos.map((f) => ({ rango: f.rango, Saldo: Number(f.saldo_capital), creditos: f.creditos }))

  return (
    <>
      <Titulo
        sub={`Corte al ${fecha(t.fecha)} · captación, colocación y riesgo (UC-018)`}
        acciones={<Boton variante="secundario" onClick={() => exportar.mutate()} disabled={exportar.isPending}>Exportar al data lake</Boton>}
      >
        Tablero de indicadores
      </Titulo>
      <div className="mb-4">
        <Aviso error={exportar.error} exito={exportar.data && `Exportados ${exportar.data.registros} registros: ${exportar.data.archivos.join(', ')} (salidas/data_lake, simula S3).`} />
      </div>
      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Cifra etiqueta="Depósitos de ahorro" valor={cop(t.depositos_ahorro)} />
        <Cifra etiqueta="Cuentas corrientes" valor={cop(t.depositos_corriente)} />
        <Cifra etiqueta="CDT" valor={cop(t.cdt)} />
        <Cifra etiqueta="Cartera bruta" valor={cop(t.cartera_bruta)} />
        <Cifra etiqueta="Indicador de mora" valor={porcentaje(t.indicador_mora)} nota={`${cop(t.cartera_en_mora)} en mora`} />
        <Cifra etiqueta="Ingresos por intereses" valor={cop(t.ingresos_intereses)} />
        <Cifra etiqueta="Gastos por intereses" valor={cop(t.gastos_intereses)} />
        <Cifra etiqueta="Alertas abiertas" valor={Object.values(t.alertas_abiertas).reduce((a, b) => a + b, 0)} nota={Object.entries(t.alertas_abiertas).filter(([, n]) => n).map(([k, n]) => `${texto(k)} ${n}`).join(' · ') || 'Sin alertas'} />
      </div>

      <Tarjeta titulo="Entradas y salidas de dinero por día (últimos 30 días)" className="mb-6">
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={movimientos} margin={{ top: 8, right: 16, left: 8, bottom: 0 }}>
              <CartesianGrid stroke={REJILLA} vertical={false} />
              <XAxis dataKey="dia" tick={{ fontSize: 11, fill: TINTA_SECUNDARIA }} tickLine={false} axisLine={{ stroke: REJILLA }} minTickGap={16} />
              <YAxis tickFormatter={millones} tick={{ fontSize: 11, fill: TINTA_SECUNDARIA }} tickLine={false} axisLine={false} width={56} />
              <Tooltip content={<Consejo formato={(v) => cop(v.toFixed(2))} />} cursor={{ stroke: TINTA_SECUNDARIA, strokeDasharray: '3 3' }} />
              <Legend iconType="plainline" wrapperStyle={{ fontSize: 12, color: TINTA_SECUNDARIA }} />
              <Line type="monotone" dataKey="Entradas" stroke={ENTRADAS} strokeWidth={2} dot={false} activeDot={{ r: 5, stroke: '#fff', strokeWidth: 2 }} />
              <Line type="monotone" dataKey="Salidas" stroke={SALIDAS} strokeWidth={2} dot={false} activeDot={{ r: 5, stroke: '#fff', strokeWidth: 2 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer font-medium text-manglar-700">Ver como tabla</summary>
          <div className="mt-2 max-h-64 overflow-y-auto">
            <Tabla
              filas={t.movimientos_por_dia}
              clave={(d) => d.dia}
              columnas={[
                { titulo: 'Día', celda: (d) => fecha(d.dia) },
                { titulo: 'Operaciones', celda: (d) => d.cantidad, derecha: true },
                { titulo: 'Entradas', celda: (d) => <span className="cifra">{cop(d.creditos)}</span>, derecha: true },
                { titulo: 'Salidas', celda: (d) => <span className="cifra">{cop(d.debitos)}</span>, derecha: true },
              ]}
            />
          </div>
        </details>
      </Tarjeta>

      <div className="grid gap-6 lg:grid-cols-2">
        <Tarjeta titulo="Cartera vigente por rango de mora (UC-011)">
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cartera} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
                <CartesianGrid stroke={REJILLA} vertical={false} />
                <XAxis dataKey="rango" tick={{ fontSize: 11, fill: TINTA_SECUNDARIA }} tickLine={false} axisLine={{ stroke: REJILLA }} />
                <YAxis tickFormatter={millones} tick={{ fontSize: 11, fill: TINTA_SECUNDARIA }} tickLine={false} axisLine={false} width={56} />
                <Tooltip content={<Consejo formato={(v) => cop(v.toFixed(2))} />} cursor={{ fill: 'rgba(35,115,97,0.06)' }} />
                <Bar dataKey="Saldo" fill={SERIE_UNICA} radius={[4, 4, 0, 0]} maxBarSize={48} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <Tabla
            filas={t.cartera_por_rangos}
            clave={(f) => f.rango}
            columnas={[
              { titulo: 'Rango', celda: (f) => f.rango },
              { titulo: 'Créditos', celda: (f) => f.creditos, derecha: true },
              { titulo: 'Saldo de capital', celda: (f) => <span className="cifra">{cop(f.saldo_capital)}</span>, derecha: true },
            ]}
          />
        </Tarjeta>
        <Tarjeta titulo="Clientes por ciudad">
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={ciudades} layout="vertical" margin={{ top: 4, right: 24, left: 8, bottom: 0 }}>
                <CartesianGrid stroke={REJILLA} horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: TINTA_SECUNDARIA }} tickLine={false} axisLine={false} />
                <YAxis type="category" dataKey="ciudad" tick={{ fontSize: 12, fill: TINTA_SECUNDARIA }} tickLine={false} axisLine={false} width={96} />
                <Tooltip content={<Consejo formato={(v) => String(v)} />} cursor={{ fill: 'rgba(35,115,97,0.06)' }} />
                <Bar dataKey="Clientes" fill={SERIE_UNICA} radius={[0, 4, 4, 0]} maxBarSize={22} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-5 grid grid-cols-2 gap-4 border-t border-bruma-100 pt-4 text-sm">
            <div>
              <div className="mb-1.5 text-xs font-medium text-tenue">Por tipo</div>
              {Object.entries(t.clientes_por_tipo).map(([k, n]) => (
                <div key={k}>{k === 'PJ' ? 'Empresas' : 'Personas'}: <span className="cifra">{n}</span></div>
              ))}
            </div>
            <div>
              <div className="mb-1.5 text-xs font-medium text-tenue">Créditos por estado</div>
              {Object.entries(t.creditos_por_estado).map(([k, n]) => (
                <div key={k}>{texto(k)}: <span className="cifra">{n}</span></div>
              ))}
            </div>
          </div>
        </Tarjeta>
      </div>
    </>
  )
}

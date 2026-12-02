import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, conParametros } from '../../api/cliente'
import { Aviso, Campo, Entrada, Icono, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fecha } from '../../ui/formato'

type Asiento = { id_asiento: number; id_transaccion: number; cuenta_puc: string; nombre_cuenta: string; debito: string; credito: string; fecha_contable: string }
type Libro = { desde: string; hasta: string; total: number; asientos: Asiento[] }
type Fila = { cuenta_puc: string; nombre: string; debitos: string; creditos: string; saldo_deudor: string; saldo_acreedor: string }
type Balance = { fecha: string; cuadra: boolean; filas: Fila[]; total_debitos: string; total_creditos: string; total_saldo_deudor: string; total_saldo_acreedor: string }

const cifra = (v: string) => <span className="cifra">{Number(v) ? cop(v) : '—'}</span>

export function Contabilidad() {
  const [vista, setVista] = useState<'balance' | 'libro'>('balance')
  const [corte, setCorte] = useState('')
  const [desde, setDesde] = useState('')
  const [hasta, setHasta] = useState('')
  const balance = useQuery({ queryKey: ['balance', corte], queryFn: () => api.get<Balance>(conParametros('/api/v1/contabilidad/balance-prueba', { fecha: corte })), enabled: vista === 'balance' })
  const libro = useQuery({ queryKey: ['libro', desde, hasta], queryFn: () => api.get<Libro>(conParametros('/api/v1/contabilidad/libro-diario', { desde, hasta, limite: 200 })), enabled: vista === 'libro' })
  const b = balance.data

  return (
    <>
      <Titulo sub="Partida doble: toda transacción genera asientos con Σ débitos = Σ créditos. Plan de cuentas tipo CUIF, ilustrativo.">Contabilidad</Titulo>
      <div className="mb-6 flex gap-6 border-b border-bruma-200 text-sm" role="tablist">
        {(['balance', 'libro'] as const).map((v) => (
          <button key={v} role="tab" aria-selected={vista === v} onClick={() => setVista(v)} className={`-mb-px border-b-2 pb-2.5 transition-colors ${vista === v ? 'border-manglar-600 font-medium text-manglar-950' : 'border-transparent text-tenue hover:border-bruma-300 hover:text-tinta'}`}>
            {v === 'balance' ? 'Balance de prueba' : 'Libro diario'}
          </button>
        ))}
      </div>
      {vista === 'balance' ? (
        <Tarjeta
          titulo={b ? `Balance de prueba al ${fecha(b.fecha)}` : 'Balance de prueba'}
          acciones={
            <Campo etiqueta="Fecha de corte">
              <Entrada type="date" value={corte} onChange={(e) => setCorte(e.target.value)} />
            </Campo>
          }
        >
          <Aviso error={balance.error} />
          {b && (
            <div className={`mb-5 flex items-center gap-2.5 rounded-md px-4 py-2.5 text-sm ${b.cuadra ? 'bg-manglar-50 text-manglar-950' : 'bg-red-50 text-red-900'}`}>
              <Icono tipo={b.cuadra ? 'ok' : 'error'} className="mt-0" />
              {b.cuadra ? 'El balance cuadra: débitos = créditos y saldos deudores = saldos acreedores.' : 'El balance no cuadra.'}
            </div>
          )}
          <Tabla
            filas={b?.filas}
            clave={(f) => f.cuenta_puc}
            columnas={[
              { titulo: 'Cuenta', celda: (f) => <span className="cifra">{f.cuenta_puc}</span> },
              { titulo: 'Nombre', celda: (f) => f.nombre },
              { titulo: 'Débitos', celda: (f) => cifra(f.debitos), derecha: true },
              { titulo: 'Créditos', celda: (f) => cifra(f.creditos), derecha: true },
              { titulo: 'Saldo deudor', celda: (f) => cifra(f.saldo_deudor), derecha: true },
              { titulo: 'Saldo acreedor', celda: (f) => cifra(f.saldo_acreedor), derecha: true },
            ]}
          />
          {b && (
            <div className="-mx-5 mt-1 grid grid-cols-[1fr_repeat(4,minmax(0,9rem))] gap-0 border-t-2 border-manglar-800 px-5 pt-3 text-right text-sm font-semibold">
              <span className="text-left">Totales</span>
              {[b.total_debitos, b.total_creditos, b.total_saldo_deudor, b.total_saldo_acreedor].map((v, i) => (
                <span key={i} className="cifra">{cop(v)}</span>
              ))}
            </div>
          )}
        </Tarjeta>
      ) : (
        <Tarjeta
          titulo={libro.data ? `Libro diario ${fecha(libro.data.desde)} – ${fecha(libro.data.hasta)} · ${libro.data.total} asientos` : 'Libro diario'}
          acciones={
            <div className="flex gap-2">
              <Campo etiqueta="Desde">
                <Entrada type="date" value={desde} onChange={(e) => setDesde(e.target.value)} />
              </Campo>
              <Campo etiqueta="Hasta">
                <Entrada type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} />
              </Campo>
            </div>
          }
        >
          <Aviso error={libro.error} />
          <Tabla
            filas={libro.data?.asientos}
            clave={(a) => a.id_asiento}
            columnas={[
              { titulo: 'Fecha', celda: (a) => fecha(a.fecha_contable) },
              { titulo: 'Asiento', celda: (a) => <span className="cifra text-tenue">{a.id_asiento}</span> },
              { titulo: 'Transacción', celda: (a) => <span className="cifra text-tenue">{a.id_transaccion}</span> },
              { titulo: 'Cuenta', celda: (a) => <span><span className="cifra">{a.cuenta_puc}</span> <span className="text-[0.8125rem] text-tenue">{a.nombre_cuenta}</span></span> },
              { titulo: 'Débito', celda: (a) => cifra(a.debito), derecha: true },
              { titulo: 'Crédito', celda: (a) => cifra(a.credito), derecha: true },
            ]}
          />
        </Tarjeta>
      )}
    </>
  )
}

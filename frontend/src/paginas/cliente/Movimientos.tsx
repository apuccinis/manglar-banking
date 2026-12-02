import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, conParametros } from '../../api/cliente'
import type { Extracto } from '../../api/tipos'
import { Aviso, Boton, Campo, Cifra, Entrada, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fecha, fechaHora, texto } from '../../ui/formato'

const POR_PAGINA = 25

export function Movimientos() {
  const { numero } = useParams()
  const [desde, setDesde] = useState('')
  const [hasta, setHasta] = useState('')
  const [pagina, setPagina] = useState(0)
  const q = useQuery({
    queryKey: ['movimientos', numero, desde, hasta, pagina],
    queryFn: () =>
      api.get<Extracto>(
        conParametros(`/api/v1/cuentas/${numero}/movimientos`, { desde, hasta, limite: POR_PAGINA, desplazamiento: pagina * POR_PAGINA }),
      ),
  })
  const e = q.data

  return (
    <>
      <Titulo sub={e ? `${e.titular.nombre_razon_social} · abierta el ${fecha(e.cuenta.fecha_apertura)}` : undefined}>
        {e ? `Cuenta ${texto(e.cuenta.tipo).toLowerCase()} ${e.cuenta.numero_cuenta}` : 'Cuenta'}
      </Titulo>
      <Aviso error={q.error} />
      {e && (
        <div className="mb-6 grid gap-3 sm:grid-cols-3">
          <Cifra etiqueta="Saldo disponible" valor={cop(e.cuenta.saldo_disponible)} />
          <Cifra etiqueta="Disponible para retiro" valor={cop(e.cuenta.disponible_para_retiro)} nota={Number(e.cuenta.cupo_sobregiro) > 0 ? `Incluye sobregiro de ${cop(e.cuenta.cupo_sobregiro)}` : undefined} />
          <Cifra etiqueta="Movimientos" valor={e.total} />
        </div>
      )}
      <Tarjeta
        titulo="Movimientos"
        acciones={
          <div className="flex flex-wrap items-end gap-2">
            <Campo etiqueta="Desde">
              <Entrada type="date" value={desde} onChange={(ev) => { setDesde(ev.target.value); setPagina(0) }} />
            </Campo>
            <Campo etiqueta="Hasta">
              <Entrada type="date" value={hasta} onChange={(ev) => { setHasta(ev.target.value); setPagina(0) }} />
            </Campo>
          </div>
        }
      >
        <Tabla
          filas={e?.movimientos}
          clave={(t) => t.id_transaccion}
          columnas={[
            { titulo: 'Fecha', celda: (t) => <span className="cifra whitespace-nowrap">{fechaHora(t.fecha_hora)}</span> },
            { titulo: 'Tipo', celda: (t) => texto(t.tipo) },
            { titulo: 'Canal', celda: (t) => <span className="text-xs font-medium text-tenue">{t.canal}</span> },
            { titulo: 'Referencia', celda: (t) => <span className="cifra text-[0.8125rem] text-tenue">{t.referencia}</span> },
            {
              titulo: 'Valor',
              derecha: true,
              celda: (t) => (
                <span className={`cifra font-medium whitespace-nowrap ${t.sentido === 'DEBITO' ? 'text-red-700' : t.sentido === 'CREDITO' ? 'text-manglar-700' : ''}`}>
                  {t.sentido === 'DEBITO' ? '−' : '+'}
                  {cop(t.valor)}
                </span>
              ),
            },
          ]}
        />
        {e && e.total > POR_PAGINA && (
          <div className="mt-4 flex items-center justify-end gap-3 border-t border-bruma-100 pt-4 text-sm">
            <Boton variante="secundario" disabled={pagina === 0} onClick={() => setPagina((p) => p - 1)}>Anterior</Boton>
            <span className="cifra text-tenue">
              Página {pagina + 1} de {Math.ceil(e.total / POR_PAGINA)}
            </span>
            <Boton variante="secundario" disabled={(pagina + 1) * POR_PAGINA >= e.total} onClick={() => setPagina((p) => p + 1)}>Siguiente</Boton>
          </div>
        )}
      </Tarjeta>
    </>
  )
}

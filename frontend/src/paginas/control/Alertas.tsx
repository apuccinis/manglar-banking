import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, conParametros } from '../../api/cliente'
import type { Cliente, Evaluacion, Pagina } from '../../api/tipos'
import { Aviso, Boton, Estado, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { fechaHora } from '../../ui/formato'

type Alerta = { alerta: Evaluacion; cliente: Cliente | null }

export function Alertas() {
  const qc = useQueryClient()
  const [tipo, setTipo] = useState('')
  const [abiertas, setAbiertas] = useState(true)
  const q = useQuery({
    queryKey: ['alertas', tipo, abiertas],
    queryFn: () => api.get<Pagina<Alerta>>(conParametros('/api/v1/riesgos/alertas', { tipo, solo_abiertas: String(abiertas), limite: 100 })),
  })
  const atender = useMutation({
    mutationFn: (id: number) => api.post(`/api/v1/riesgos/alertas/${id}/atender`, { nota: 'Revisada por el oficial de riesgos' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['alertas'] }),
  })

  return (
    <>
      <Titulo sub="Generadas por el monitoreo de cada transacción (consumidor de eventos), la vinculación y la evaluación de crédito.">
        Alertas de riesgo
      </Titulo>
      <Tarjeta
        titulo={q.data ? `${q.data.total} alertas` : 'Alertas'}
        acciones={
          <div className="flex items-center gap-3">
            <Selector value={tipo} onChange={(e) => setTipo(e.target.value)} opciones={[['', 'Todos los tipos'], 'AML', 'FRAUDE', 'CREDITICIO', 'OPERACIONAL']} />
            <label className="flex items-center gap-1.5 text-sm whitespace-nowrap">
              <input type="checkbox" checked={abiertas} onChange={(e) => setAbiertas(e.target.checked)} /> Solo abiertas
            </label>
          </div>
        }
      >
        <Aviso error={q.error ?? atender.error} />
        <Tabla
          filas={q.data?.elementos}
          clave={(a) => a.alerta.id_evaluacion}
          vacio="No hay alertas con este filtro."
          columnas={[
            { titulo: 'Fecha', celda: (a) => <span className="whitespace-nowrap">{fechaHora(a.alerta.fecha)}</span> },
            { titulo: 'Tipo', celda: (a) => <span className="rounded bg-arena-100 px-1.5 py-0.5 font-mono text-xs">{a.alerta.tipo_riesgo}</span> },
            {
              titulo: 'Cliente',
              celda: (a) =>
                a.cliente ? (
                  <Link to={`/clientes/${a.cliente.id_cliente}`} className="text-manglar-800 hover:underline">
                    {a.cliente.nombre_razon_social}
                  </Link>
                ) : (
                  '—'
                ),
            },
            { titulo: 'Descripción', celda: (a) => <span className="text-xs">{a.alerta.descripcion}</span> },
            { titulo: 'Ref.', celda: (a) => <span className="font-mono text-xs">{a.alerta.referencia}</span> },
            {
              titulo: 'Estado',
              celda: (a) =>
                a.alerta.estado_alerta === 'ABIERTA' ? (
                  <Boton variante="secundario" className="px-2 py-1 text-xs" onClick={() => atender.mutate(a.alerta.id_evaluacion)} disabled={atender.isPending}>
                    Atender
                  </Boton>
                ) : (
                  <Estado valor={a.alerta.estado_alerta === 'ATENDIDA' ? 'APLICADA' : a.alerta.estado_alerta} />
                ),
            },
          ]}
        />
      </Tarjeta>
    </>
  )
}

import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, conParametros } from '../../api/cliente'
import { Aviso, Boton, Entrada, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { fechaHora } from '../../ui/formato'

type Registro = { id_evento: number; entidad: string; accion: string; usuario: string; ip_origen: string | null; fecha_hora: string; id_afectado: string | null; detalle: Record<string, unknown>; hash_integridad: string }
type Verificacion = { integra: boolean; total_registros: number; id_primer_alterado: number | null; mensaje: string }

const ENTIDADES = ['', 'Cliente', 'CuentaDeposito', 'Transaccion', 'CDT', 'Credito', 'CuotaAmortizacion', 'EvaluacionRiesgo', 'Cartera', 'DataLake', 'Usuario', 'Canal', 'Respaldo', 'Reporte']
const POR_PAGINA = 50

export function Auditoria() {
  const [entidad, setEntidad] = useState('')
  const [usuario, setUsuario] = useState('')
  const [pagina, setPagina] = useState(0)
  const q = useQuery({
    queryKey: ['auditoria', entidad, usuario, pagina],
    queryFn: () => api.get<{ total: number; elementos: Registro[] }>(conParametros('/api/v1/auditoria', { entidad, usuario, limite: POR_PAGINA, desplazamiento: pagina * POR_PAGINA })),
  })
  const verificar = useMutation({ mutationFn: () => api.get<Verificacion>('/api/v1/auditoria/verificacion') })
  const v = verificar.data

  return (
    <>
      <Titulo
        sub="Cadena append-only: hash = SHA-256(hash anterior + JSON canónico del evento). Alterar o borrar un registro rompe la cadena desde ese punto."
        acciones={<Boton onClick={() => verificar.mutate()} disabled={verificar.isPending}>{verificar.isPending ? 'Verificando…' : 'Verificar integridad'}</Boton>}
      >
        Auditoría y trazabilidad
      </Titulo>
      {v && (
        <div className={`mb-6 rounded-xl border px-5 py-4 ${v.integra ? 'border-manglar-300 bg-manglar-50 text-manglar-950' : 'border-red-300 bg-red-50 text-red-900'}`}>
          <div className="font-display text-xl font-semibold">{v.integra ? '✓ Cadena íntegra' : `✗ Cadena alterada en el registro ${v.id_primer_alterado}`}</div>
          <div className="mt-1 text-sm">{v.mensaje}</div>
        </div>
      )}
      <Aviso error={verificar.error ?? q.error} />
      <Tarjeta
        titulo={q.data ? `${q.data.total} registros` : 'Registros'}
        acciones={
          <div className="flex gap-2">
            <Selector value={entidad} onChange={(e) => { setEntidad(e.target.value); setPagina(0) }} opciones={ENTIDADES.map((e) => [e, e || 'Todas las entidades'] as [string, string])} />
            <Entrada placeholder="Usuario" value={usuario} onChange={(e) => { setUsuario(e.target.value); setPagina(0) }} className="max-w-[10rem]" />
          </div>
        }
      >
        <Tabla
          filas={q.data?.elementos}
          clave={(r) => r.id_evento}
          columnas={[
            { titulo: '#', celda: (r) => <span className="cifra text-xs">{r.id_evento}</span> },
            { titulo: 'Fecha', celda: (r) => <span className="whitespace-nowrap">{fechaHora(r.fecha_hora)}</span> },
            { titulo: 'Usuario', celda: (r) => r.usuario },
            { titulo: 'Entidad / acción', celda: (r) => <span>{r.entidad} · <span className="font-mono text-xs">{r.accion}</span> {r.id_afectado && <span className="text-xs text-manglar-800/60">#{r.id_afectado}</span>}</span> },
            { titulo: 'Detalle', celda: (r) => <code className="block max-w-xs truncate text-[11px] text-manglar-800/80" title={JSON.stringify(r.detalle)}>{JSON.stringify(r.detalle)}</code> },
            { titulo: 'Hash', celda: (r) => <code className="text-[11px] text-manglar-800/60" title={r.hash_integridad}>{r.hash_integridad.slice(0, 12)}…</code> },
          ]}
        />
        {q.data && q.data.total > POR_PAGINA && (
          <div className="mt-4 flex items-center justify-end gap-2 text-sm">
            <Boton variante="secundario" disabled={pagina === 0} onClick={() => setPagina((p) => p - 1)}>Anterior</Boton>
            <span>{pagina + 1} / {Math.ceil(q.data.total / POR_PAGINA)}</span>
            <Boton variante="secundario" disabled={(pagina + 1) * POR_PAGINA >= q.data.total} onClick={() => setPagina((p) => p + 1)}>Siguiente</Boton>
          </div>
        )}
      </Tarjeta>
    </>
  )
}

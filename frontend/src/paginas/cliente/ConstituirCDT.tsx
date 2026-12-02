import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { CDT, TasaCDT } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Entrada, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fecha, porcentaje } from '../../ui/formato'
import { useProductos } from './MisProductos'
import { canalDelCliente } from './Transferir'

export function ConstituirCDT() {
  const { sesion } = useSesion()
  const [params] = useSearchParams()
  const idCliente = sesion?.id_cliente ?? (Number(params.get('cliente')) || null)
  const qc = useQueryClient()
  const productos = useProductos(idCliente)
  const tasas = useQuery({ queryKey: ['tasas-cdt'], queryFn: () => api.get<TasaCDT[]>('/api/v1/cdts/tasas') })
  const [cuenta, setCuenta] = useState('')
  const [monto, setMonto] = useState('5000000')
  const [plazo, setPlazo] = useState('180')
  const [renovar, setRenovar] = useState(false)
  const m = useMutation({
    mutationFn: () =>
      api.post<CDT>('/api/v1/cdts', {
        id_cliente: idCliente,
        numero_cuenta: cuenta || productos.data?.cuentas[0]?.numero_cuenta,
        monto,
        plazo_dias: Number(plazo),
        renovacion_automatica: renovar,
        canal: canalDelCliente(sesion?.rol),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['productos', idCliente] }),
  })

  return (
    <>
      <Titulo sub={productos.data ? `Titular: ${productos.data.cliente.nombre_razon_social}` : 'Plazo mínimo 30 días · monto mínimo $ 1.000.000 · no se cancela antes del vencimiento'}>
        Constituir CDT
      </Titulo>
      <div className="grid gap-6 lg:grid-cols-[1fr_18rem]">
        <Tarjeta>
          <div className="grid gap-4 sm:grid-cols-2">
            <Campo etiqueta="Cuenta que fondea el CDT">
              <Selector value={cuenta} onChange={(e) => setCuenta(e.target.value)} opciones={(productos.data?.cuentas ?? []).map((c) => [c.numero_cuenta, `${c.numero_cuenta} · ${cop(c.disponible_para_retiro)}`] as [string, string])} />
            </Campo>
            <Campo etiqueta="Monto (COP)">
              <Entrada type="number" min="1000000" step="1000" value={monto} onChange={(e) => setMonto(e.target.value)} />
            </Campo>
            <Campo etiqueta="Plazo (días)">
              <Entrada type="number" min="30" value={plazo} onChange={(e) => setPlazo(e.target.value)} />
            </Campo>
            <label className="flex items-center gap-2 self-end pb-2 text-sm">
              <input type="checkbox" checked={renovar} onChange={(e) => setRenovar(e.target.checked)} /> Renovación automática
            </label>
          </div>
          <div className="mt-5 space-y-3">
            <Boton onClick={() => m.mutate()} disabled={!idCliente || m.isPending}>Constituir</Boton>
            <Aviso error={m.error} exito={m.data && `CDT #${m.data.id_cdt} a ${porcentaje(m.data.tasa_ea)} EA. Vence el ${fecha(m.data.fecha_vencimiento)} con intereses estimados de ${cop(m.data.interes_estimado)}.`} />
          </div>
        </Tarjeta>
        <Tarjeta titulo="Tasas por plazo">
          <Tabla
            filas={tasas.data}
            clave={(t) => t.plazo_desde_dias}
            columnas={[
              { titulo: 'Desde', celda: (t) => `${t.plazo_desde_dias} días` },
              { titulo: 'Tasa EA', celda: (t) => porcentaje(t.tasa_ea), derecha: true },
            ]}
          />
        </Tarjeta>
      </div>
    </>
  )
}

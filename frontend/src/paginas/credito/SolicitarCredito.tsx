import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, conParametros } from '../../api/cliente'
import type { Credito, Linea, Simulacion } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Cifra, Entrada, Estado, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fecha, porcentaje, texto } from '../../ui/formato'

export function SolicitarCredito() {
  const { sesion } = useSesion()
  const [params] = useSearchParams()
  const idCliente = sesion?.id_cliente ?? (Number(params.get('cliente')) || null)
  const [linea, setLinea] = useState('LIBRE_INVERSION')
  const [monto, setMonto] = useState('80000000')
  const [plazo, setPlazo] = useState('24')
  const lineas = useQuery({ queryKey: ['lineas'], queryFn: () => api.get<Linea[]>('/api/v1/creditos/lineas') })
  const condicion = lineas.data?.find((l) => l.linea === linea)
  const sim = useQuery({
    queryKey: ['simulacion', linea, monto, plazo],
    queryFn: () => api.get<Simulacion>(conParametros('/api/v1/creditos/simulacion', { linea, monto, plazo_meses: plazo })),
    enabled: Number(monto) > 0 && Number(plazo) > 0,
  })
  const solicitud = useMutation({
    mutationFn: () => api.post<Credito>('/api/v1/creditos', { id_cliente: idCliente, linea, monto, plazo_meses: Number(plazo) }),
  })

  return (
    <>
      <Titulo sub="Sistema francés de cuota fija: i = (1+EA)^(1/12) − 1; cuota = P·i / (1 − (1+i)^−n)">Simulador y solicitud de crédito</Titulo>
      <div className="grid gap-6 lg:grid-cols-[22rem_1fr]">
        <Tarjeta titulo="Condiciones" className="self-start">
          <div className="space-y-4">
            <Campo etiqueta="Línea">
              <Selector value={linea} onChange={(e) => setLinea(e.target.value)} opciones={(lineas.data ?? []).map((l) => l.linea)} />
            </Campo>
            {condicion && (
              <p className="rounded-md bg-bruma-50 px-3 py-2 text-[0.8125rem] text-tenue">
                Tasa {porcentaje(condicion.tasa_ea)} EA · plazo {condicion.plazo_min}–{condicion.plazo_max} meses · monto {cop(condicion.monto_min)} a {cop(condicion.monto_max)}
              </p>
            )}
            <Campo etiqueta="Monto (COP)">
              <Entrada type="number" min="1" step="1000" value={monto} onChange={(e) => setMonto(e.target.value)} />
            </Campo>
            <Campo etiqueta="Plazo (meses)">
              <Entrada type="number" min="1" value={plazo} onChange={(e) => setPlazo(e.target.value)} />
            </Campo>
            <Aviso error={sim.error} />
            {idCliente ? (
              <>
                <Boton className="w-full" disabled={!sim.data || solicitud.isPending} onClick={() => solicitud.mutate()}>
                  Radicar solicitud
                </Boton>
                <Aviso
                  error={solicitud.error}
                  exito={
                    solicitud.data && (
                      <>
                        Solicitud #{solicitud.data.id_credito} radicada.{' '}
                        <Link className="underline" to={`/creditos/${solicitud.data.id_credito}`}>Ver detalle</Link>
                      </>
                    )
                  }
                />
              </>
            ) : (
              <p className="text-xs text-tenue">Para radicar, abre el simulador desde la ficha de un cliente.</p>
            )}
          </div>
        </Tarjeta>
        <div className="space-y-6">
          {sim.data && (
            <div className="grid gap-3 sm:grid-cols-3">
              <Cifra etiqueta="Cuota mensual" valor={cop(sim.data.cuota)} />
              <Cifra etiqueta="Total intereses" valor={cop(sim.data.total_intereses)} />
              <Cifra etiqueta="Tasa" valor={`${porcentaje(sim.data.tasa_ea)} EA`} nota={texto(sim.data.linea)} />
            </div>
          )}
          <Tarjeta titulo="Tabla de amortización proyectada">
            <TablaCuotas cuotas={sim.data?.tabla} />
          </Tarjeta>
        </div>
      </div>
    </>
  )
}

export function TablaCuotas({ cuotas }: { cuotas: Simulacion['tabla'] | undefined }) {
  return (
    <div className="max-h-[32rem] overflow-y-auto">
      <Tabla
        filas={cuotas}
        clave={(q) => q.numero}
        columnas={[
          { titulo: '#', celda: (q) => <span className="cifra text-tenue">{q.numero}</span> },
          { titulo: 'Vence', celda: (q) => <span className="cifra">{fecha(q.fecha_vencimiento)}</span> },
          { titulo: 'Capital', celda: (q) => <span className="cifra">{cop(q.capital)}</span>, derecha: true },
          { titulo: 'Interés', celda: (q) => <span className="cifra">{cop(q.interes)}</span>, derecha: true },
          { titulo: 'Cuota', celda: (q) => <span className="cifra font-medium">{cop(q.valor)}</span>, derecha: true },
          ...(cuotas?.[0]?.id_cuota ? [{ titulo: 'Estado', celda: (q: Simulacion['tabla'][number]) => <Estado valor={q.estado} /> }] : []),
        ]}
      />
    </div>
  )
}

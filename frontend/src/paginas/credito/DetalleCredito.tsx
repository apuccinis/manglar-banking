import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { DetalleCredito as Detalle } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Cargando, Cifra, Entrada, Estado, Selector, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fechaHora, porcentaje, texto } from '../../ui/formato'
import { useProductos } from '../cliente/MisProductos'
import { canalDelCliente } from '../cliente/Transferir'
import { TablaCuotas } from './SolicitarCredito'

function Acciones({ d }: { d: Detalle }) {
  const { sesion, puede } = useSesion()
  const qc = useQueryClient()
  const productos = useProductos(d.cliente.id_cliente)
  const cuentasCliente = productos.data?.cuentas.filter((c) => c.estado === 'ACTIVA') ?? []
  const [cuenta, setCuenta] = useState('')
  const [motivo, setMotivo] = useState('')
  const id = d.credito.id_credito
  const refrescar = () => {
    qc.invalidateQueries({ queryKey: ['credito', id] })
    qc.invalidateQueries({ queryKey: ['bandeja'] })
    qc.invalidateQueries({ queryKey: ['productos'] })
  }
  const accion = useMutation({
    mutationFn: ({ ruta, cuerpo }: { ruta: string; cuerpo?: unknown }) => api.post(`/api/v1/creditos/${id}/${ruta}`, cuerpo),
    onSuccess: refrescar,
  })
  const numeroCuenta = cuenta || cuentasCliente[0]?.numero_cuenta || ''
  const selectorCuenta = (
    <Campo etiqueta="Cuenta del cliente">
      <Selector value={numeroCuenta} onChange={(e) => setCuenta(e.target.value)} opciones={cuentasCliente.map((c) => [c.numero_cuenta, `${texto(c.tipo)} ${c.numero_cuenta} · ${cop(c.saldo_disponible)}`] as [string, string])} />
    </Campo>
  )
  const estado = d.credito.estado
  const vigente = ['DESEMBOLSADO', 'AL_DIA', 'EN_MORA'].includes(estado)
  const puedePagar = vigente && (puede('OPERAR_CAJA') || (puede('OPERAR_CANAL_DIGITAL') && sesion?.id_cliente === d.cliente.id_cliente))

  const bloques = []
  if (puede('EVALUAR_CREDITO') && estado === 'SOLICITADO')
    bloques.push(
      <div key="eval">
        <p className="mb-3 text-sm text-tenue">Consulta la central de riesgo (simulada), el nivel SARLAFT y las alertas abiertas.</p>
        <Boton onClick={() => accion.mutate({ ruta: 'evaluacion' })} disabled={accion.isPending}>Evaluar solicitud</Boton>
      </div>,
    )
  if (puede('EVALUAR_CREDITO') && estado === 'EN_EVALUACION')
    bloques.push(
      <div key="decidir" className="space-y-3">
        <Campo etiqueta="Motivo / observación">
          <Entrada value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={200} />
        </Campo>
        <div className="flex gap-2">
          <Boton onClick={() => accion.mutate({ ruta: 'decision', cuerpo: { aprobar: true, motivo } })} disabled={accion.isPending}>Aprobar</Boton>
          <Boton variante="peligro" onClick={() => accion.mutate({ ruta: 'decision', cuerpo: { aprobar: false, motivo } })} disabled={accion.isPending}>Rechazar</Boton>
        </div>
      </div>,
    )
  if (puede('DESEMBOLSAR_CREDITO') && estado === 'APROBADO')
    bloques.push(
      <div key="desembolso" className="space-y-3">
        {selectorCuenta}
        <Boton onClick={() => accion.mutate({ ruta: 'desembolso', cuerpo: { numero_cuenta: numeroCuenta } })} disabled={!numeroCuenta || accion.isPending}>
          Desembolsar {cop(d.credito.monto)}
        </Boton>
      </div>,
    )
  if (puedePagar) {
    const proxima = d.cuotas.find((q) => q.estado !== 'PAGADA')
    bloques.push(
      <div key="pago" className="space-y-3">
        {selectorCuenta}
        <Boton
          onClick={() => accion.mutate({ ruta: 'pagos', cuerpo: { numero_cuenta: numeroCuenta, canal: canalDelCliente(sesion?.rol) } })}
          disabled={!numeroCuenta || !proxima || accion.isPending}
        >
          Pagar cuota {proxima?.numero} · {cop(proxima?.valor)}
        </Boton>
      </div>,
    )
  }
  if (bloques.length === 0) return null
  return (
    <Tarjeta titulo="Acciones" className="self-start">
      <div className="space-y-5 [&>*+*]:border-t [&>*+*]:border-bruma-100 [&>*+*]:pt-5">{bloques}</div>
      <div className="mt-4">
        <Aviso error={accion.error} exito={accion.isSuccess && 'Operación registrada.'} />
      </div>
    </Tarjeta>
  )
}

export function DetalleCredito() {
  const { id } = useParams()
  const q = useQuery({ queryKey: ['credito', Number(id)], queryFn: () => api.get<Detalle>(`/api/v1/creditos/${id}`) })
  const d = q.data
  if (q.error) return <Aviso error={q.error} />
  if (!d) return <Cargando />
  const c = d.credito
  const pagadas = d.cuotas.filter((x) => x.estado === 'PAGADA').length

  return (
    <>
      <Titulo sub={`${d.cliente.nombre_razon_social} · ${d.cliente.tipo_documento} ${d.cliente.numero_documento} · ${d.cliente.ciudad}`}>
        <span className="mr-3">Crédito #{c.id_credito}, {texto(c.linea).toLowerCase()}</span>
        <Estado valor={c.estado} />
      </Titulo>
      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Cifra etiqueta="Monto" valor={cop(c.monto)} nota={`${c.plazo_meses} meses · ${porcentaje(c.tasa_ea)} EA`} />
        <Cifra etiqueta="Cuota mensual" valor={cop(d.cuota_mensual)} />
        <Cifra etiqueta="Saldo de capital" valor={cop(c.saldo_capital)} nota={d.cuotas.length ? `${pagadas} de ${d.cuotas.length} cuotas pagadas` : 'Sin desembolsar'} />
        <Cifra etiqueta="Días de mora" valor={c.dias_mora} nota={c.rango_mora} />
      </div>
      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <div className="space-y-6">
          <Tarjeta titulo="Evaluación de riesgo crediticio">
            {d.evaluaciones.length === 0 ? (
              <p className="text-sm text-tenue">Aún no se ha evaluado.</p>
            ) : (
              d.evaluaciones.map((e) => (
                <div key={e.id_evaluacion} className="border-b border-bruma-100 pb-4 text-sm last:border-0 last:pb-0 [&+&]:pt-4">
                  <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                    <span className="cifra text-[2.5rem] leading-none font-semibold text-manglar-950">{Number(e.puntaje)}</span>
                    <span className="text-tenue">puntaje de la central de riesgo, {fechaHora(e.fecha)}</span>
                  </div>
                  <p className="mt-2 max-w-[72ch]">{e.descripcion}</p>
                </div>
              ))
            )}
          </Tarjeta>
          <Tarjeta titulo="Tabla de amortización">
            {d.cuotas.length ? <TablaCuotas cuotas={d.cuotas} /> : <p className="text-sm text-tenue">Se genera al desembolsar.</p>}
          </Tarjeta>
        </div>
        <Acciones d={d} />
      </div>
    </>
  )
}

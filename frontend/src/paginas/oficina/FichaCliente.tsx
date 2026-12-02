import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { Cuenta, Ficha } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Cargando, Entrada, Estado, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { fecha, fechaHora, texto } from '../../ui/formato'
import { TablaProductos, useProductos } from '../cliente/MisProductos'

function AbrirCuenta({ idCliente, esEmpresa }: { idCliente: number; esEmpresa: boolean }) {
  const qc = useQueryClient()
  const [tipo, setTipo] = useState('AHORRO')
  const [cupo, setCupo] = useState('')
  const m = useMutation({
    mutationFn: () => api.post<Cuenta>('/api/v1/cuentas', { id_cliente: idCliente, tipo, cupo_sobregiro: tipo === 'CORRIENTE' && cupo ? cupo : null }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['productos', idCliente] }),
  })
  return (
    <Tarjeta titulo="Abrir cuenta (UC-002 / UC-003)">
      <div className="flex flex-wrap items-end gap-3">
        <Campo etiqueta="Tipo">
          <Selector value={tipo} onChange={(e) => setTipo(e.target.value)} opciones={[['AHORRO', 'Ahorros'], ['CORRIENTE', 'Corriente']]} />
        </Campo>
        {tipo === 'CORRIENTE' && (
          <Campo etiqueta="Cupo de sobregiro" ayuda={esEmpresa ? 'Máximo $ 50.000.000' : 'Máximo $ 5.000.000'}>
            <Entrada type="number" min="0" step="0.01" value={cupo} onChange={(e) => setCupo(e.target.value)} />
          </Campo>
        )}
        <Boton onClick={() => m.mutate()} disabled={m.isPending}>Abrir cuenta</Boton>
      </div>
      <div className="mt-3">
        <Aviso error={m.error} exito={m.data && `Cuenta ${m.data.numero_cuenta} abierta.`} />
      </div>
    </Tarjeta>
  )
}

export function FichaCliente() {
  const { id } = useParams()
  const idCliente = Number(id)
  const { puede } = useSesion()
  const ficha = useQuery({ queryKey: ['ficha', idCliente], queryFn: () => api.get<Ficha>(`/api/v1/clientes/${idCliente}`) })
  const productos = useProductos(idCliente)
  const c = ficha.data?.cliente
  const exp = ficha.data?.expedientes.at(-1)

  if (ficha.error) return <Aviso error={ficha.error} />
  if (!c) return <Cargando />

  return (
    <>
      <Titulo
        sub={`${c.tipo_documento} ${c.numero_documento} · ${c.ciudad} · vinculado el ${fecha(c.fecha_vinculacion)}`}
        acciones={
          puede('ABRIR_PRODUCTOS') &&
          c.estado_kyc === 'APROBADO' && (
            <>
              <Link to={`/cdt?cliente=${c.id_cliente}`}>
                <Boton variante="secundario">Constituir CDT</Boton>
              </Link>
              <Link to={`/credito/solicitar?cliente=${c.id_cliente}`}>
                <Boton variante="secundario">Radicar crédito</Boton>
              </Link>
            </>
          )
        }
      >
        {c.nombre_razon_social}
      </Titulo>
      <div className="mb-6 grid gap-6 lg:grid-cols-3">
        <Tarjeta titulo="KYC / SARLAFT">
          <dl className="grid grid-cols-[auto_1fr] gap-x-5 gap-y-3 text-sm">
            <dt className="text-tenue">Estado KYC</dt>
            <dd><Estado valor={c.estado_kyc} /></dd>
            <dt className="text-tenue">Riesgo SARLAFT</dt>
            <dd><Estado valor={exp?.nivel_riesgo_sarlaft} /></dd>
            <dt className="text-tenue">Expediente</dt>
            <dd className="min-w-0 truncate font-mono text-[0.75rem] text-tenue" title={exp?.url_documentos ?? ''}>{exp?.url_documentos}</dd>
            <dt className="text-tenue">Contacto</dt>
            <dd className="min-w-0 text-[0.8125rem] break-words">{c.email ?? '—'}<br />{c.telefono ?? ''}</dd>
          </dl>
        </Tarjeta>
        <Tarjeta titulo="Evaluaciones de riesgo" className="lg:col-span-2">
          <Tabla
            filas={ficha.data?.evaluaciones}
            clave={(e) => e.id_evaluacion}
            vacio="Sin evaluaciones."
            columnas={[
              { titulo: 'Fecha', celda: (e) => fechaHora(e.fecha) },
              { titulo: 'Tipo', celda: (e) => texto(e.tipo_riesgo) },
              { titulo: 'Puntaje', celda: (e) => <span className="cifra font-medium">{e.puntaje ?? '—'}</span> },
              { titulo: 'Detalle', celda: (e) => <span className="text-[0.8125rem]">{e.descripcion ?? (e.alerta ? 'Alerta' : '—')}</span> },
            ]}
          />
        </Tarjeta>
      </div>
      {puede('ABRIR_PRODUCTOS') && c.estado_kyc === 'APROBADO' && (
        <div className="mb-6">
          <AbrirCuenta idCliente={idCliente} esEmpresa={c.tipo_cliente === 'PJ'} />
        </div>
      )}
      {productos.data ? <TablaProductos p={productos.data} enlaceCuenta={(n) => `/cuentas/${n}`} /> : <Cargando />}
    </>
  )
}

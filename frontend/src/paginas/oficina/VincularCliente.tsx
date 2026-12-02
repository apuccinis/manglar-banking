import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { Cliente, Expediente } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Entrada, Selector, Tarjeta, Titulo } from '../../ui/componentes'
import { CIUDADES } from './Clientes'

export function VincularCliente() {
  const { sesion } = useSesion()
  const navegar = useNavigate()
  const qc = useQueryClient()
  const [f, setF] = useState({
    tipo_cliente: 'PN',
    tipo_documento: 'CC',
    numero_documento: '',
    nombre_razon_social: '',
    ciudad: sesion?.ciudad ?? 'Bogotá',
    email: '',
    telefono: '',
  })
  const cambiar = (k: keyof typeof f) => (e: { target: { value: string } }) => setF((x) => ({ ...x, [k]: e.target.value }))
  const m = useMutation({
    mutationFn: () => api.post<{ cliente: Cliente; expediente: Expediente }>('/api/v1/clientes', { ...f, email: f.email || null, telefono: f.telefono || null }),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ['clientes'] })
      navegar(`/clientes/${r.cliente.id_cliente}`)
    },
  })

  function enviar(e: FormEvent) {
    e.preventDefault()
    m.mutate()
  }

  return (
    <>
      <Titulo sub="Se consulta la UIAF y las listas restrictivas (simuladas) y se crea el expediente KYC con su nivel SARLAFT.">Vincular cliente</Titulo>
      <Tarjeta className="max-w-2xl">
        <form onSubmit={enviar} className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Tipo de cliente">
            <Selector
              value={f.tipo_cliente}
              onChange={(e) => setF((x) => ({ ...x, tipo_cliente: e.target.value, tipo_documento: e.target.value === 'PJ' ? 'NIT' : 'CC' }))}
              opciones={[['PN', 'Persona natural'], ['PJ', 'Empresa (persona jurídica)']]}
            />
          </Campo>
          <Campo etiqueta="Tipo de documento">
            <Selector value={f.tipo_documento} onChange={cambiar('tipo_documento')} opciones={f.tipo_cliente === 'PJ' ? [['NIT', 'NIT']] : [['CC', 'Cédula de ciudadanía'], ['CE', 'Cédula de extranjería'], ['PA', 'Pasaporte'], ['TI', 'Tarjeta de identidad']]} />
          </Campo>
          <Campo etiqueta="Número de documento" ayuda="Prueba 79999001 para ver el rechazo por lista restrictiva.">
            <Entrada value={f.numero_documento} onChange={cambiar('numero_documento')} required />
          </Campo>
          <Campo etiqueta={f.tipo_cliente === 'PJ' ? 'Razón social' : 'Nombre completo'}>
            <Entrada value={f.nombre_razon_social} onChange={cambiar('nombre_razon_social')} required />
          </Campo>
          <Campo etiqueta="Ciudad">
            <Selector value={f.ciudad} onChange={cambiar('ciudad')} opciones={CIUDADES.map((c) => [c, c] as [string, string])} />
          </Campo>
          <Campo etiqueta="Correo electrónico">
            <Entrada type="email" value={f.email} onChange={cambiar('email')} />
          </Campo>
          <Campo etiqueta="Teléfono">
            <Entrada value={f.telefono} onChange={cambiar('telefono')} />
          </Campo>
          <div className="sm:col-span-2 space-y-3">
            <Aviso error={m.error} />
            <Boton type="submit" disabled={m.isPending}>{m.isPending ? 'Verificando…' : 'Vincular'}</Boton>
          </div>
        </form>
      </Tarjeta>
    </>
  )
}

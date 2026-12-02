import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, conParametros } from '../../api/cliente'
import type { Cliente, Pagina } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Boton, Entrada, Estado, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { fecha } from '../../ui/formato'

export const CIUDADES = ['Bogotá', 'Medellín', 'Cali', 'Barranquilla', 'Bucaramanga']

export function Clientes() {
  const { puede } = useSesion()
  const navegar = useNavigate()
  const [q, setQ] = useState('')
  const [ciudad, setCiudad] = useState('')
  const datos = useQuery({
    queryKey: ['clientes', q, ciudad],
    queryFn: () => api.get<Pagina<Cliente>>(conParametros('/api/v1/clientes', { q, ciudad, limite: 50 })),
  })

  return (
    <>
      <Titulo
        sub={datos.data ? `${datos.data.total} clientes` : undefined}
        acciones={
          puede('GESTIONAR_CLIENTES') && (
            <Link to="/clientes/nuevo">
              <Boton>Vincular cliente</Boton>
            </Link>
          )
        }
      >
        Clientes
      </Titulo>
      <Tarjeta
        acciones={
          <div className="flex w-full flex-wrap gap-2">
            <Entrada className="max-w-xs" placeholder="Nombre o documento" value={q} onChange={(e) => setQ(e.target.value)} />
            <Selector className="max-w-[12rem]" value={ciudad} onChange={(e) => setCiudad(e.target.value)} opciones={[['', 'Todas las ciudades'], ...CIUDADES.map((c) => [c, c] as [string, string])]} />
          </div>
        }
        titulo="Buscar"
      >
        <Tabla
          filas={datos.data?.elementos}
          clave={(c) => c.id_cliente}
          alClic={(c) => navegar(`/clientes/${c.id_cliente}`)}
          columnas={[
            { titulo: 'Cliente', celda: (c) => <span className="font-medium">{c.nombre_razon_social}</span> },
            { titulo: 'Documento', celda: (c) => <span className="cifra whitespace-nowrap">{c.tipo_documento} {c.numero_documento}</span> },
            { titulo: 'Tipo', celda: (c) => (c.tipo_cliente === 'PJ' ? 'Empresa' : 'Persona') },
            { titulo: 'Ciudad', celda: (c) => c.ciudad },
            { titulo: 'KYC', celda: (c) => <Estado valor={c.estado_kyc} /> },
            { titulo: 'Vinculado', celda: (c) => <span className="cifra">{fecha(c.fecha_vinculacion)}</span> },
          ]}
        />
      </Tarjeta>
    </>
  )
}

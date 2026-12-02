import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../api/cliente'
import { useSesion } from '../../auth/sesion'
import type { ItemBandeja } from '../../api/tipos'
import { Estado, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, texto } from '../../ui/formato'

const FILTROS: [string, string[]][] = [
  ['Por evaluar', ['SOLICITADO', 'EN_EVALUACION']],
  ['Por desembolsar', ['APROBADO']],
  ['Vigentes', ['DESEMBOLSADO', 'AL_DIA', 'EN_MORA']],
  ['En mora', ['EN_MORA']],
  ['Cerrados', ['PAGADO', 'RECHAZADO']],
  ['Todos', []],
]

export function BandejaCreditos() {
  const navegar = useNavigate()
  const { sesion } = useSesion()
  const soloCiudad = sesion?.rol === 'GERENTE_OFICINA' ? sesion.ciudad : null
  const [filtro, setFiltro] = useState(0)
  const estados = FILTROS[filtro][1]
  const q = useQuery({
    queryKey: ['bandeja', estados],
    queryFn: () => api.get<ItemBandeja[]>(`/api/v1/creditos${estados.length ? '?' + estados.map((e) => `estado=${e}`).join('&') : ''}`),
  })

  return (
    <>
      <Titulo sub="Atribuciones: analista hasta $ 50.000.000 · gerente hasta $ 200.000.000 · por encima, comité (director financiero)">
        Bandeja de créditos
      </Titulo>
      {soloCiudad && (
        <p className="-mt-3 mb-4 text-sm text-manglar-800/70">Como gerente de oficina ves solo los créditos de clientes de {soloCiudad}.</p>
      )}
      <div className="mb-4 flex flex-wrap gap-2">
        {FILTROS.map(([nombre], i) => (
          <button
            key={nombre}
            onClick={() => setFiltro(i)}
            className={`rounded-full px-3 py-1 text-sm ${filtro === i ? 'bg-manglar-800 text-white' : 'border border-arena-200 bg-white text-manglar-900'}`}
          >
            {nombre}
          </button>
        ))}
      </div>
      <Tarjeta>
        <Tabla
          filas={q.data}
          clave={(i) => i.credito.id_credito}
          alClic={(i) => navegar(`/creditos/${i.credito.id_credito}`)}
          vacio="No hay créditos en este estado."
          columnas={[
            { titulo: '#', celda: (i) => i.credito.id_credito },
            { titulo: 'Cliente', celda: (i) => <span className="font-medium">{i.cliente.nombre_razon_social}</span> },
            { titulo: 'Ciudad', celda: (i) => i.cliente.ciudad },
            { titulo: 'Línea', celda: (i) => texto(i.credito.linea) },
            { titulo: 'Monto', celda: (i) => <span className="cifra">{cop(i.credito.monto)}</span>, derecha: true },
            { titulo: 'Plazo', celda: (i) => `${i.credito.plazo_meses} m` },
            { titulo: 'Mora', celda: (i) => (i.credito.dias_mora ? `${i.credito.dias_mora} d (${i.credito.rango_mora})` : '—') },
            { titulo: 'Estado', celda: (i) => <Estado valor={i.credito.estado} /> },
          ]}
        />
      </Tarjeta>
    </>
  )
}

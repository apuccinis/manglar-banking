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
        <p className="-mt-3 mb-5 text-sm text-tenue">Como gerente de oficina ves solo los créditos de clientes de {soloCiudad}.</p>
      )}
      <div className="mb-6 flex flex-wrap gap-x-6 border-b border-bruma-200 text-sm" role="tablist">
        {FILTROS.map(([nombre], i) => (
          <button
            key={nombre}
            role="tab"
            aria-selected={filtro === i}
            onClick={() => setFiltro(i)}
            className={`-mb-px shrink-0 border-b-2 pb-2.5 whitespace-nowrap transition-colors ${filtro === i ? 'border-manglar-600 font-medium text-manglar-950' : 'border-transparent text-tenue hover:border-bruma-300 hover:text-tinta'}`}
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
            { titulo: '#', celda: (i) => <span className="cifra text-tenue">{i.credito.id_credito}</span> },
            { titulo: 'Cliente', celda: (i) => <span className="font-medium">{i.cliente.nombre_razon_social}</span> },
            { titulo: 'Ciudad', celda: (i) => i.cliente.ciudad },
            { titulo: 'Línea', celda: (i) => texto(i.credito.linea) },
            { titulo: 'Monto', celda: (i) => <span className="cifra">{cop(i.credito.monto)}</span>, derecha: true },
            { titulo: 'Plazo', celda: (i) => <span className="cifra whitespace-nowrap">{i.credito.plazo_meses} meses</span> },
            { titulo: 'Mora', celda: (i) => (i.credito.dias_mora ? <span className="cifra whitespace-nowrap text-red-800">{i.credito.dias_mora} días ({i.credito.rango_mora})</span> : <span className="text-tenue">—</span>) },
            { titulo: 'Estado', celda: (i) => <Estado valor={i.credito.estado} /> },
          ]}
        />
      </Tarjeta>
    </>
  )
}

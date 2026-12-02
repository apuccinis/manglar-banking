import { Link } from 'react-router-dom'
import { useSesion } from '../auth/sesion'
import { MENU } from '../menu'
import { Tarjeta, Titulo } from '../ui/componentes'
import { ETIQUETAS_ROL } from '../ui/formato'

export function Inicio() {
  const { sesion, puede } = useSesion()
  const accesos = MENU.filter((o) => o.ruta !== '/' && o.permiso !== null && puede(o.permiso))
  const primerNombre = sesion?.nombre.split(' ')[0]

  return (
    <>
      <Titulo sub={`${ETIQUETAS_ROL[sesion?.rol ?? ''] ?? ''}${sesion?.ciudad ? ` · ${sesion.ciudad}` : ''}`}>Hola, {primerNombre}</Titulo>
      <Tarjeta titulo="Accesos">
        {accesos.length === 0 ? (
          <p className="text-sm text-manglar-800/70">Tu rol aún no tiene pantallas disponibles en esta versión.</p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {accesos.map((o) => (
              <Link key={o.ruta} to={o.ruta} className="rounded-lg border border-arena-200 px-4 py-3 text-sm hover:border-manglar-500 hover:bg-manglar-50">
                <div className="text-[11px] uppercase tracking-wide text-manglar-800/60">{o.grupo}</div>
                <div className="font-medium text-manglar-950">{o.etiqueta}</div>
              </Link>
            ))}
          </div>
        )}
      </Tarjeta>
    </>
  )
}

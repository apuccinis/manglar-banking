import { Link } from 'react-router-dom'
import { useSesion } from '../auth/sesion'
import { MENU } from '../menu'
import { Titulo } from '../ui/componentes'
import { ETIQUETAS_ROL } from '../ui/formato'

export function Inicio() {
  const { sesion, puede } = useSesion()
  const accesos = MENU.filter((o) => o.ruta !== '/' && o.permiso !== null && puede(o.permiso))
  const grupos = [...new Set(accesos.map((o) => o.grupo))]
  const primerNombre = sesion?.nombre.split(' ')[0]

  return (
    <>
      <Titulo sub={`${ETIQUETAS_ROL[sesion?.rol ?? ''] ?? ''}${sesion?.ciudad ? `, ${sesion.ciudad}` : ''}`}>Hola, {primerNombre}</Titulo>
      {accesos.length === 0 ? (
        <p className="text-sm text-tenue">Tu rol aún no tiene pantallas disponibles en esta versión.</p>
      ) : (
        <div className="max-w-4xl space-y-8">
          {grupos.map((g) => (
            <section key={g}>
              <h2 className="mb-3 text-sm font-semibold text-tinta">{g}</h2>
              <div className="divide-y divide-bruma-100 overflow-hidden rounded-[10px] border border-bruma-200 bg-white">
                {accesos
                  .filter((o) => o.grupo === g)
                  .map((o) => (
                    <Link key={o.ruta} to={o.ruta} className="group flex items-center gap-4 px-5 py-3.5 transition-colors hover:bg-manglar-50">
                      <span className="min-w-0 flex-1 sm:flex sm:items-baseline sm:gap-6">
                        <span className="block font-medium text-manglar-950 sm:w-56 sm:shrink-0">{o.etiqueta}</span>
                        {o.descripcion && <span className="mt-0.5 block text-[0.875rem] text-tenue sm:mt-0">{o.descripcion}</span>}
                      </span>
                      <svg viewBox="0 0 16 16" className="h-4 w-4 shrink-0 text-bruma-400 transition-colors group-hover:text-manglar-600" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <path d="m6 3.5 4.5 4.5L6 12.5" />
                      </svg>
                    </Link>
                  ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </>
  )
}

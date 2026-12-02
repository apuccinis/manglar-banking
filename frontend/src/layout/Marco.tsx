import { NavLink, Outlet } from 'react-router-dom'
import { useSesion } from '../auth/sesion'
import { MENU } from '../menu'
import { ETIQUETAS_ROL } from '../ui/formato'

export function Logo({ claro = false }: { claro?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="h-8 w-8" />
      <span className={`font-display text-2xl font-semibold tracking-tight ${claro ? 'text-arena-50' : 'text-manglar-950'}`}>Manglar</span>
    </div>
  )
}

export function Marco() {
  const { sesion, puede, salir } = useSesion()
  const opciones = MENU.filter((o) => o.permiso === null || puede(o.permiso))
  const grupos = [...new Set(opciones.map((o) => o.grupo))]

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="flex shrink-0 flex-col bg-manglar-950 text-arena-100 md:sticky md:top-0 md:h-screen md:w-64">
        <div className="px-5 py-5">
          <Logo claro />
        </div>
        <nav className="flex-1 overflow-y-auto px-3 pb-4">
          {grupos.map((g) => (
            <div key={g} className="mb-4">
              <div className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-manglar-300/70">{g}</div>
              {opciones
                .filter((o) => o.grupo === g)
                .map((o) => (
                  <NavLink
                    key={o.ruta}
                    to={o.ruta}
                    end={o.ruta === '/'}
                    className={({ isActive }) =>
                      `block rounded-md px-2 py-1.5 text-sm transition ${isActive ? 'bg-manglar-800 text-white' : 'text-arena-100/80 hover:bg-manglar-900 hover:text-white'}`
                    }
                  >
                    {o.etiqueta}
                  </NavLink>
                ))}
            </div>
          ))}
        </nav>
        <div className="border-t border-manglar-900 px-5 py-4 text-sm">
          <div className="font-medium text-white">{sesion?.nombre}</div>
          <div className="text-xs text-manglar-300">
            {ETIQUETAS_ROL[sesion?.rol ?? ''] ?? sesion?.rol}
            {sesion?.ciudad ? ` · ${sesion.ciudad}` : ''}
          </div>
          <button onClick={salir} className="mt-3 text-xs text-arena-200 underline-offset-2 hover:underline">
            Cerrar sesión
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 px-4 py-6 md:px-10 md:py-8">
        <Outlet />
      </main>
    </div>
  )
}

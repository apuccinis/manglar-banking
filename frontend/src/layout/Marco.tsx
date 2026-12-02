import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useSesion } from '../auth/sesion'
import { MENU } from '../menu'
import { ETIQUETAS_ROL } from '../ui/formato'

/** Marca de Manglar: copa, raíces de mangle sobre la línea de agua y su reflejo. Es la misma figura del favicon. */
export function Marca({ className = 'h-8 w-8' }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <rect width="32" height="32" rx="7" fill="#17493f" />
      <path d="M16 5.5c-4.6 0-8 2.6-8 5.8h16c0-3.2-3.4-5.8-8-5.8Z" fill="#8cc5b2" />
      <path d="M16 11.3v4.2M16 14.5c-3 1-5.5 4-6.5 8M16 14.5c3 1 5.5 4 6.5 8M16 16c-1.4 1.5-2.4 3.8-2.7 6.5M16 16c1.4 1.5 2.4 3.8 2.7 6.5" fill="none" stroke="#dcede6" strokeWidth="1.6" strokeLinecap="round" />
      <g fill="none" stroke="#8cc5b2" strokeLinecap="round">
        <path d="M6.5 22.5h19" strokeWidth="1.4" />
        <path d="M10.5 25.5h3M18.5 25.5h3" strokeWidth="1.3" opacity=".6" />
        <path d="M14 27.9h4" strokeWidth="1.3" opacity=".35" />
      </g>
    </svg>
  )
}

export function Logo({ claro = false }: { claro?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <Marca />
      <span className={`text-[1.3125rem] leading-none font-semibold tracking-[-0.02em] ${claro ? 'text-white' : 'text-manglar-950'}`}>Manglar</span>
    </div>
  )
}

function iniciales(nombre: string | undefined) {
  if (!nombre) return ''
  // Los usuarios demo llevan una aclaración entre paréntesis ("Andrés Pérez (cajero Bogotá)"): no cuenta.
  const partes = nombre.replace(/\(.*?\)/g, ' ').trim().split(/\s+/).filter(Boolean)
  return ((partes[0]?.[0] ?? '') + (partes.length > 1 ? partes[partes.length - 1][0] : '')).toUpperCase()
}

export function Marco() {
  const { sesion, puede, salir } = useSesion()
  const [menuAbierto, setMenuAbierto] = useState(false)
  const opciones = MENU.filter((o) => o.permiso === null || puede(o.permiso))
  const grupos = [...new Set(opciones.map((o) => o.grupo))]
  const rol = ETIQUETAS_ROL[sesion?.rol ?? ''] ?? sesion?.rol

  return (
    <div className="min-h-screen md:flex">
      {/* Barra superior, solo en pantallas pequeñas */}
      <div className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-bruma-200 bg-white px-4 md:hidden">
        <Logo />
        <button
          type="button"
          onClick={() => setMenuAbierto((v) => !v)}
          aria-expanded={menuAbierto}
          aria-controls="menu-principal"
          className="inline-flex h-9 items-center gap-2 rounded-md border border-bruma-300 px-3 text-sm font-medium text-tinta"
        >
          <svg viewBox="0 0 16 16" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true">
            {menuAbierto ? <path d="m4 4 8 8m0-8-8 8" /> : <path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" />}
          </svg>
          Menú
        </button>
      </div>

      <aside
        id="menu-principal"
        className={`${menuAbierto ? 'flex' : 'hidden'} flex-col border-b border-bruma-200 bg-white md:sticky md:top-0 md:flex md:h-screen md:w-64 md:shrink-0 md:border-r md:border-b-0`}
      >
        <div className="hidden h-16 items-center px-5 md:flex">
          <Logo />
        </div>
        <nav className="flex-1 overflow-y-auto px-3 pt-2 pb-4 md:pt-1" aria-label="Principal">
          {grupos.map((g) => (
            <div key={g} className="mb-5 last:mb-0">
              <div className="px-3 pb-1.5 text-xs font-medium text-tenue">{g}</div>
              <ul className="space-y-px">
                {opciones
                  .filter((o) => o.grupo === g)
                  .map((o) => (
                    <li key={o.ruta}>
                      <NavLink
                        to={o.ruta}
                        end
                        onClick={() => setMenuAbierto(false)}
                        className={({ isActive }) =>
                          `relative flex h-8 items-center rounded-md px-3 text-sm transition-colors ${
                            isActive
                              ? 'bg-manglar-50 font-medium text-manglar-900 before:absolute before:top-1.5 before:bottom-1.5 before:left-0 before:w-[3px] before:rounded-full before:bg-manglar-600'
                              : 'text-tinta/75 hover:bg-bruma-50 hover:text-tinta'
                          }`
                        }
                      >
                        {o.etiqueta}
                      </NavLink>
                    </li>
                  ))}
              </ul>
            </div>
          ))}
        </nav>
        <div className="flex items-center gap-3 border-t border-bruma-200 px-4 py-4">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-manglar-100 text-[0.8125rem] font-semibold text-manglar-800" aria-hidden="true">
            {iniciales(sesion?.nombre)}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-medium text-tinta">{sesion?.nombre}</div>
            <div className="truncate text-xs text-tenue">
              {rol}
              {sesion?.ciudad ? `, ${sesion.ciudad}` : ''}
            </div>
          </div>
          <button
            onClick={salir}
            title="Cerrar sesión"
            className="inline-flex h-8 shrink-0 items-center rounded-md px-2 text-[0.8125rem] font-medium text-tenue transition-colors hover:bg-bruma-50 hover:text-tinta"
          >
            Salir
          </button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 md:px-10 md:py-9">
        <div className="mx-auto max-w-[1320px]">
          <Outlet />
        </div>
      </main>
    </div>
  )
}

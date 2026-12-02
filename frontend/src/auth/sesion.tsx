import { useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { alExpirarSesion, api, fijarToken } from '../api/cliente'

export type Sesion = {
  token: string
  username: string
  nombre: string
  rol: string
  ciudad: string | null
  id_cliente: number | null
  permisos: string[]
}

type ContextoSesion = {
  sesion: Sesion | null
  iniciar: (username: string, contrasena: string) => Promise<void>
  salir: () => void
  puede: (permiso: string) => boolean
}

const Contexto = createContext<ContextoSesion | null>(null)
const CLAVE = 'manglar.sesion'

function leerGuardada(): Sesion | null {
  try {
    const crudo = sessionStorage.getItem(CLAVE)
    return crudo ? (JSON.parse(crudo) as Sesion) : null
  } catch {
    return null
  }
}

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [sesion, setSesion] = useState<Sesion | null>(() => {
    const s = leerGuardada()
    fijarToken(s?.token ?? null)
    return s
  })

  // La caché de consultas es por usuario: se vacía al entrar y al salir para que un usuario nunca vea datos del anterior.
  const consultas = useQueryClient()

  const salir = useCallback(() => {
    fijarToken(null)
    consultas.clear()
    setSesion(null)
    try {
      sessionStorage.removeItem(CLAVE)
    } catch {
      /* almacenamiento no disponible */
    }
  }, [consultas])

  useEffect(() => alExpirarSesion(salir), [salir])

  const iniciar = useCallback(async (username: string, contrasena: string) => {
    const s = await api.post<Sesion>('/api/v1/auth/login', { username, contrasena })
    fijarToken(s.token)
    consultas.clear()
    setSesion(s)
    try {
      sessionStorage.setItem(CLAVE, JSON.stringify(s))
    } catch {
      /* almacenamiento no disponible */
    }
  }, [consultas])

  const valor = useMemo<ContextoSesion>(
    () => ({ sesion, iniciar, salir, puede: (p) => !!sesion?.permisos.includes(p) }),
    [sesion, iniciar, salir],
  )
  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}

export function useSesion() {
  const c = useContext(Contexto)
  if (!c) throw new Error('useSesion fuera de ProveedorSesion')
  return c
}

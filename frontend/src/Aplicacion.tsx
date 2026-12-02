import { Navigate, Route, Routes } from 'react-router-dom'
import { useSesion } from './auth/sesion'
import { Marco } from './layout/Marco'
import { Inicio } from './paginas/Inicio'
import { Login } from './paginas/Login'

export function Aplicacion() {
  const { sesion } = useSesion()
  if (!sesion) return <Login />

  return (
    <Routes>
      <Route element={<Marco />}>
        <Route index element={<Inicio />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

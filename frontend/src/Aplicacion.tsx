import type { ReactNode } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useSesion } from './auth/sesion'
import { Marco } from './layout/Marco'
import { AbrirCuentaPortal } from './paginas/cliente/AbrirCuentaPortal'
import { ConstituirCDT } from './paginas/cliente/ConstituirCDT'
import { MisProductos } from './paginas/cliente/MisProductos'
import { Movimientos } from './paginas/cliente/Movimientos'
import { PagarPSE, Transferir } from './paginas/cliente/Transferir'
import { Alertas } from './paginas/control/Alertas'
import { Auditoria } from './paginas/control/Auditoria'
import { Contabilidad } from './paginas/control/Contabilidad'
import { TableroBI } from './paginas/control/Tablero'
import { BandejaCreditos } from './paginas/credito/BandejaCreditos'
import { DetalleCredito } from './paginas/credito/DetalleCredito'
import { SolicitarCredito } from './paginas/credito/SolicitarCredito'
import { CarteraCobranza, Plataforma, Reportes, Usuarios } from './paginas/gobierno/Gobierno'
import { Inicio } from './paginas/Inicio'
import { Login } from './paginas/Login'
import { Caja } from './paginas/oficina/Caja'
import { Clientes } from './paginas/oficina/Clientes'
import { FichaCliente } from './paginas/oficina/FichaCliente'
import { VincularCliente } from './paginas/oficina/VincularCliente'

/** Si el rol no tiene el permiso de la pantalla, vuelve a Inicio. El backend igual rechaza la petición (403). */
function ConPermiso({ permiso, children }: { permiso: string; children: ReactNode }) {
  const { puede } = useSesion()
  return puede(permiso) ? children : <Navigate to="/" replace />
}

const p = (permiso: string, elemento: ReactNode) => <ConPermiso permiso={permiso}>{elemento}</ConPermiso>

export function Aplicacion() {
  const { sesion } = useSesion()
  const { pathname } = useLocation()
  if (!sesion) {
    // Al cerrar sesión (o expirar) se vuelve a la raíz: el siguiente usuario siempre entra por Inicio.
    return pathname === '/' ? <Login /> : <Navigate to="/" replace />
  }

  return (
    <Routes>
      <Route element={<Marco />}>
        <Route index element={<Inicio />} />
        <Route path="mis-productos" element={p('VER_PRODUCTOS_PROPIOS', <MisProductos />)} />
        <Route path="abrir-cuenta" element={p('ABRIR_PRODUCTOS', <AbrirCuentaPortal />)} />
        <Route path="transferencias" element={p('OPERAR_CANAL_DIGITAL', <Transferir />)} />
        <Route path="pagos" element={p('OPERAR_CANAL_DIGITAL', <PagarPSE />)} />
        <Route path="cuentas/:numero" element={<Movimientos />} />
        <Route path="clientes" element={p('VER_CLIENTES', <Clientes />)} />
        <Route path="clientes/nuevo" element={p('GESTIONAR_CLIENTES', <VincularCliente />)} />
        <Route path="clientes/:id" element={<FichaCliente />} />
        <Route path="caja" element={p('OPERAR_CAJA', <Caja />)} />
        <Route path="cdt" element={p('ABRIR_PRODUCTOS', <ConstituirCDT />)} />
        <Route path="credito/solicitar" element={p('SOLICITAR_CREDITO', <SolicitarCredito />)} />
        <Route path="simulador" element={p('GESTIONAR_CLIENTES', <SolicitarCredito />)} />
        <Route path="creditos" element={p('EVALUAR_CREDITO', <BandejaCreditos />)} />
        <Route path="creditos/:id" element={<DetalleCredito />} />
        <Route path="tablero" element={p('VER_BI', <TableroBI />)} />
        <Route path="contabilidad" element={p('VER_CONTABILIDAD', <Contabilidad />)} />
        <Route path="alertas" element={p('GESTIONAR_RIESGOS', <Alertas />)} />
        <Route path="auditoria" element={p('VER_AUDITORIA', <Auditoria />)} />
        <Route path="cartera" element={p('GESTIONAR_CARTERA', <CarteraCobranza />)} />
        <Route path="reportes" element={p('GENERAR_REPORTES', <Reportes />)} />
        <Route path="usuarios" element={p('GESTIONAR_USUARIOS', <Usuarios />)} />
        <Route path="plataforma" element={p('ADMINISTRAR_INFRAESTRUCTURA', <Plataforma />)} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

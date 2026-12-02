import { Navigate, Route, Routes } from 'react-router-dom'
import { useSesion } from './auth/sesion'
import { Marco } from './layout/Marco'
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

export function Aplicacion() {
  const { sesion } = useSesion()
  if (!sesion) return <Login />

  return (
    <Routes>
      <Route element={<Marco />}>
        <Route index element={<Inicio />} />
        <Route path="mis-productos" element={<MisProductos />} />
        <Route path="transferencias" element={<Transferir />} />
        <Route path="pagos" element={<PagarPSE />} />
        <Route path="cuentas/:numero" element={<Movimientos />} />
        <Route path="clientes" element={<Clientes />} />
        <Route path="clientes/nuevo" element={<VincularCliente />} />
        <Route path="clientes/:id" element={<FichaCliente />} />
        <Route path="caja" element={<Caja />} />
        <Route path="cdt" element={<ConstituirCDT />} />
        <Route path="credito/solicitar" element={<SolicitarCredito />} />
        <Route path="simulador" element={<SolicitarCredito />} />
        <Route path="creditos" element={<BandejaCreditos />} />
        <Route path="creditos/:id" element={<DetalleCredito />} />
        <Route path="tablero" element={<TableroBI />} />
        <Route path="contabilidad" element={<Contabilidad />} />
        <Route path="alertas" element={<Alertas />} />
        <Route path="auditoria" element={<Auditoria />} />
        <Route path="cartera" element={<CarteraCobranza />} />
        <Route path="reportes" element={<Reportes />} />
        <Route path="usuarios" element={<Usuarios />} />
        <Route path="plataforma" element={<Plataforma />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

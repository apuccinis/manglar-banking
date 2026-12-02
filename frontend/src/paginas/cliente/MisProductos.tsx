import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { Notificacion, Posicion } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Boton, Cargando, Estado, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, fecha, fechaHora, porcentaje, texto } from '../../ui/formato'

export function useProductos(idCliente: number | null | undefined) {
  return useQuery({
    queryKey: ['productos', idCliente],
    queryFn: () => api.get<Posicion>(`/api/v1/clientes/${idCliente}/productos`),
    enabled: !!idCliente,
  })
}

export function TablaProductos({ p, enlaceCuenta }: { p: Posicion; enlaceCuenta: (numero: string) => string }) {
  return (
    <div className="space-y-6">
      <Tarjeta titulo="Cuentas de depósito">
        <Tabla
          filas={p.cuentas}
          clave={(c) => c.id_cuenta}
          vacio="Sin cuentas."
          columnas={[
            {
              titulo: 'Cuenta',
              celda: (c) => (
                <Link className="font-medium text-manglar-700 underline-offset-2 hover:underline" to={enlaceCuenta(c.numero_cuenta)}>
                  {texto(c.tipo)} · <span className="cifra">{c.numero_cuenta}</span>
                </Link>
              ),
            },
            { titulo: 'Estado', celda: (c) => <Estado valor={c.estado} /> },
            { titulo: 'Sobregiro', celda: (c) => <span className="cifra">{Number(c.cupo_sobregiro) > 0 ? cop(c.cupo_sobregiro) : '—'}</span>, derecha: true },
            { titulo: 'Saldo disponible', celda: (c) => <span className="cifra font-medium">{cop(c.saldo_disponible)}</span>, derecha: true },
          ]}
        />
      </Tarjeta>
      <div className="grid gap-6 lg:grid-cols-2">
        <Tarjeta titulo="CDT">
          <Tabla
            filas={p.cdts}
            clave={(c) => c.id_cdt}
            vacio="Sin CDT."
            columnas={[
              { titulo: 'Monto', celda: (c) => <span className="cifra">{cop(c.monto)}</span> },
              { titulo: 'Tasa', celda: (c) => `${porcentaje(c.tasa_ea)} EA` },
              { titulo: 'Vence', celda: (c) => fecha(c.fecha_vencimiento) },
              { titulo: 'Estado', celda: (c) => <Estado valor={c.estado} /> },
            ]}
          />
        </Tarjeta>
        <Tarjeta titulo="Créditos">
          <Tabla
            filas={p.creditos}
            clave={(c) => c.id_credito}
            vacio="Sin créditos."
            columnas={[
              {
                titulo: 'Crédito',
                celda: (c) => (
                  <Link className="font-medium text-manglar-700 underline-offset-2 hover:underline" to={`/creditos/${c.id_credito}`}>
                    #{c.id_credito} · {texto(c.linea)}
                  </Link>
                ),
              },
              { titulo: 'Saldo capital', celda: (c) => <span className="cifra">{cop(c.saldo_capital)}</span>, derecha: true },
              { titulo: 'Estado', celda: (c) => <Estado valor={c.estado} /> },
            ]}
          />
        </Tarjeta>
      </div>
    </div>
  )
}

export function MisProductos() {
  const { sesion } = useSesion()
  const productos = useProductos(sesion?.id_cliente)
  const notificaciones = useQuery({
    queryKey: ['notificaciones', sesion?.id_cliente],
    queryFn: () => api.get<Notificacion[]>('/api/v1/notificaciones?limite=8'),
  })

  return (
    <>
      <Titulo
        sub={productos.data ? `${productos.data.cliente.tipo_documento} ${productos.data.cliente.numero_documento}` : undefined}
        acciones={
          <Link to="/abrir-cuenta">
            <Boton variante="secundario">Abrir cuenta</Boton>
          </Link>
        }
      >
        Mis productos
      </Titulo>
      {!productos.data ? (
        <Cargando />
      ) : (
        <>
          <div className="mb-6 rounded-[10px] bg-manglar-900 px-6 pt-5 pb-6 text-white">
            <div className="text-sm text-manglar-100/80">Saldo total en cuentas</div>
            <div className="cifra mt-1.5 text-[2.5rem] leading-none font-semibold">{cop(productos.data.saldo_total_cuentas)}</div>
          </div>
          <TablaProductos p={productos.data} enlaceCuenta={(n) => `/cuentas/${n}`} />
        </>
      )}
      <Tarjeta titulo="Notificaciones recientes" className="mt-6">
        {!notificaciones.data ? (
          <Cargando />
        ) : notificaciones.data.length === 0 ? (
          <p className="text-sm text-tenue">Sin notificaciones.</p>
        ) : (
          <ul className="-my-2 divide-y divide-bruma-100 text-sm">
            {notificaciones.data.map((n, i) => (
              <li key={i} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-2.5">
                <span>
                  <span className="mr-2 inline-block rounded bg-bruma-100 px-1.5 py-0.5 text-[0.6875rem] font-semibold text-tenue">{n.canal}</span>
                  {n.mensaje}
                </span>
                <span className="cifra text-xs text-tenue">{fechaHora(n.fecha_hora)}</span>
              </li>
            ))}
          </ul>
        )}
      </Tarjeta>
    </>
  )
}

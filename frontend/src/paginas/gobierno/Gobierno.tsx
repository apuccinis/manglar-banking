// Pantallas de gobierno: cartera y cobranza (UC-011), reportes (UC-014), usuarios (UC-015),
// plataforma y respaldos (UC-016, UC-017) y canales (UC-020).
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { Cliente, Credito } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Cifra, Entrada, Estado, Selector, Tabla, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, ETIQUETAS_ROL, fechaHora, texto } from '../../ui/formato'
import { CIUDADES } from '../oficina/Clientes'

type Cartera = {
  total_vigente: string
  rangos: { rango: string; creditos: number; saldo_capital: string }[]
  en_mora: { credito: Credito; cliente: Cliente; cuotas_vencidas: number; valor_vencido: string }[]
}

export function CarteraCobranza() {
  const q = useQuery({ queryKey: ['cartera'], queryFn: () => api.get<Cartera>('/api/v1/cartera') })
  const cobrar = useMutation({ mutationFn: (id: number) => api.post<{ mensaje: string }>(`/api/v1/cartera/${id}/cobranza`, { nota: 'Recordatorio enviado desde la bandeja de cobranza' }) })
  const c = q.data
  return (
    <>
      <Titulo sub="Cartera vigente por rangos de mora: 1–30, 31–60, 61–90 y más de 90 días. La mora la recalcula el cierre diario.">Cartera y cobranza</Titulo>
      <Aviso error={q.error ?? cobrar.error} exito={cobrar.data && `Recordatorio enviado: “${cobrar.data.mensaje}”`} />
      {c && (
        <>
          <div className="my-6 grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <Cifra etiqueta="Cartera vigente" valor={cop(c.total_vigente)} />
            {c.rangos.map((r) => (
              <Cifra key={r.rango} etiqueta={r.rango === 'Al día' ? 'Al día' : `Mora ${r.rango}`} valor={cop(r.saldo_capital)} nota={`${r.creditos} créditos`} />
            ))}
          </div>
          <Tarjeta titulo={`Créditos en mora (${c.en_mora.length})`}>
            <Tabla
              filas={c.en_mora}
              clave={(m) => m.credito.id_credito}
              vacio="No hay créditos en mora."
              columnas={[
                { titulo: 'Crédito', celda: (m) => <Link className="font-medium text-manglar-700 underline-offset-2 hover:underline" to={`/creditos/${m.credito.id_credito}`}>#{m.credito.id_credito} · {texto(m.credito.linea)}</Link> },
                { titulo: 'Cliente', celda: (m) => m.cliente.nombre_razon_social },
                { titulo: 'Días de mora', celda: (m) => `${m.credito.dias_mora} (${m.credito.rango_mora})`, derecha: true },
                { titulo: 'Cuotas vencidas', celda: (m) => m.cuotas_vencidas, derecha: true },
                { titulo: 'Valor vencido', celda: (m) => <span className="cifra">{cop(m.valor_vencido)}</span>, derecha: true },
                { titulo: 'Saldo capital', celda: (m) => <span className="cifra">{cop(m.credito.saldo_capital)}</span>, derecha: true },
                { titulo: '', celda: (m) => <Boton variante="secundario" className="px-2 py-1 text-xs" onClick={() => cobrar.mutate(m.credito.id_credito)}>Enviar recordatorio</Boton> },
              ]}
            />
          </Tarjeta>
        </>
      )}
    </>
  )
}

const REPORTES: [string, string, string][] = [
  ['SFC_CAPTACIONES', 'Superfinanciera · Captaciones', 'Saldos por producto y ciudad'],
  ['SFC_CARTERA', 'Superfinanciera · Cartera', 'Saldo de capital por línea y rango de mora'],
  ['DIAN_EXOGENA', 'DIAN · Información exógena', 'Saldos por cliente al corte (simplificado)'],
]

export function Reportes() {
  const qc = useQueryClient()
  const lista = useQuery({ queryKey: ['reportes'], queryFn: () => api.get<{ archivo: string; bytes: number; modificado: string }[]>('/api/v1/reportes') })
  const generar = useMutation({
    mutationFn: (tipo: string) => api.post<{ archivo: string; filas: number }>(`/api/v1/reportes/${tipo}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['reportes'] }),
  })
  return (
    <>
      <Titulo sub="Formatos simplificados e ilustrativos. Se escriben como CSV en backend/salidas/reportes/.">Informes regulatorios</Titulo>
      <div className="mb-6 grid gap-4 md:grid-cols-3">
        {REPORTES.map(([tipo, nombre, desc]) => (
          <Tarjeta key={tipo} titulo={nombre}>
            <p className="mb-4 text-sm text-tenue">{desc}</p>
            <Boton onClick={() => generar.mutate(tipo)} disabled={generar.isPending}>Generar CSV</Boton>
          </Tarjeta>
        ))}
      </div>
      <Aviso error={generar.error} exito={generar.data && `Generado ${generar.data.archivo} (${generar.data.filas} filas).`} />
      <Tarjeta titulo="Archivos generados" className="mt-6">
        <Tabla
          filas={lista.data}
          clave={(a) => a.archivo}
          vacio="Aún no se han generado informes."
          columnas={[
            { titulo: 'Archivo', celda: (a) => <span className="font-mono text-[0.75rem]">{a.archivo}</span> },
            { titulo: 'Tamaño', celda: (a) => `${(a.bytes / 1024).toFixed(1)} KB`, derecha: true },
            { titulo: 'Generado', celda: (a) => fechaHora(a.modificado) },
          ]}
        />
      </Tarjeta>
    </>
  )
}

type Usuario = { id_usuario: number; username: string; nombre: string; rol: string; ciudad: string | null; id_cliente: number | null; activo: boolean }
const ROLES = Object.keys(ETIQUETAS_ROL)

export function Usuarios() {
  const qc = useQueryClient()
  const { sesion } = useSesion()
  const lista = useQuery({ queryKey: ['usuarios'], queryFn: () => api.get<Usuario[]>('/api/v1/usuarios') })
  const [f, setF] = useState({ username: '', nombre: '', rol: 'CAJERO', ciudad: 'Bogotá', contrasena_inicial: '', id_cliente: '' })
  const refrescar = () => qc.invalidateQueries({ queryKey: ['usuarios'] })
  const crear = useMutation({
    mutationFn: () => api.post('/api/v1/usuarios', { ...f, ciudad: f.ciudad || null, id_cliente: f.id_cliente ? Number(f.id_cliente) : null }),
    onSuccess: () => {
      refrescar()
      setF((x) => ({ ...x, username: '', nombre: '', contrasena_inicial: '' }))
    },
  })
  const actualizar = useMutation({ mutationFn: ({ id, cuerpo }: { id: number; cuerpo: object }) => api.patch(`/api/v1/usuarios/${id}`, cuerpo), onSuccess: refrescar })
  const cambiar = (k: keyof typeof f) => (e: { target: { value: string } }) => setF((x) => ({ ...x, [k]: e.target.value }))

  return (
    <>
      <Titulo sub="Control de acceso basado en roles (RBAC). En el caso real, un IdP corporativo con MFA.">Identidades y accesos</Titulo>
      <Tarjeta titulo="Nuevo usuario" className="mb-6">
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <Campo etiqueta="Usuario"><Entrada value={f.username} onChange={cambiar('username')} /></Campo>
          <Campo etiqueta="Nombre"><Entrada value={f.nombre} onChange={cambiar('nombre')} /></Campo>
          <Campo etiqueta="Rol"><Selector value={f.rol} onChange={cambiar('rol')} opciones={ROLES.map((r) => [r, ETIQUETAS_ROL[r]] as [string, string])} /></Campo>
          <Campo etiqueta="Ciudad"><Selector value={f.ciudad} onChange={cambiar('ciudad')} opciones={[['', '—'], ...CIUDADES.map((c) => [c, c] as [string, string])]} /></Campo>
          {f.rol.startsWith('CLIENTE') && <Campo etiqueta="Id cliente"><Entrada type="number" value={f.id_cliente} onChange={cambiar('id_cliente')} /></Campo>}
          <Campo etiqueta="Contraseña inicial"><Entrada type="password" value={f.contrasena_inicial} onChange={cambiar('contrasena_inicial')} autoComplete="new-password" /></Campo>
        </div>
        <div className="mt-4 flex items-center gap-3">
          <Boton onClick={() => crear.mutate()} disabled={crear.isPending}>Crear usuario</Boton>
          <Aviso error={crear.error} />
        </div>
      </Tarjeta>
      <Aviso error={actualizar.error} />
      <Tarjeta titulo={`${lista.data?.length ?? ''} usuarios`}>
        <Tabla
          filas={lista.data}
          clave={(u) => u.id_usuario}
          columnas={[
            { titulo: 'Usuario', celda: (u) => <span className="text-[0.8125rem] text-tenue">{u.username}</span> },
            { titulo: 'Nombre', celda: (u) => u.nombre },
            {
              titulo: 'Rol',
              celda: (u) => (
                <Selector className="py-1 text-xs" value={u.rol} disabled={u.username === sesion?.username} onChange={(e) => actualizar.mutate({ id: u.id_usuario, cuerpo: { rol: e.target.value } })} opciones={ROLES.map((r) => [r, ETIQUETAS_ROL[r]] as [string, string])} />
              ),
            },
            { titulo: 'Ciudad', celda: (u) => u.ciudad ?? '—' },
            { titulo: 'Estado', celda: (u) => <Estado valor={u.activo ? 'ACTIVA' : 'INACTIVA'} /> },
            {
              titulo: '',
              celda: (u) =>
                u.username !== sesion?.username && (
                  <Boton variante="fantasma" className="px-2 py-1 text-xs" onClick={() => actualizar.mutate({ id: u.id_usuario, cuerpo: { activo: !u.activo } })}>
                    {u.activo ? 'Desactivar' : 'Activar'}
                  </Boton>
                ),
            },
          ]}
        />
      </Tarjeta>
    </>
  )
}

type EstadoPlataforma = {
  estado: string
  uptime_segundos: number
  python: string
  base_datos: { motor: string; latencia_ms: number; modo_journal: string | null; tamano_bytes: number | null; filas_por_tabla: Record<string, number> }
  bus_eventos: Record<string, string[]>
  almacenamiento: Record<string, number>
  equivalencias_cloud: { capa: string; prototipo: string; caso_real: string }[]
}
type Canal = { codigo: string; nombre: string; habilitado: boolean }

export function Plataforma() {
  const qc = useQueryClient()
  const estado = useQuery({ queryKey: ['estado'], queryFn: () => api.get<EstadoPlataforma>('/api/v1/plataforma/estado') })
  const respaldos = useQuery({ queryKey: ['respaldos'], queryFn: () => api.get<{ nombre: string; bytes: number; creado: string }[]>('/api/v1/plataforma/respaldos') })
  const canales = useQuery({ queryKey: ['canales'], queryFn: () => api.get<Canal[]>('/api/v1/canales') })
  const [etiqueta, setEtiqueta] = useState('')
  const refrescar = () => qc.invalidateQueries()
  const respaldar = useMutation({ mutationFn: () => api.post('/api/v1/plataforma/respaldos', { etiqueta }), onSuccess: refrescar })
  const restaurar = useMutation({ mutationFn: (nombre: string) => api.post<{ respaldo: string; auditoria_previa_exportada: string }>(`/api/v1/plataforma/respaldos/${nombre}/restauracion`), onSuccess: refrescar })
  const canal = useMutation({ mutationFn: (c: Canal) => api.patch(`/api/v1/canales/${c.codigo}`, { habilitado: !c.habilitado }), onSuccess: () => qc.invalidateQueries({ queryKey: ['canales'] }) })
  const cierre = useMutation({ mutationFn: () => api.post<{ resumen: string }>('/api/v1/batch/cierre-diario', {}), onSuccess: refrescar })
  const e = estado.data

  return (
    <>
      <Titulo sub="Estado del prototipo y su equivalente en la arquitectura AWS del Grupo 5 (Figura 5).">Infraestructura y operación</Titulo>
      <Aviso error={estado.error ?? respaldar.error ?? restaurar.error ?? canal.error ?? cierre.error} />
      {e && (
        <div className="my-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Cifra etiqueta="Servicio" valor={e.estado} nota={`Python ${e.python} · ${Math.floor(e.uptime_segundos / 60)} min en línea`} />
          <Cifra etiqueta="Base de datos" valor={e.base_datos.motor} nota={`${e.base_datos.latencia_ms} ms · journal ${e.base_datos.modo_journal ?? '—'}`} />
          <Cifra etiqueta="Tamaño BD" valor={e.base_datos.tamano_bytes ? `${(e.base_datos.tamano_bytes / 1048576).toFixed(1)} MB` : 'en memoria'} />
          <Cifra etiqueta="Archivos generados" valor={Object.values(e.almacenamiento).reduce((a, b) => a + b, 0)} nota={Object.entries(e.almacenamiento).map(([k, n]) => `${k} ${n}`).join(' · ')} />
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <Tarjeta titulo="Canales digitales (UC-020)">
          <p className="mb-3 text-sm text-tenue">Un canal deshabilitado rechaza las operaciones que llegan por él.</p>
          <Tabla
            filas={canales.data}
            clave={(c) => c.codigo}
            columnas={[
              { titulo: 'Canal', celda: (c) => <span><span className="font-medium">{c.nombre}</span> <span className="text-xs font-medium text-tenue">{c.codigo}</span></span> },
              { titulo: 'Estado', celda: (c) => <Estado valor={c.habilitado ? 'ACTIVA' : 'INACTIVA'} /> },
              { titulo: '', celda: (c) => <Boton variante="secundario" className="px-2 py-1 text-xs" onClick={() => canal.mutate(c)}>{c.habilitado ? 'Deshabilitar' : 'Habilitar'}</Boton> },
            ]}
          />
        </Tarjeta>
        <Tarjeta titulo="Respaldo y recuperación (UC-017)">
          <div className="mb-4 flex flex-wrap items-end gap-2">
            <Campo etiqueta="Etiqueta"><Entrada value={etiqueta} onChange={(ev) => setEtiqueta(ev.target.value)} placeholder="antes-demo" maxLength={30} /></Campo>
            <Boton onClick={() => respaldar.mutate()} disabled={respaldar.isPending}>Crear respaldo</Boton>
          </div>
          {restaurar.data && <Aviso exito={`Restaurado ${restaurar.data.respaldo}. La auditoría previa quedó en ${restaurar.data.auditoria_previa_exportada}.`} />}
          <Tabla
            filas={respaldos.data}
            clave={(r) => r.nombre}
            vacio="Sin respaldos."
            columnas={[
              { titulo: 'Respaldo', celda: (r) => <span className="font-mono text-[0.75rem]">{r.nombre}</span> },
              { titulo: 'Tamaño', celda: (r) => `${(r.bytes / 1048576).toFixed(1)} MB`, derecha: true },
              { titulo: '', celda: (r) => <Boton variante="fantasma" className="px-2 py-1 text-xs" onClick={() => restaurar.mutate(r.nombre)} disabled={restaurar.isPending}>Restaurar</Boton> },
            ]}
          />
        </Tarjeta>
        <Tarjeta titulo="Cierre diario (batch)">
          <p className="mb-3 text-sm text-tenue">Causa intereses de ahorro, liquida CDT vencidos y recalcula la mora. También: <code className="rounded bg-bruma-100 px-1 py-0.5 font-mono text-[0.75rem] text-tinta">python -m app.infraestructura.cierre_diario</code></p>
          <Boton onClick={() => cierre.mutate()} disabled={cierre.isPending}>{cierre.isPending ? 'Ejecutando…' : 'Ejecutar cierre de hoy'}</Boton>
          {cierre.data && <pre className="mt-4 whitespace-pre-wrap rounded-md border border-bruma-200 bg-bruma-50 p-3 font-mono text-[0.75rem] leading-relaxed">{cierre.data.resumen}</pre>}
        </Tarjeta>
        <Tarjeta titulo="Del prototipo al caso real">
          <Tabla
            filas={e?.equivalencias_cloud}
            clave={(x) => x.capa}
            columnas={[
              { titulo: 'Capa', celda: (x) => <span className="font-medium">{x.capa}</span> },
              { titulo: 'Prototipo', celda: (x) => <span className="text-xs">{x.prototipo}</span> },
              { titulo: 'AWS (Grupo 5)', celda: (x) => <span className="text-xs">{x.caso_real}</span> },
            ]}
          />
        </Tarjeta>
        {e && (
          <Tarjeta titulo="Bus de eventos (simula Amazon MSK)" className="lg:col-span-2">
            <div className="grid gap-2 text-sm sm:grid-cols-2">
              {Object.entries(e.bus_eventos).map(([ev, consumidores]) => (
                <div key={ev} className="rounded-md bg-bruma-50 px-3 py-2"><div className="font-mono text-[0.75rem] text-manglar-800">{ev === '*' ? 'todos los eventos' : ev}</div><div className="mt-0.5 text-[0.8125rem] text-tenue">{consumidores.join(', ')}</div></div>
              ))}
            </div>
            <div className="mt-4 text-xs text-tenue">
              Filas por tabla: {Object.entries(e.base_datos.filas_por_tabla).map(([t, n]) => `${t} ${n}`).join(' · ')}
            </div>
          </Tarjeta>
        )}
      </div>
    </>
  )
}

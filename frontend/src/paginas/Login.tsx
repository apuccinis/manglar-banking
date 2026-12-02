import { useState, type FormEvent } from 'react'
import { useSesion } from '../auth/sesion'
import { Logo } from '../layout/Marco'
import { Aviso, Boton, Campo, Entrada } from '../ui/componentes'

const DEMO = [
  ['cliente.personal', 'Cliente personal'],
  ['cliente.empresa', 'Cliente corporativo'],
  ['asesor.bogota', 'Asesor'],
  ['cajero.bogota', 'Cajero'],
  ['analista.bogota', 'Analista de crédito'],
  ['gerente.bogota', 'Gerente de oficina'],
  ['gerente.medellin', 'Gerente Medellín'],
  ['director.financiero', 'Director financiero'],
  ['oficial.riesgos', 'Oficial de riesgos'],
  ['oficial.seguridad', 'Oficial de seguridad'],
  ['auditor', 'Auditor'],
  ['admin.ti', 'Administrador de TI'],
]

export function Login() {
  const { iniciar } = useSesion()
  const [username, setUsername] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      await iniciar(username, contrasena)
    } catch (err) {
      setError(err)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="grid min-h-screen md:grid-cols-[1.1fr_1fr]">
      <div className="relative hidden overflow-hidden bg-manglar-950 p-12 text-arena-100 md:flex md:flex-col md:justify-between">
        <Logo claro />
        <div>
          <p className="font-display text-5xl leading-[1.05] font-semibold text-arena-50">
            Raíces firmes
            <br />
            para tu dinero.
          </p>
          <p className="mt-5 max-w-md text-sm text-arena-200/80">
            Prototipo del ERP Bancario Integral Cloud — Grupo 5, Diseño de Software 1. Banco ficticio; datos de prueba.
          </p>
        </div>
        <div className="text-xs text-manglar-300/70">Bogotá · Medellín · Cali · Barranquilla · Bucaramanga</div>
        <svg className="pointer-events-none absolute -right-24 -bottom-10 h-[28rem] w-[28rem] text-manglar-800/50" viewBox="0 0 200 200" fill="none" stroke="currentColor" strokeWidth="2.2">
          <path d="M100 20c-30 22-46 48-46 78h92c0-30-16-56-46-78Z" />
          <path d="M100 98v50M100 148l-34 30M100 148l34 30M100 126l-22 22M100 126l22 22M100 160l-12 24M100 160l12 24" strokeLinecap="round" />
        </svg>
      </div>

      <div className="flex items-center justify-center px-4 py-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 md:hidden">
            <Logo />
          </div>
          <h1 className="font-display text-3xl font-semibold text-manglar-950">Ingresar</h1>
          <p className="mt-1 text-sm text-manglar-800/70">Usa uno de los usuarios demo. Contraseña: Demo2026!</p>
          <form onSubmit={enviar} className="mt-6 space-y-4">
            <Campo etiqueta="Usuario">
              <Entrada value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
            </Campo>
            <Campo etiqueta="Contraseña">
              <Entrada type="password" value={contrasena} onChange={(e) => setContrasena(e.target.value)} autoComplete="current-password" required />
            </Campo>
            <Aviso error={error} />
            <Boton type="submit" disabled={enviando} className="w-full">
              {enviando ? 'Ingresando…' : 'Ingresar'}
            </Boton>
          </form>
          <div className="mt-8">
            <div className="mb-2 text-xs font-medium uppercase tracking-wide text-manglar-800/60">Usuarios demo</div>
            <div className="flex flex-wrap gap-1.5">
              {DEMO.map(([u, r]) => (
                <button
                  key={u}
                  type="button"
                  title={u}
                  onClick={() => {
                    setUsername(u)
                    setContrasena('Demo2026!')
                  }}
                  className="rounded-full border border-arena-200 bg-white px-2.5 py-1 text-xs text-manglar-900 hover:border-manglar-500"
                >
                  {r}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

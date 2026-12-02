import { useState, type FormEvent } from 'react'
import { useSesion } from '../auth/sesion'
import { Logo } from '../layout/Marco'
import { Aviso, Boton, Campo, Entrada } from '../ui/componentes'

// Usuarios demo agrupados por canal de entrada (diagrama general): portal, oficina y backoffice.
const DEMO: [string, string, string][] = [
  ['cliente.personal', 'Cliente personal', 'Portal del cliente'],
  ['cliente.empresa', 'Cliente corporativo', 'Portal del cliente'],
  ['asesor.bogota', 'Asesor', 'Oficina'],
  ['cajero.bogota', 'Cajero', 'Oficina'],
  ['analista.bogota', 'Analista de crédito', 'Oficina'],
  ['gerente.bogota', 'Gerente de oficina', 'Oficina'],
  ['gerente.medellin', 'Gerente Medellín', 'Oficina'],
  ['director.financiero', 'Director financiero', 'Backoffice'],
  ['oficial.riesgos', 'Oficial de riesgos', 'Backoffice'],
  ['oficial.seguridad', 'Oficial de seguridad', 'Backoffice'],
  ['auditor', 'Auditor', 'Backoffice'],
  ['admin.ti', 'Administrador de TI', 'Backoffice'],
]
const GRUPOS_DEMO = [...new Set(DEMO.map(([, , g]) => g))]

/** Raíces de mangle sobre la línea de agua, con su reflejo. Puramente decorativo. */
function Raices() {
  const agua = 170
  // [x, ancho de copa, centro de la copa (y), arranque de las raíces (y)]
  const arboles: [number, number, number, number][] = [
    [64, 40, 104, 136],
    [178, 58, 80, 128],
    [300, 36, 110, 140],
    [424, 52, 88, 132],
    [548, 42, 102, 138],
  ]
  // Raíces zancudas: salen del tronco a distintas alturas y bajan en arco hasta el agua. Asimétricas a propósito.
  const ramas = [
    [-0.95, -0.5, -0.15, 0.35, 0.8],
    [-0.85, -0.45, 0.1, 0.5, 1],
    [-0.9, -0.3, 0.25, 0.75],
    [-1, -0.6, -0.2, 0.3, 0.7],
    [-0.8, -0.35, 0.2, 0.6, 0.95],
  ]
  const raices = arboles
    .map(([x, w, c, base], i) =>
      [
        `M${x} ${c + w * 0.25}V${base + 6}`,
        ...ramas[i].map((k) => {
          const salida = base - Math.abs(k) * 12
          return `M${x} ${salida}C${x + k * w * 0.4} ${salida - 6} ${x + k * w * 0.9} ${salida + (agua - salida) * 0.3} ${x + k * w * 1.05} ${agua}`
        }),
      ].join(''),
    )
    .join('')
  const copas = arboles.flatMap(([x, w, c]) => [
    [x - w * 0.55, c + 5, w * 0.42],
    [x, c, w * 0.55],
    [x + w * 0.55, c + 4, w * 0.44],
    [x - w * 0.22, c - w * 0.32, w * 0.4],
    [x + w * 0.3, c - w * 0.26, w * 0.38],
  ])
  const dibujo = (
    <>
      <g fill="#1c5e50">
        {copas.map(([cx, cy, r], i) => (
          <circle key={i} cx={cx} cy={cy} r={r} />
        ))}
      </g>
      <path d={raices} fill="none" stroke="#8cc5b2" strokeOpacity=".75" strokeWidth="1.3" strokeLinecap="round" />
    </>
  )
  return (
    <svg viewBox="0 0 600 240" preserveAspectRatio="xMidYMax meet" className="pointer-events-none absolute inset-x-0 bottom-0 w-full" aria-hidden="true">
      <defs>
        <linearGradient id="desvanecer" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity=".5" />
          <stop offset=".8" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
        <mask id="reflejo" maskUnits="userSpaceOnUse" x="0" y={agua} width="600" height={240 - agua}>
          <rect x="0" y={agua} width="600" height={240 - agua} fill="url(#desvanecer)" />
        </mask>
      </defs>
      {dibujo}
      <g mask="url(#reflejo)">
        <g transform={`translate(0 ${agua * 2}) scale(1 -1)`}>{dibujo}</g>
      </g>
      <path d={`M0 ${agua}H600`} stroke="#8cc5b2" strokeOpacity=".8" strokeWidth="1" />
      <path d={`M40 ${agua + 14}h60M210 ${agua + 22}h90M380 ${agua + 12}h50M480 ${agua + 28}h70`} stroke="#8cc5b2" strokeOpacity=".25" strokeWidth="1" strokeLinecap="round" />
    </svg>
  )
}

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
    <div className="grid min-h-screen md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <div className="relative hidden overflow-hidden bg-manglar-900 px-12 pt-11 pb-12 text-white md:sticky md:top-0 md:flex md:h-screen md:flex-col md:self-start">
        <Logo claro />
        <div className="mt-[14vh] max-w-md">
          <p className="font-display text-[3.25rem] leading-[1.02] font-semibold tracking-[-0.015em]">
            Raíces firmes
            <br />
            para tu dinero.
          </p>
          <p className="mt-6 max-w-sm text-[0.9375rem] leading-relaxed text-manglar-100/75">
            Prototipo del ERP Bancario Integral Cloud, Grupo 5, Diseño de Software 1. Manglar es un banco ficticio con oficinas en Bogotá, Medellín, Cali,
            Barranquilla y Bucaramanga; todos los datos son de prueba.
          </p>
        </div>
        <Raices />
      </div>

      <div className="flex justify-center px-5 py-10 sm:px-10 md:items-center md:py-12">
        <div className="w-full max-w-[26rem]">
          <div className="mb-10 md:hidden">
            <Logo />
          </div>
          <h1 className="font-display text-[2rem] leading-tight font-semibold tracking-[-0.01em] text-manglar-950">Ingresar</h1>
          <p className="mt-1.5 text-[0.9375rem] text-tenue">
            Elige un usuario demo o escríbelo. Todos usan la contraseña <span className="font-medium text-tinta">Demo2026!</span>
          </p>
          <form onSubmit={enviar} className="mt-7 space-y-4">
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

          <div className="mt-10 border-t border-bruma-200 pt-6">
            <h2 className="text-sm font-semibold text-tinta">Usuarios demo</h2>
            <div className="mt-4 space-y-5">
              {GRUPOS_DEMO.map((g) => (
                <div key={g}>
                  <div className="mb-2 text-xs font-medium text-tenue">{g}</div>
                  <div className="grid grid-cols-2 gap-2">
                    {DEMO.filter(([, , grupo]) => grupo === g).map(([u, r]) => {
                      const elegido = username === u
                      return (
                        <button
                          key={u}
                          type="button"
                          aria-pressed={elegido}
                          onClick={() => {
                            setUsername(u)
                            setContrasena('Demo2026!')
                          }}
                          className={`rounded-md border px-3 py-2 text-left transition-colors ${
                            elegido ? 'border-manglar-600 bg-manglar-50' : 'border-bruma-200 bg-white hover:border-manglar-500'
                          }`}
                        >
                          <span className="block text-[0.8125rem] leading-snug font-medium text-tinta">{r}</span>
                          <span className="block truncate text-xs text-tenue">{u}</span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

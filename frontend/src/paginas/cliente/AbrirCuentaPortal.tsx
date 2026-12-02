import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/cliente'
import type { Cuenta } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Tarjeta, Titulo } from '../../ui/componentes'
import { canalDelCliente } from './Transferir'

const OPCIONES = [
  ['AHORRO', 'Cuenta de ahorros', 'Rinde intereses que se causan a diario. El saldo nunca queda negativo.'],
  ['CORRIENTE', 'Cuenta corriente', 'Para pagos frecuentes. El cupo de sobregiro se solicita en una oficina con un asesor.'],
] as const

export function AbrirCuentaPortal() {
  const { sesion } = useSesion()
  const qc = useQueryClient()
  const [tipo, setTipo] = useState<'AHORRO' | 'CORRIENTE'>('AHORRO')
  const m = useMutation({
    mutationFn: () => api.post<Cuenta>('/api/v1/cuentas', { tipo, canal: canalDelCliente(sesion?.rol) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['productos'] }),
  })

  return (
    <>
      <Titulo sub="UC-002 / UC-003 por canal digital. La cuenta queda activa de inmediato.">Abrir una cuenta</Titulo>
      <Tarjeta className="max-w-xl">
        <div className="space-y-3">
          {OPCIONES.map(([valor, nombre, desc]) => (
            <label
              key={valor}
              className={`flex cursor-pointer gap-3 rounded-md border px-4 py-3.5 transition-colors ${tipo === valor ? 'border-manglar-600 bg-manglar-50' : 'border-bruma-200 hover:border-bruma-400'}`}
            >
              <input type="radio" name="tipo" className="mt-0.5" checked={tipo === valor} onChange={() => setTipo(valor)} />
              <span>
                <span className="block font-medium text-manglar-950">{nombre}</span>
                <span className="text-sm text-tenue">{desc}</span>
              </span>
            </label>
          ))}
        </div>
        <div className="mt-5 space-y-3">
          <Boton onClick={() => m.mutate()} disabled={m.isPending}>{m.isPending ? 'Abriendo…' : 'Abrir cuenta'}</Boton>
          <Aviso
            error={m.error}
            exito={
              m.data && (
                <>
                  Cuenta <span className="cifra">{m.data.numero_cuenta}</span> abierta.{' '}
                  <Link className="underline" to="/mis-productos">Ver mis productos</Link>
                </>
              )
            }
          />
        </div>
      </Tarjeta>
    </>
  )
}

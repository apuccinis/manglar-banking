import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/cliente'
import type { Operacion } from '../../api/tipos'
import { useSesion } from '../../auth/sesion'
import { Aviso, Boton, Campo, Entrada, Selector, Tarjeta, Titulo } from '../../ui/componentes'
import { cop } from '../../ui/formato'
import { useProductos } from './MisProductos'

export function canalDelCliente(rol: string | undefined) {
  return rol === 'CLIENTE_CORPORATIVO' ? 'CORPORATIVO' : 'WEB'
}

function SelectorCuenta({ valor, setValor }: { valor: string; setValor: (v: string) => void }) {
  const { sesion } = useSesion()
  const p = useProductos(sesion?.id_cliente)
  const opciones = (p.data?.cuentas ?? []).map((c) => [c.numero_cuenta, `${c.tipo === 'AHORRO' ? 'Ahorros' : 'Corriente'} ${c.numero_cuenta} · ${cop(c.disponible_para_retiro)}`] as [string, string])
  return <Selector value={valor} onChange={(e) => setValor(e.target.value)} opciones={[['', 'Selecciona una cuenta'], ...opciones]} required />
}

export function Transferir() {
  const { sesion } = useSesion()
  const qc = useQueryClient()
  const [destino, setDestino] = useState<'MANGLAR' | 'ACH'>('MANGLAR')
  const [origen, setOrigen] = useState('')
  const [cuentaDestino, setCuentaDestino] = useState('')
  const [banco, setBanco] = useState('Banco del Litoral')
  const [valor, setValor] = useState('')
  const [referencia, setReferencia] = useState('')

  const m = useMutation({
    mutationFn: () => {
      const canal = canalDelCliente(sesion?.rol)
      return destino === 'MANGLAR'
        ? api.post<Operacion>('/api/v1/operaciones/transferencias', { cuenta_origen: origen, cuenta_destino: cuentaDestino, valor, canal })
        : api.post<Operacion>('/api/v1/operaciones/ach', { cuenta_origen: origen, banco_destino: banco, cuenta_destino: cuentaDestino, valor, canal, referencia })
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['productos'] })
      setValor('')
    },
  })

  function enviar(e: FormEvent) {
    e.preventDefault()
    m.mutate()
  }

  return (
    <>
      <Titulo sub="Entre cuentas Manglar o a otros bancos por ACH (simulado)">Transferencias</Titulo>
      <Tarjeta className="max-w-xl">
        <div className="mb-6 inline-flex rounded-md bg-bruma-100 p-0.5 text-sm" role="group" aria-label="Destino">
          {(['MANGLAR', 'ACH'] as const).map((d) => (
            <button key={d} type="button" onClick={() => setDestino(d)} aria-pressed={destino === d} className={`rounded-[5px] px-3 py-1.5 transition-colors ${destino === d ? 'bg-white font-medium text-tinta shadow-[0_0_0_1px_var(--color-bruma-200)]' : 'text-tenue hover:text-tinta'}`}>
              {d === 'MANGLAR' ? 'A cuenta Manglar' : 'A otro banco (ACH)'}
            </button>
          ))}
        </div>
        <form onSubmit={enviar} className="space-y-4">
          <Campo etiqueta="Cuenta de origen">
            <SelectorCuenta valor={origen} setValor={setOrigen} />
          </Campo>
          {destino === 'ACH' && (
            <Campo etiqueta="Banco destino">
              <Entrada value={banco} onChange={(e) => setBanco(e.target.value)} required />
            </Campo>
          )}
          <Campo etiqueta="Cuenta destino">
            <Entrada value={cuentaDestino} onChange={(e) => setCuentaDestino(e.target.value)} placeholder={destino === 'MANGLAR' ? '400000000005' : 'Número en el otro banco'} required />
          </Campo>
          <Campo etiqueta="Valor (COP)">
            <Entrada type="number" min="0.01" step="0.01" value={valor} onChange={(e) => setValor(e.target.value)} required />
          </Campo>
          {destino === 'ACH' && (
            <Campo etiqueta="Referencia" ayuda="Para probar un rechazo de la pasarela, incluye la palabra RECHAZO.">
              <Entrada value={referencia} onChange={(e) => setReferencia(e.target.value)} maxLength={40} />
            </Campo>
          )}
          <Aviso
            error={m.error}
            exito={m.data && <>Operación aplicada. Referencia <span className="cifra font-medium">{m.data.referencia}</span>{m.data.autorizacion ? `, autorización ${m.data.autorizacion}` : ''}. Nuevo saldo: {cop(m.data.saldo_resultante)}.</>}
          />
          <Boton type="submit" disabled={m.isPending}>{m.isPending ? 'Enviando…' : 'Transferir'}</Boton>
        </form>
      </Tarjeta>
    </>
  )
}

export function PagarPSE() {
  const { sesion } = useSesion()
  const qc = useQueryClient()
  const [origen, setOrigen] = useState('')
  const [comercio, setComercio] = useState('Empresa de Energía')
  const [valor, setValor] = useState('')
  const [referencia, setReferencia] = useState('')
  const m = useMutation({
    mutationFn: () => api.post<Operacion>('/api/v1/operaciones/pse', { cuenta_origen: origen, comercio, valor, referencia, canal: canalDelCliente(sesion?.rol) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['productos'] }),
  })
  return (
    <>
      <Titulo sub="Pagos a comercios y servicios por PSE (simulado)">Pagos PSE</Titulo>
      <Tarjeta className="max-w-xl">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            m.mutate()
          }}
          className="space-y-4"
        >
          <Campo etiqueta="Cuenta a debitar">
            <SelectorCuenta valor={origen} setValor={setOrigen} />
          </Campo>
          <Campo etiqueta="Comercio">
            <Selector value={comercio} onChange={(e) => setComercio(e.target.value)} opciones={['Empresa de Energía', 'Acueducto Municipal', 'Operador Móvil', 'Universidad Nacional', 'Aerolínea Cóndor'].map((c) => [c, c] as [string, string])} />
          </Campo>
          <Campo etiqueta="Valor (COP)">
            <Entrada type="number" min="0.01" step="0.01" value={valor} onChange={(e) => setValor(e.target.value)} required />
          </Campo>
          <Campo etiqueta="Referencia de pago" ayuda="Incluye RECHAZO para simular un pago rechazado.">
            <Entrada value={referencia} onChange={(e) => setReferencia(e.target.value)} maxLength={40} />
          </Campo>
          <Aviso error={m.error} exito={m.data && <>Pago aprobado ({m.data.autorizacion}). Nuevo saldo: {cop(m.data.saldo_resultante)}.</>} />
          <Boton type="submit" disabled={m.isPending}>Pagar</Boton>
        </form>
      </Tarjeta>
    </>
  )
}

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api } from '../../api/cliente'
import type { Extracto, Operacion } from '../../api/tipos'
import { Aviso, Boton, Campo, Cifra, Entrada, Estado, Tarjeta, Titulo } from '../../ui/componentes'
import { cop, texto } from '../../ui/formato'

export function Caja() {
  const qc = useQueryClient()
  const [busqueda, setBusqueda] = useState('')
  const [numero, setNumero] = useState('')
  const [valor, setValor] = useState('')
  const cuenta = useQuery({
    queryKey: ['movimientos', numero, 'caja'],
    queryFn: () => api.get<Extracto>(`/api/v1/cuentas/${numero}/movimientos?limite=1`),
    enabled: !!numero,
  })
  const op = useMutation({
    mutationFn: (tipo: 'consignaciones' | 'retiros') => api.post<Operacion>(`/api/v1/operaciones/${tipo}`, { numero_cuenta: numero, valor }),
    onSuccess: () => {
      setValor('')
      qc.invalidateQueries({ queryKey: ['movimientos', numero] })
    },
  })

  function buscar(e: FormEvent) {
    e.preventDefault()
    op.reset()
    setNumero(busqueda.trim())
  }

  const e = cuenta.data
  return (
    <>
      <Titulo sub="Consignaciones y retiros en efectivo, canal OFICINA. Las operaciones ≥ $ 10.000.000 generan alerta AML.">Caja</Titulo>
      <Tarjeta className="mb-6 max-w-xl">
        <form onSubmit={buscar} className="flex items-end gap-3">
          <div className="flex-1">
            <Campo etiqueta="Número de cuenta">
              <Entrada value={busqueda} onChange={(ev) => setBusqueda(ev.target.value)} placeholder="400000000001" required />
            </Campo>
          </div>
          <Boton type="submit" variante="secundario">Buscar</Boton>
        </form>
        <div className="mt-3">
          <Aviso error={cuenta.error} />
        </div>
      </Tarjeta>
      {e && (
        <div className="grid max-w-4xl gap-6 md:grid-cols-2">
          <Tarjeta titulo="Cuenta">
            <div className="space-y-1 text-sm">
              <div className="text-base font-semibold text-tinta">{e.titular.nombre_razon_social}</div>
              <div className="text-tenue">{e.titular.tipo_documento} {e.titular.numero_documento}</div>
              <div>
                {texto(e.cuenta.tipo)} <span className="cifra">{e.cuenta.numero_cuenta}</span> <span className="ml-2"><Estado valor={e.cuenta.estado} /></span>
              </div>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <Cifra etiqueta="Saldo" valor={cop(e.cuenta.saldo_disponible)} />
              <Cifra etiqueta="Disponible retiro" valor={cop(e.cuenta.disponible_para_retiro)} />
            </div>
          </Tarjeta>
          <Tarjeta titulo="Operación en efectivo">
            <Campo etiqueta="Valor (COP)">
              <Entrada type="number" min="0.01" step="0.01" value={valor} onChange={(ev) => setValor(ev.target.value)} />
            </Campo>
            <div className="mt-4 flex gap-2">
              <Boton disabled={!valor || op.isPending} onClick={() => op.mutate('consignaciones')}>Consignar</Boton>
              <Boton variante="secundario" disabled={!valor || op.isPending} onClick={() => op.mutate('retiros')}>Retirar</Boton>
            </div>
            <div className="mt-4">
              <Aviso error={op.error} exito={op.data && <>Aplicada. Ref. <span className="cifra font-medium">{op.data.referencia}</span>. Saldo: {cop(op.data.saldo_resultante)}.</>} />
            </div>
          </Tarjeta>
        </div>
      )}
    </>
  )
}

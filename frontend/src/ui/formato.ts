// Convenciones: moneda COP "$ 1.234.567,89", fechas dd/mm/aaaa, zona America/Bogota.
// El backend envía el dinero como texto decimal exacto; aquí solo se formatea para mostrar.

const ZONA = 'America/Bogota'

export function cop(valor: string | number | null | undefined): string {
  if (valor === null || valor === undefined || valor === '') return '—'
  const texto = typeof valor === 'number' ? valor.toFixed(2) : valor
  const negativo = texto.startsWith('-')
  const [entero, dec = '00'] = texto.replace('-', '').split('.')
  const miles = entero.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  return `${negativo ? '-' : ''}$ ${miles},${dec.padEnd(2, '0').slice(0, 2)}`
}

export function fecha(iso: string | null | undefined): string {
  if (!iso) return '—'
  if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
    const [a, m, d] = iso.split('-')
    return `${d}/${m}/${a}`
  }
  return new Date(iso).toLocaleDateString('es-CO', { timeZone: ZONA, day: '2-digit', month: '2-digit', year: 'numeric' })
}

export function fechaHora(iso: string | null | undefined): string {
  if (!iso) return '—'
  const f = new Date(iso)
  const d = f.toLocaleDateString('es-CO', { timeZone: ZONA, day: '2-digit', month: '2-digit', year: 'numeric' })
  const h = f.toLocaleTimeString('es-CO', { timeZone: ZONA, hour: '2-digit', minute: '2-digit', hour12: false })
  return `${d} ${h}`
}

export function porcentaje(valor: string | number | null | undefined, decimales = 2): string {
  if (valor === null || valor === undefined) return '—'
  return `${Number(valor).toFixed(decimales).replace('.', ',')} %`
}

export const ETIQUETAS_ROL: Record<string, string> = {
  CLIENTE_PERSONAL: 'Cliente personal',
  CLIENTE_CORPORATIVO: 'Cliente corporativo',
  ASESOR: 'Asesor comercial',
  CAJERO: 'Cajero',
  ANALISTA_CREDITO: 'Analista de crédito',
  GERENTE_OFICINA: 'Gerente de oficina',
  DIRECTOR_FINANCIERO: 'Director financiero',
  OFICIAL_RIESGOS: 'Oficial de riesgos',
  OFICIAL_SEGURIDAD: 'Oficial de seguridad',
  AUDITOR: 'Auditor interno',
  ADMIN_TI: 'Administrador de TI',
}

export function texto(enumerado: string | null | undefined): string {
  if (!enumerado) return '—'
  const t = enumerado.replaceAll('_', ' ').toLowerCase()
  return t.charAt(0).toUpperCase() + t.slice(1)
}

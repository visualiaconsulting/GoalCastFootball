/** Nombres legibles de las competiciones */
export const COMP_NAMES = {
  PL:  'Premier League',
  ELC: 'Championship',
  DED: 'Eredivisie',
  FL1: 'Ligue 1',
  BL1: 'Bundesliga',
  SA:  'Serie A',
  PPL: 'Primeira Liga',
  SPL: 'Scottish Prem.',
  CL:  'Champions League',
  EL:  'Europa League',
  EC:  'Eurocopa',
  WC:  'Mundial FIFA',
}

/** Emojis de bandera por código */
export const COMP_FLAGS = {
  PL:  '🏴󠁧󠁢󠁥󠁮󠁧󠁿',
  ELC: '🏴󠁧󠁢󠁥󠁮󠁧󠁿',
  DED: '🇳🇱',
  FL1: '🇫🇷',
  BL1: '🇩🇪',
  SA:  '🇮🇹',
  PPL: '🇵🇹',
  SPL: '🏴󠁧󠁢󠁳󠁣󠁴󠁿',
  CL:  '🌍',
  EL:  '🌍',
  EC:  '🌍',
  WC:  '🌎',
}

/**
 * Formatea una fecha ISO-8601 UTC a "DD/MM HH:MM"
 * Ejemplo: "2026-04-10T19:00:00Z" → "10/04 21:00"
 */
export function formatDateShort(isoStr) {
  if (!isoStr) return '—'
  try {
    const d = new Date(isoStr)
    const day  = String(d.getUTCDate()).padStart(2, '0')
    const mon  = String(d.getUTCMonth() + 1).padStart(2, '0')
    const hrs  = String(d.getUTCHours()).padStart(2, '0')
    const mins = String(d.getUTCMinutes()).padStart(2, '0')
    return `${day}/${mon} ${hrs}:${mins}`
  } catch {
    return isoStr
  }
}

/**
 * Formatea fecha ISO completa a "DD/MM/YYYY HH:MM UTC"
 */
export function formatDate(isoStr) {
  if (!isoStr) return '—'
  try {
    const d = new Date(isoStr)
    const day  = String(d.getUTCDate()).padStart(2, '0')
    const mon  = String(d.getUTCMonth() + 1).padStart(2, '0')
    const yr   = d.getUTCFullYear()
    const hrs  = String(d.getUTCHours()).padStart(2, '0')
    const mins = String(d.getUTCMinutes()).padStart(2, '0')
    return `${day}/${mon}/${yr} ${hrs}:${mins} UTC`
  } catch {
    return isoStr
  }
}

/**
 * Formatea una fecha ISO-8601 a formato largo: "Lunes 10/04/2026 21:00 UTC"
 */
export function formatDateLong(isoStr) {
  if (!isoStr) return '—'
  try {
    const d = new Date(isoStr)
    const days = ['Domingo','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado']
    const dayName = days[d.getUTCDay()]
    const day  = String(d.getUTCDate()).padStart(2, '0')
    const mon  = String(d.getUTCMonth() + 1).padStart(2, '0')
    const yr   = d.getUTCFullYear()
    const hrs  = String(d.getUTCHours()).padStart(2, '0')
    const mins = String(d.getUTCMinutes()).padStart(2, '0')
    return `${dayName} ${day}/${mon}/${yr} ${hrs}:${mins} UTC`
  } catch {
    return isoStr
  }
}

/**
 * Formatea fecha relativa a "Hace X min/horas"
 */
export function formatRelative(isoStr) {
  if (!isoStr) return null
  try {
    const diff = (Date.now() - new Date(isoStr).getTime()) / 1000
    if (diff < 60)   return 'Hace menos de 1 min'
    if (diff < 3600) return `Hace ${Math.floor(diff / 60)} min`
    if (diff < 86400) return `Hace ${Math.floor(diff / 3600)} h`
    return `Hace ${Math.floor(diff / 86400)} días`
  } catch {
    return null
  }
}

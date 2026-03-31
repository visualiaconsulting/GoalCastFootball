/** Base URL de la API (vacío = mismo origen; en dev Vite proxea /api → :8000) */
const BASE = ''

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`HTTP ${res.status}: ${text}`)
  }
  return res.json()
}

/** GET /api/competitions */
export function fetchCompetitions() {
  return apiFetch('/api/competitions')
}

/** GET /api/matches?competition=XX */
export function fetchMatches(competition = null) {
  const q = competition ? `?competition=${competition}` : ''
  return apiFetch(`/api/matches${q}`)
}

/** GET /api/predictions?competition=XX */
export function fetchPredictions(competition = null) {
  const q = competition ? `?competition=${competition}` : ''
  return apiFetch(`/api/predictions${q}`)
}

/** POST /api/refresh */
export function refreshData() {
  return apiFetch('/api/refresh', { method: 'POST' })
}

/** GET /api/status */
export function fetchStatus() {
  return apiFetch('/api/status')
}

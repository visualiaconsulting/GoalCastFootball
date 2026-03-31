import { useState, useEffect, useCallback } from 'react'
import {
  fetchCompetitions,
  fetchMatches,
  fetchPredictions,
  fetchPrediction,
  fetchMatchDetail,
  refreshData,
  fetchStatus,
} from '../api/footballApi'

/**
 * Hook principal de la app.
 *
 * Estados:
 *   phase: 'overview' | 'predictions'
 *     - overview: muestra todos los próximos partidos sin análisis
 *     - predictions: muestra predicciones de la liga seleccionada
 *
 * Flujo:
 *   1. Carga inicial: GET /api/competitions + GET /api/matches
 *   2. Usuario selecciona liga y hace clic "Analizar" → GET /api/predictions?competition=XX
 *   3. Usuario hace clic "Actualizar datos" → POST /api/refresh → recarga todo
 */
export function useMatches() {
  // ── Datos ──────────────────────────────────────────────────────────────
  const [competitions, setCompetitions]   = useState([])
  const [matches, setMatches]             = useState([])
  const [predictions, setPredictions]     = useState([])
  const [status, setStatus]               = useState(null)

  // ── Filtros & fase ─────────────────────────────────────────────────────
  const [selectedComp, setSelectedComp]   = useState(null)  // null = "Todas"
  const [phase, setPhase]                 = useState('overview') // 'overview' | 'predictions'

  // Partido seleccionado para detalle (null = ninguno, objeto = datos cargados)
  const [selectedMatch, setSelectedMatch] = useState(null)
  const [loadingMatch, setLoadingMatch]   = useState(false)

  // Filtros de tabla (overview)
  const [filterComp, setFilterComp]       = useState(null)  // chip activo
  const [sortField, setSortField]         = useState('utc_date')
  const [sortDir, setSortDir]             = useState('asc')
  const [searchText, setSearchText]       = useState('')

  // ── Loading / Error ────────────────────────────────────────────────────
  const [loading, setLoading]             = useState(false)
  const [refreshing, setRefreshing]       = useState(false)
  const [error, setError]                 = useState(null)
  const [lastUpdate, setLastUpdate]       = useState(null)

  // ── Carga inicial ──────────────────────────────────────────────────────
  const loadOverview = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [compData, matchData, statusData] = await Promise.all([
        fetchCompetitions(),
        fetchMatches(),
        fetchStatus(),
      ])
      setCompetitions(compData.competitions || [])
      setMatches(matchData.matches || [])
      setStatus(statusData)
      setLastUpdate(matchData.last_update)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { loadOverview() }, [loadOverview])

  // ── Cargar predicciones para una liga ──────────────────────────────────
  const loadPredictions = useCallback(async (compId) => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchPredictions(compId)
      setPredictions(data.predictions || [])
      setPhase('predictions')
      setSelectedComp(compId)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  // ── Actualizar datos desde API ─────────────────────────────────────────
  const handleRefresh = useCallback(async () => {
    setRefreshing(true)
    setError(null)
    try {
      await refreshData()
      // Volver a overview con datos frescos
      setPhase('overview')
      setSelectedComp(null)
      setPredictions([])
      await loadOverview()
    } catch (e) {
      setError(e.message)
    } finally {
      setRefreshing(false)
    }
  }, [loadOverview])

  // ── Volver a overview ──────────────────────────────────────────────────
  const goToOverview = useCallback(() => {
    setPhase('overview')
    setSelectedComp(null)
    setPredictions([])
    setSelectedMatch(null)
  }, [])

  // ── Abrir detalle de un partido concreto ───────────────────────────────
  const selectMatch = useCallback(async (matchId) => {
    if (!matchId) return
    setLoadingMatch(true)
    setError(null)
    try {
      const data = await fetchPrediction(matchId)
      setSelectedMatch(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoadingMatch(false)
    }
  }, [])

  // ── Cerrar panel de detalle ────────────────────────────────────────────
  const closeMatch = useCallback(() => {
    setSelectedMatch(null)
  }, [])

  // ── Partidos filtrados (overview) ──────────────────────────────────────
  const filteredMatches = (() => {
    let list = matches

    // Filtro por chip de liga
    if (filterComp) {
      list = list.filter(m => m.competition === filterComp)
    }

    // Búsqueda por texto (equipo)
    if (searchText.trim()) {
      const q = searchText.toLowerCase()
      list = list.filter(m =>
        m.home_team?.toLowerCase().includes(q) ||
        m.away_team?.toLowerCase().includes(q)
      )
    }

    // Ordenamiento
    list = [...list].sort((a, b) => {
      let va = a[sortField] ?? ''
      let vb = b[sortField] ?? ''
      if (typeof va === 'string') va = va.toLowerCase()
      if (typeof vb === 'string') vb = vb.toLowerCase()
      if (va < vb) return sortDir === 'asc' ? -1 : 1
      if (va > vb) return sortDir === 'asc' ? 1 : -1
      return 0
    })

    return list
  })()

  // ── Toggle sort ────────────────────────────────────────────────────────
  const toggleSort = useCallback((field) => {
    setSortField(f => {
      if (f === field) {
        setSortDir(d => d === 'asc' ? 'desc' : 'asc')
        return f
      }
      setSortDir('asc')
      return field
    })
  }, [])

  return {
    // Datos
    competitions,
    matches: filteredMatches,
    allMatches: matches,
    predictions,
    status,
    lastUpdate,
    // Fase
    phase,
    selectedComp,
    // Detalle de partido
    selectedMatch,
    loadingMatch,
    selectMatch,
    closeMatch,
    // Filtros overview
    filterComp, setFilterComp,
    searchText, setSearchText,
    sortField, sortDir, toggleSort,
    // Acciones
    loadPredictions,
    handleRefresh,
    goToOverview,
    // Estado UI
    loading,
    refreshing,
    error,
  }
}

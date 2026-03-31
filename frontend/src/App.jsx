import { useMatches } from './hooks/useMatches'
import Header from './components/Header'
import LeagueFilter from './components/LeagueFilter'
import MatchTable from './components/MatchTable'
import PredictionsTable from './components/PredictionsTable'
import MatchDetailPanel from './components/MatchDetailPanel'
import LoadingSpinner from './components/LoadingSpinner'
import { formatRelative, COMP_NAMES, COMP_FLAGS } from './utils/format'

export default function App() {
  const {
    // Datos
    competitions,
    matches,
    allMatches,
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
    // UI
    loading,
    refreshing,
    error,
  } = useMatches()

  return (
    <div className="min-h-screen bg-gray-950 flex flex-col">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <Header
        status={status}
        onRefresh={handleRefresh}
        refreshing={refreshing}
      />

      {/* ── Contenido principal ─────────────────────────────────────────── */}
      <main className="flex-1 max-w-screen-2xl mx-auto w-full px-4 sm:px-6 py-6 flex flex-col gap-6">

        {/* Mensaje de error */}
        {error && (
          <div className="bg-red-950 border border-red-800 rounded-xl px-4 py-3 flex items-start gap-3">
            <svg className="w-5 h-5 text-red-400 mt-0.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div>
              <p className="text-red-300 font-medium text-sm">Error</p>
              <p className="text-red-400 text-sm mt-0.5">{error}</p>
            </div>
          </div>
        )}

        {/* Mensaje cuando no hay datos en absoluto */}
        {!loading && !error && allMatches.length === 0 && (
          <NoDataBanner onRefresh={handleRefresh} refreshing={refreshing} />
        )}

        {/* ── FASE: OVERVIEW (todos los partidos) ─────────────────────── */}
        {phase === 'overview' && allMatches.length > 0 && (
          <>
            {/* Título de sección */}
            <div className="flex flex-col gap-1">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-white">
                  Próximos Partidos
                </h2>
                {lastUpdate && (
                  <span className="text-xs text-gray-500">
                    Actualizado: {formatRelative(lastUpdate) ?? lastUpdate}
                  </span>
                )}
              </div>
              <p className="text-sm text-gray-400">
                Selecciona una liga para ver el análisis detallado con predicciones Poisson + ELO
              </p>
            </div>

            {/* Tarjetas rápidas de ligas disponibles */}
            <LeagueCards
              competitions={competitions}
              onAnalyze={loadPredictions}
              loading={loading}
            />

            {/* Filtros de tabla */}
            <LeagueFilter
              competitions={competitions}
              activeFilter={filterComp}
              onFilterChange={setFilterComp}
              searchText={searchText}
              onSearchChange={setSearchText}
              totalShown={matches.length}
              totalAll={allMatches.length}
            />

            {/* Tabla de partidos */}
            {loading ? (
              <LoadingSpinner message="Cargando partidos..." />
            ) : (
              <MatchTable
                matches={matches}
                sortField={sortField}
                sortDir={sortDir}
                onSort={toggleSort}
                onAnalyzeLeague={loadPredictions}
              />
            )}
          </>
        )}

        {/* ── FASE: PREDICTIONS (análisis de liga) ────────────────────── */}
        {phase === 'predictions' && (
          <>
            {loading ? (
              <LoadingSpinner message="Calculando predicciones..." />
            ) : (
              <PredictionsTable
                predictions={predictions}
                competition={selectedComp}
                onBack={goToOverview}
                onSelectMatch={selectMatch}
              />
            )}
          </>
        )}

      </main>

      {/* ── Panel de detalle de partido ──────────────────────────────────── */}
      {(selectedMatch || loadingMatch) && (
        <MatchDetailPanel
          match={selectedMatch}
          onClose={closeMatch}
          loading={loadingMatch}
        />
      )}

      {/* Footer */}
      <footer className="border-t border-gray-800 mt-auto py-4 px-6 text-center text-xs text-gray-600">
        Match Score Soccer — Datos: football-data.org (plan free) · Modelos: Poisson + ELO
      </footer>
    </div>
  )
}


/** Tarjetas de ligas disponibles para acceso rápido */
function LeagueCards({ competitions, onAnalyze, loading }) {
  if (!competitions.length) return null

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3">
      {competitions.map(comp => {
        const flag = COMP_FLAGS[comp.id] ?? '🏆'
        return (
          <button
            key={comp.id}
            onClick={() => onAnalyze(comp.id)}
            disabled={loading}
            className="card p-3 flex flex-col items-center gap-2 text-center
                       hover:bg-gray-800 hover:border-green-700 transition-all duration-150
                       disabled:opacity-50 disabled:cursor-not-allowed group cursor-pointer"
          >
            <span className="text-2xl">{flag}</span>
            <span className="text-xs font-semibold text-gray-200 leading-tight">
              {COMP_NAMES[comp.id] ?? comp.name}
            </span>
            <span className="text-[10px] text-gray-500">
              {comp.match_count} partidos
            </span>
            <span className="text-[10px] px-2 py-0.5 bg-green-900/50 text-green-400
                             rounded-full opacity-0 group-hover:opacity-100 transition-opacity
                             border border-green-800">
              Analizar →
            </span>
          </button>
        )
      })}
    </div>
  )
}


/** Banner de bienvenida cuando no hay datos locales */
function NoDataBanner({ onRefresh, refreshing }) {
  return (
    <div className="card p-12 text-center flex flex-col items-center gap-6">
      <span className="text-6xl">⚽</span>
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Sin datos disponibles</h2>
        <p className="text-gray-400 max-w-md mx-auto text-sm leading-relaxed">
          No hay partidos en la caché local. Haz clic en "Actualizar datos" para descargar
          los próximos partidos de las 9 competiciones disponibles en el plan gratuito.
        </p>
        <p className="text-yellow-600 text-xs mt-2">
          La primera descarga puede tardar 1–2 minutos por el rate limit de la API (10 req/min).
        </p>
      </div>
      <button
        onClick={onRefresh}
        disabled={refreshing}
        className="btn-primary text-base px-8 py-3"
      >
        {refreshing ? 'Descargando datos…' : 'Descargar datos ahora'}
      </button>
    </div>
  )
}

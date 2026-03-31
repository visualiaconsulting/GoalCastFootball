/** Header superior con logo, título y botón de actualizar */
export default function Header({ status, onRefresh, refreshing }) {
  return (
    <header className="bg-gray-900 border-b border-gray-800 sticky top-0 z-30">
      <div className="max-w-screen-2xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between gap-4">

        {/* Logo + título */}
        <div className="flex items-center gap-3 min-w-0">
          <span className="text-3xl select-none">⚽</span>
          <div className="min-w-0">
            <h1 className="text-lg sm:text-xl font-bold text-white leading-tight truncate">
              Match Score Soccer
            </h1>
            <p className="text-xs text-gray-400 hidden sm:block">
              Predicciones con modelos Poisson + ELO
            </p>
          </div>
        </div>

        {/* Info + botón */}
        <div className="flex items-center gap-3 shrink-0">
          {status && (
            <div className="hidden md:flex flex-col items-end text-xs text-gray-400">
              <span>
                <span className="text-green-400 font-semibold">{status.scheduled_matches}</span>
                {' '}partidos pendientes
              </span>
              <span>
                <span className="text-yellow-400 font-semibold">{status.predictions_cached}</span>
                {' '}predicciones
              </span>
            </div>
          )}

          <button
            onClick={onRefresh}
            disabled={refreshing}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            {refreshing ? (
              <>
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                <span className="hidden sm:inline">Actualizando…</span>
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                <span className="hidden sm:inline">Actualizar datos</span>
              </>
            )}
          </button>
        </div>
      </div>
    </header>
  )
}

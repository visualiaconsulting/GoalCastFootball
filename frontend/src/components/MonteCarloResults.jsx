/**
 * Resultados de simulacion Monte Carlo.
 * Distribucion de resultados, intervalos de confianza y percentiles.
 */
export default function MonteCarloResults({ mc }) {
  if (!mc?.n_simulations) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        Simulacion no disponible
      </div>
    )
  }

  const { home_win_pct, draw_pct, away_win_pct, total_goals,
          confidence_intervals, over_under, btts_pct, score_frequencies } = mc

  return (
    <div className="flex flex-col gap-5">
      {/* Info de simulacion */}
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>{mc.n_simulations.toLocaleString()} simulaciones</span>
        <span className="text-gray-600">Metodo: Poisson random sampling</span>
      </div>

      {/* 1X2 Monte Carlo */}
      <div className="grid grid-cols-3 gap-3">
        <McCard label="Victoria Local" value={home_win_pct} color="text-green-400" />
        <McCard label="Empate" value={draw_pct} color="text-yellow-400" />
        <McCard label="Victoria Visit." value={away_win_pct} color="text-blue-400" />
      </div>

      {/* Intervalos de confianza */}
      {confidence_intervals && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Intervalos de Confianza (95%)
          </h4>
          <div className="space-y-2">
            {Object.entries(confidence_intervals).map(([key, ci]) => (
              <div key={key} className="flex items-center gap-3 bg-gray-800 rounded-lg px-3 py-2">
                <span className="text-xs text-gray-400 w-24 capitalize">
                  {key === 'home_win' ? 'Local' : key === 'draw' ? 'Empate' : 'Visitante'}
                </span>
                <div className="flex-1 relative h-4 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="absolute h-full bg-gray-600 rounded-full"
                    style={{
                      left: `${ci.lower * 100}%`,
                      width: `${(ci.upper - ci.lower) * 100}%`,
                    }}
                  />
                  <div
                    className="absolute h-full w-0.5 bg-white top-0"
                    style={{ left: `${ci.mean * 100}%` }}
                  />
                </div>
                <span className="text-xs font-mono text-white w-28 text-right">
                  {(ci.lower * 100).toFixed(0)}% – {(ci.upper * 100).toFixed(0)}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Goles totales */}
      {total_goals && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Distribucion de Goles Totales
          </h4>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <TgStat label="Media" value={total_goals.mean} />
            <TgStat label="Mediana" value={total_goals.median} />
            <TgStat label="Desv. Est." value={total_goals.std} />
            <TgStat label="BTTS" value={`${btts_pct}%`} />
          </div>
          <div className="grid grid-cols-3 gap-2 mt-2">
            <TgStat label="P5" value={total_goals.p5} />
            <TgStat label="P50" value={total_goals.p50} />
            <TgStat label="P95" value={total_goals.p95} />
          </div>
        </div>
      )}

      {/* Over/Under por linea */}
      {over_under && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Over/Under por Linea
          </h4>
          <div className="space-y-2">
            {Object.entries(over_under).map(([line, vals]) => (
              <div key={line} className="flex items-center gap-3 bg-gray-800 rounded-lg px-3 py-2">
                <span className="text-xs text-gray-400 w-16">Linea {line}</span>
                <div className="flex-1 flex h-3 rounded-full overflow-hidden bg-gray-700">
                  <div
                    className="bg-orange-500 transition-all duration-500"
                    style={{ width: `${vals.over * 100}%` }}
                  />
                  <div
                    className="bg-slate-500 transition-all duration-500"
                    style={{ width: `${vals.under * 100}%` }}
                  />
                </div>
                <span className="text-xs text-orange-400 w-12 text-right">
                  {(vals.over * 100).toFixed(0)}%
                </span>
                <span className="text-xs text-slate-400 w-12 text-right">
                  {(vals.under * 100).toFixed(0)}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Top marcadores Monte Carlo */}
      {score_frequencies?.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Marcadores mas Frecuentes (Monte Carlo)
          </h4>
          <div className="grid grid-cols-3 sm:grid-cols-5 gap-2">
            {score_frequencies.slice(0, 10).map((s, i) => (
              <div
                key={i}
                className="bg-gray-800 rounded-lg px-2 py-2 text-center"
              >
                <div className="text-sm font-bold text-white">
                  {s.home} – {s.away}
                </div>
                <div className="text-xs text-gray-400">
                  {s.pct}%
                </div>
                <div className="text-[9px] text-gray-600">
                  {s.count} veces
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function McCard({ label, value, color }) {
  return (
    <div className="bg-gray-800 rounded-lg px-3 py-3 text-center">
      <div className={`text-xl font-bold ${color}`}>{value}%</div>
      <div className="text-[10px] text-gray-500 mt-0.5">{label}</div>
    </div>
  )
}

function TgStat({ label, value }) {
  return (
    <div className="bg-gray-800 rounded-lg px-2 py-2 text-center">
      <div className="text-sm font-bold text-white">{value}</div>
      <div className="text-[9px] text-gray-500">{label}</div>
    </div>
  )
}

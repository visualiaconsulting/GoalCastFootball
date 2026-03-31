/**
 * Forma reciente de un equipo (ultimos 5 partidos).
 * Muestra resultados W/D/L con colores y estadisticas.
 */
export default function TeamForm({ form, teamName }) {
  if (!form?.matches?.length) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        Datos de forma no disponibles
      </div>
    )
  }

  const { matches, form_string, wins, draws, losses, goals_for, goals_against,
          avg_goals_for, avg_goals_against, clean_sheets, failed_to_score,
          trend, points, max_points, points_pct } = form

  const trendConfig = {
    improving: { label: 'Mejorando', color: 'text-green-400', bg: 'bg-green-900/40 border-green-700' },
    stable:    { label: 'Estable',    color: 'text-yellow-400', bg: 'bg-yellow-900/40 border-yellow-700' },
    declining: { label: 'Empeorando', color: 'text-red-400',    bg: 'bg-red-900/40 border-red-700' },
  }
  const trendInfo = trendConfig[trend] ?? trendConfig.stable

  const resultColors = {
    W: 'bg-green-600 text-white',
    D: 'bg-yellow-600 text-white',
    L: 'bg-red-600 text-white',
    '—': 'bg-gray-700 text-gray-500',
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Cabecera */}
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-bold text-white">{teamName}</h4>
        <span className={`text-xs px-2 py-0.5 rounded-full border ${trendInfo.bg} ${trendInfo.color}`}>
          {trendInfo.label}
        </span>
      </div>

      {/* String de forma */}
      <div className="flex items-center gap-2">
        <span className="text-xs text-gray-500">Forma:</span>
        <div className="flex gap-1">
          {matches.map((m, i) => (
            <div
              key={i}
              className={`w-8 h-8 rounded-md flex items-center justify-center text-xs font-bold
                          ${resultColors[m.result] ?? 'bg-gray-700 text-gray-500'}`}
              title={m.result === 'W' ? 'Victoria' : m.result === 'D' ? 'Empate' : m.result === 'L' ? 'Derrota' : 'Sin datos'}
            >
              {m.result === 'W' ? 'V' : m.result === 'D' ? 'E' : m.result === 'L' ? 'D' : '—'}
            </div>
          ))}
        </div>
      </div>

      {/* Estadisticas */}
      <div className="grid grid-cols-4 gap-2">
        <MiniStat label="Puntos" value={`${points}/${max_points}`} />
        <MiniStat label="Rendim." value={`${points_pct}%`} />
        <MiniStat label="GF prom" value={avg_goals_for?.toFixed(1)} />
        <MiniStat label="GC prom" value={avg_goals_against?.toFixed(1)} />
      </div>

      {/* Extras */}
      <div className="flex gap-4 text-xs text-gray-500">
        <span>Porterias a cero: <strong className="text-gray-300">{clean_sheets}</strong></span>
        <span>Sin marcar: <strong className="text-gray-300">{failed_to_score}</strong></span>
      </div>

      {/* Detalle de partidos */}
      <div className="space-y-1">
        {matches.filter(m => m.result !== '—').map((m, i) => (
          <div
            key={i}
            className="flex items-center justify-between bg-gray-800/50 rounded-lg px-3 py-1.5 text-xs"
          >
            <div className="flex items-center gap-2">
              <span className={`w-5 h-5 rounded flex items-center justify-center text-[10px] font-bold
                                ${resultColors[m.result]}`}>
                {m.result === 'W' ? 'V' : m.result === 'D' ? 'E' : 'D'}
              </span>
              <span className="text-gray-400 truncate max-w-[120px]">
                vs {m.opponent}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-gray-500">
                {m.is_home ? '🏠' : '✈️'}
              </span>
              <span className="font-mono font-bold text-white">
                {m.goals_for} – {m.goals_against}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function MiniStat({ label, value }) {
  return (
    <div className="bg-gray-800 rounded-lg px-2 py-2 text-center">
      <div className="text-sm font-bold text-white">{value}</div>
      <div className="text-[9px] text-gray-500">{label}</div>
    </div>
  )
}

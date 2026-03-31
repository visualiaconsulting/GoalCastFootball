/**
 * Analisis Head-to-Head (historial directo) entre dos equipos.
 */
import { formatDateShort } from '../utils/format'
import { COMP_FLAGS } from '../utils/format'

export default function H2HAnalysis({ h2h }) {
  if (!h2h?.matches?.length) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        No hay enfrentamientos directos registrados
      </div>
    )
  }

  const { matches, total, home_wins, away_wins, draws, avg_goals, btts_pct, over_25_pct } = h2h

  return (
    <div className="flex flex-col gap-5">
      {/* Resumen estadistico */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <StatCard label="Partidos" value={total} />
        <StatCard label="Goles promedio" value={avg_goals?.toFixed(1)} />
        <StatCard label="BTTS" value={`${btts_pct?.toFixed(0)}%`} />
        <StatCard label="Over 2.5" value={`${over_25_pct?.toFixed(0)}%`} />
      </div>

      {/* Distribucion de resultados */}
      <div className="flex gap-2">
        <div className="flex-1 bg-green-900/40 border border-green-800 rounded-lg px-3 py-2 text-center">
          <div className="text-lg font-bold text-green-400">{home_wins}</div>
          <div className="text-[10px] text-green-600">Victorias Local</div>
        </div>
        <div className="flex-1 bg-yellow-900/40 border border-yellow-800 rounded-lg px-3 py-2 text-center">
          <div className="text-lg font-bold text-yellow-400">{draws}</div>
          <div className="text-[10px] text-yellow-600">Empates</div>
        </div>
        <div className="flex-1 bg-blue-900/40 border border-blue-800 rounded-lg px-3 py-2 text-center">
          <div className="text-lg font-bold text-blue-400">{away_wins}</div>
          <div className="text-[10px] text-blue-600">Victorias Visit.</div>
        </div>
      </div>

      {/* Barra visual de distribucion */}
      {total > 0 && (
        <div className="flex h-3 rounded-full overflow-hidden bg-gray-800">
          <div
            className="bg-green-500 transition-all duration-500"
            style={{ width: `${(home_wins / total) * 100}%` }}
            title={`Local: ${home_wins} (${(home_wins / total * 100).toFixed(0)}%)`}
          />
          <div
            className="bg-yellow-500 transition-all duration-500"
            style={{ width: `${(draws / total) * 100}%` }}
            title={`Empate: ${draws} (${(draws / total * 100).toFixed(0)}%)`}
          />
          <div
            className="bg-blue-500 transition-all duration-500"
            style={{ width: `${(away_wins / total) * 100}%` }}
            title={`Visitante: ${away_wins} (${(away_wins / total * 100).toFixed(0)}%)`}
          />
        </div>
      )}

      {/* Lista de enfrentamientos */}
      <div className="space-y-1.5">
        <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
          Ultimos Enfrentamientos
        </h4>
        {matches.map((m, i) => {
          const flag = COMP_FLAGS[m.competition] ?? '🏆'
          const winnerClass = (side) => {
            if (m.winner === side) return 'text-white font-bold'
            return 'text-gray-500'
          }
          return (
            <div
              key={i}
              className="flex items-center justify-between bg-gray-800/50 rounded-lg px-3 py-2 text-sm"
            >
              <div className="flex items-center gap-2 text-xs text-gray-500 w-24 shrink-0">
                <span>{flag}</span>
                <span>{formatDateShort(m.date)}</span>
              </div>
              <div className="flex items-center gap-2 flex-1 justify-center">
                <span className={`truncate max-w-[100px] text-right ${winnerClass('home')}`}>
                  {m.home_team}
                </span>
                <span className="bg-gray-700 rounded px-2 py-0.5 text-xs font-mono font-bold text-white min-w-[40px] text-center">
                  {m.home_score} – {m.away_score}
                </span>
                <span className={`truncate max-w-[100px] ${winnerClass('away')}`}>
                  {m.away_team}
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function StatCard({ label, value }) {
  return (
    <div className="bg-gray-800 rounded-lg px-3 py-2 text-center">
      <div className="text-lg font-bold text-white">{value}</div>
      <div className="text-[10px] text-gray-500">{label}</div>
    </div>
  )
}

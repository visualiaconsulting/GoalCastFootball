import ProbabilityBar from './ProbabilityBar'
import { formatDateShort, COMP_FLAGS, COMP_NAMES } from '../utils/format'

/** Badge de favorito */
function FavoriteBadge({ prediction, homeTeam, awayTeam }) {
  const map = {
    HOME: { label: homeTeam, cls: 'bg-green-900/60 text-green-300 border border-green-700' },
    AWAY: { label: awayTeam, cls: 'bg-blue-900/60 text-blue-300 border border-blue-700' },
    DRAW: { label: 'Empate',  cls: 'bg-yellow-900/60 text-yellow-300 border border-yellow-700' },
  }
  const info = map[prediction] ?? { label: prediction, cls: 'bg-gray-800 text-gray-400' }
  return (
    <span className={`badge text-[10px] px-2 py-0.5 ${info.cls} truncate max-w-[120px]`}>
      {info.label}
    </span>
  )
}

/** Barra de confianza visual */
function ConfidenceBar({ value }) {
  // value viene como 0–99 (o puede venir escalada, la normalizamos a 0-100)
  const pct = Math.min(100, Math.max(0, value))
  const color =
    pct >= 60 ? 'bg-green-500' :
    pct >= 35 ? 'bg-yellow-500' :
    'bg-red-500'

  return (
    <div className="flex items-center gap-2 min-w-[80px]">
      <div className="flex-1 bg-gray-700 rounded-full h-1.5 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-gray-400 w-8 text-right">{pct.toFixed(0)}%</span>
    </div>
  )
}

/** Fila de predicción */
function PredictionRow({ pred, onSelectMatch }) {
  const flag = COMP_FLAGS[pred.competition] ?? '🏆'
  const hasData = !pred.insufficient_data

  return (
    <tr
      className={`border-b border-gray-800 hover:bg-gray-800/40 transition-colors cursor-pointer
                  ${pred.insufficient_data ? 'opacity-60' : ''}`}
      onClick={() => pred.match_id && onSelectMatch?.(pred.match_id)}
      title={pred.match_id ? 'Ver análisis detallado' : undefined}
    >

      {/* Fecha */}
      <td className="px-3 py-3 text-xs text-gray-400 whitespace-nowrap">
        {formatDateShort(pred.match_date)}
      </td>

      {/* Local */}
      <td className="px-3 py-3 max-w-[150px]">
        <span className={`text-sm font-semibold truncate block ${
          pred.prediction === 'HOME' ? 'text-green-400' : 'text-gray-100'
        }`}>
          {pred.home_team}
        </span>
        <span className="text-[10px] text-gray-600">
          ELO {pred.home_elo?.toFixed(0)}
        </span>
      </td>

      {/* vs */}
      <td className="px-1 py-3 text-xs text-gray-600 font-bold text-center">vs</td>

      {/* Visitante */}
      <td className="px-3 py-3 max-w-[150px]">
        <span className={`text-sm font-semibold truncate block ${
          pred.prediction === 'AWAY' ? 'text-blue-400' : 'text-gray-100'
        }`}>
          {pred.away_team}
        </span>
        <span className="text-[10px] text-gray-600">
          ELO {pred.away_elo?.toFixed(0)}
        </span>
      </td>

      {/* Barra 1X2 */}
      <td className="px-3 py-3 min-w-[160px]">
        {hasData ? (
          <ProbabilityBar
            home={pred.home_win}
            draw={pred.draw}
            away={pred.away_win}
            size="sm"
          />
        ) : (
          <span className="text-xs text-gray-600 italic">Datos insuficientes</span>
        )}
      </td>

      {/* BTTS */}
      <td className="px-3 py-3 text-center hidden xl:table-cell">
        <div className="flex flex-col items-center gap-0.5">
          <span className="text-xs font-semibold text-gray-200">
            {hasData ? `${(pred.btts_yes * 100).toFixed(0)}%` : '—'}
          </span>
          <span className="text-[10px] text-gray-600">Sí</span>
        </div>
      </td>

      {/* Over 2.5 */}
      <td className="px-3 py-3 text-center hidden xl:table-cell">
        <div className="flex flex-col items-center gap-0.5">
          <span className="text-xs font-semibold text-gray-200">
            {hasData ? `${(pred.over_25 * 100).toFixed(0)}%` : '—'}
          </span>
          <span className="text-[10px] text-gray-600">+2.5</span>
        </div>
      </td>

      {/* Goles esperados */}
      <td className="px-3 py-3 text-center hidden lg:table-cell">
        <span className="text-xs text-gray-400">
          {hasData
            ? `${pred.expected_home_goals?.toFixed(1)} – ${pred.expected_away_goals?.toFixed(1)}`
            : '—'
          }
        </span>
      </td>

      {/* Favorito */}
      <td className="px-3 py-3 hidden sm:table-cell">
        {hasData ? (
          <FavoriteBadge
            prediction={pred.prediction}
            homeTeam={pred.home_team}
            awayTeam={pred.away_team}
          />
        ) : (
          <span className="text-xs text-gray-600 italic">—</span>
        )}
      </td>

      {/* Confianza */}
      <td className="px-3 py-3 hidden md:table-cell min-w-[100px]">
        {hasData ? <ConfidenceBar value={pred.confidence} /> : null}
      </td>
    </tr>
  )
}

/**
 * Tabla de predicciones (fase 'predictions').
 * Muestra los resultados del análisis de una liga.
 */
export default function PredictionsTable({ predictions, competition, onBack, onSelectMatch }) {
  if (!predictions.length) {
    return (
      <div className="card p-12 text-center">
        <p className="text-gray-500 text-lg">No hay predicciones disponibles</p>
        <p className="text-gray-600 text-sm mt-2">
          Es posible que no haya partidos programados para esta liga o que los datos
          necesiten actualizarse.
        </p>
        <button onClick={onBack} className="btn-secondary mt-6">
          ← Volver a todos los partidos
        </button>
      </div>
    )
  }

  const compName = COMP_NAMES[competition] ?? competition
  const flag     = COMP_FLAGS[competition] ?? '🏆'
  const withData = predictions.filter(p => !p.insufficient_data).length
  const noData   = predictions.length - withData

  return (
    <div className="flex flex-col gap-4">
      {/* Sub-header de la liga */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="text-gray-400 hover:text-gray-200 transition-colors"
            title="Volver"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <span className="text-2xl">{flag}</span>
          <div>
            <h2 className="text-lg font-bold text-white">{compName}</h2>
            <p className="text-xs text-gray-400">
              {predictions.length} partidos analizados
              {noData > 0 && (
                <span className="ml-2 text-yellow-600">
                  ({noData} con datos insuficientes)
                </span>
              )}
            </p>
          </div>
        </div>

        {/* Leyenda */}
        <div className="flex items-center gap-4 text-xs text-gray-500">
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-1.5 bg-green-500 rounded-full inline-block" />
            Local
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-1.5 bg-yellow-500 rounded-full inline-block" />
            Empate
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-1.5 bg-blue-500 rounded-full inline-block" />
            Visitante
          </span>
        </div>
      </div>

      {/* Tabla */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-800/80">
              <tr>
                <th className="px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider whitespace-nowrap">Fecha</th>
                <th className="px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">Local</th>
                <th className="px-1 py-3" />
                <th className="px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider">Visitante</th>
                <th className="px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider min-w-[160px]">
                  1 — X — 2
                </th>
                <th className="px-3 py-3 text-center text-xs font-semibold text-gray-400 uppercase tracking-wider hidden xl:table-cell">BTTS</th>
                <th className="px-3 py-3 text-center text-xs font-semibold text-gray-400 uppercase tracking-wider hidden xl:table-cell">Over</th>
                <th className="px-3 py-3 text-center text-xs font-semibold text-gray-400 uppercase tracking-wider hidden lg:table-cell">Goles esp.</th>
                <th className="px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider hidden sm:table-cell">Favorito</th>
                <th className="px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider hidden md:table-cell">Confianza</th>
              </tr>
            </thead>
            <tbody>
              {predictions.map((pred, i) => (
                <PredictionRow key={`${pred.home_team}-${pred.away_team}-${pred.match_date}-${i}`} pred={pred} onSelectMatch={onSelectMatch} />
              ))}
            </tbody>
          </table>
        </div>

        <div className="px-4 py-3 border-t border-gray-800 text-xs text-gray-600 flex gap-4">
          <span>1X2: probabilidades Victoria Local / Empate / Victoria Visitante</span>
          <span className="hidden sm:inline">BTTS: ambos equipos marcan</span>
          <span className="hidden md:inline">Over: más de 2.5 goles</span>
        </div>
      </div>
    </div>
  )
}

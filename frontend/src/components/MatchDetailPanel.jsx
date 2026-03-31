import { useEffect, useState } from 'react'
import { formatDateLong, COMP_FLAGS, COMP_NAMES } from '../utils/format'
import ScoreMatrix from './ScoreMatrix'
import GoalDistribution from './GoalDistribution'
import CorrelationHeatmap from './CorrelationHeatmap'
import H2HAnalysis from './H2HAnalysis'
import TeamForm from './TeamForm'
import StrengthMetrics from './StrengthMetrics'
import MonteCarloResults from './MonteCarloResults'

const TABS = [
  { id: 'resumen',   label: 'Resumen' },
  { id: 'matriz',    label: 'Matriz' },
  { id: 'goles',     label: 'Goles' },
  { id: 'fuerza',    label: 'Fuerza' },
  { id: 'forma',     label: 'Forma' },
  { id: 'h2h',       label: 'H2H' },
  { id: 'montecarlo',label: 'Monte Carlo' },
  { id: 'correlacion',label: 'Correlacion' },
]

/** Barra de porcentaje horizontal */
function StatBar({ label, value, colorClass }) {
  const pct = Math.round(value * 100)
  return (
    <div className="flex items-center gap-3">
      <span className="text-sm text-gray-300 w-36 sm:w-44 shrink-0 truncate">{label}</span>
      <div className="flex-1 bg-gray-700 rounded-full h-2 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ${colorClass}`}
          style={{ width: `${Math.min(100, pct)}%` }}
        />
      </div>
      <span className="text-sm font-bold text-white w-12 text-right">{pct}%</span>
    </div>
  )
}

/** Seccion con titulo y separador */
function Section({ icon, title, children }) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <span className="text-lg">{icon}</span>
        <h3 className="text-sm font-bold text-gray-300 uppercase tracking-wider">{title}</h3>
      </div>
      <div className="border-t border-gray-700 pt-3 flex flex-col gap-2">
        {children}
      </div>
    </div>
  )
}

/** Fila de marcador exacto */
function ScoreRow({ rank, homeGoals, awayGoals, probability }) {
  const pct = Math.round(probability * 100)
  const barWidth = Math.min(100, pct * 4)
  const medal = rank === 1 ? '🥇' : rank === 2 ? '🥈' : rank === 3 ? '🥉' : `${rank}.`
  return (
    <div className="flex items-center gap-3">
      <span className="text-sm w-6 text-center">{medal}</span>
      <span className="text-sm font-mono font-bold text-white w-16 shrink-0 text-center">
        {homeGoals} – {awayGoals}
      </span>
      <div className="flex-1 bg-gray-700 rounded-full h-1.5 overflow-hidden">
        <div
          className="h-full rounded-full bg-indigo-500 transition-all duration-700"
          style={{ width: `${barWidth}%` }}
        />
      </div>
      <span className="text-xs text-gray-400 w-10 text-right">{pct}%</span>
    </div>
  )
}

/**
 * Panel lateral de detalle de un partido con tabs.
 */
export default function MatchDetailPanel({ match, onClose, loading }) {
  const [activeTab, setActiveTab] = useState('resumen')

  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onClose])

  useEffect(() => { setActiveTab('resumen') }, [match?.match_id])

  const flag = COMP_FLAGS[match?.competition] ?? '🏆'
  const compName = COMP_NAMES[match?.competition] ?? match?.competition_name ?? match?.competition

  return (
    <>
      {/* Overlay */}
      <div
        className="fixed inset-0 bg-black/60 z-40 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Panel */}
      <aside
        className="fixed right-0 top-0 h-full w-full sm:w-[520px] lg:w-[580px]
                   bg-gray-900 border-l border-gray-700 z-50 overflow-hidden
                   flex flex-col shadow-2xl"
        role="dialog"
        aria-modal="true"
        aria-label={match ? `Detalle: ${match.home_team} vs ${match.away_team}` : 'Cargando...'}
      >
        {/* Cabecera fija */}
        <div className="shrink-0 bg-gray-900 border-b border-gray-700 px-4 sm:px-5 py-3 flex items-start justify-between gap-3 z-10">
          <div className="flex flex-col gap-0.5 min-w-0">
            {match && (
              <>
                <div className="flex items-center gap-2 text-xs text-gray-400">
                  <span>{flag}</span>
                  <span>{compName}</span>
                </div>
                <h2 className="text-sm sm:text-base font-bold text-white leading-tight truncate">
                  {match.home_team}
                  <span className="text-gray-500 font-normal mx-1">vs</span>
                  {match.away_team}
                </h2>
                <p className="text-xs text-gray-500">
                  {formatDateLong(match.match_date)}
                </p>
              </>
            )}
          </div>
          <button
            onClick={onClose}
            className="shrink-0 p-1.5 rounded-lg hover:bg-gray-700 text-gray-400 hover:text-white
                       transition-colors"
            aria-label="Cerrar detalle"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Tabs */}
        <div className="shrink-0 bg-gray-900 border-b border-gray-800 overflow-x-auto">
          <div className="flex min-w-max px-2">
            {TABS.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-3 py-2 text-xs font-medium whitespace-nowrap border-b-2 transition-colors
                  ${activeTab === tab.id
                    ? 'border-green-500 text-green-400'
                    : 'border-transparent text-gray-500 hover:text-gray-300'
                  }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {/* Cuerpo scrolleable */}
        <div className="flex-1 overflow-y-auto">
          {loading ? (
            <div className="flex items-center justify-center py-20">
              <div className="flex flex-col items-center gap-3 text-gray-500">
                <div className="w-8 h-8 border-2 border-gray-600 border-t-green-500 rounded-full animate-spin" />
                <span className="text-sm">Cargando analisis...</span>
              </div>
            </div>
          ) : match ? (
            <div className="px-4 sm:px-5 py-5 flex flex-col gap-6">

              {/* TAB: Resumen */}
              {activeTab === 'resumen' && (
                <>
                  {match.insufficient_data && (
                    <div className="bg-yellow-950 border border-yellow-800 rounded-lg px-4 py-3 text-xs text-yellow-300">
                      Datos historicos insuficientes — prediccion aproximada
                    </div>
                  )}

                  <Section icon="🎯" title="Probabilidades 1X2">
                    <StatBar label={match.home_team} value={match.home_win} colorClass="bg-green-500" />
                    <StatBar label="Empate" value={match.draw} colorClass="bg-yellow-500" />
                    <StatBar label={match.away_team} value={match.away_win} colorClass="bg-blue-500" />
                    <div className="flex items-center justify-between pt-2 mt-1 border-t border-gray-700/60">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">Pronostico:</span>
                        <span className={`text-sm font-bold ${
                          match.prediction === 'HOME' ? 'text-green-400' :
                          match.prediction === 'AWAY' ? 'text-blue-400' : 'text-yellow-400'
                        }`}>
                          {match.prediction === 'HOME' ? match.home_team :
                           match.prediction === 'AWAY' ? match.away_team : 'Empate'}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">Confianza:</span>
                        <span className={`text-sm font-bold ${
                          match.confidence >= 60 ? 'text-green-400' :
                          match.confidence >= 35 ? 'text-yellow-400' : 'text-red-400'
                        }`}>
                          {match.confidence?.toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  </Section>

                  <Section icon="📊" title="Goles">
                    <StatBar label="Over 2.5 goles"   value={match.over_25}   colorClass="bg-orange-500" />
                    <StatBar label="Under 2.5 goles"  value={match.under_25}  colorClass="bg-slate-500"  />
                    <div className="pt-1" />
                    <StatBar label="Ambos marcan (Si)" value={match.btts_yes} colorClass="bg-purple-500" />
                    <StatBar label="Ambos marcan (No)" value={match.btts_no}  colorClass="bg-gray-500"   />
                  </Section>

                  <Section icon="⚡" title="Goles Esperados (Poisson)">
                    <div className="grid grid-cols-2 gap-3">
                      <div className="bg-gray-800 rounded-lg px-4 py-3 text-center">
                        <p className="text-xs text-gray-500 mb-1 truncate">{match.home_team}</p>
                        <p className="text-2xl font-bold text-green-400">
                          {match.expected_home_goals?.toFixed(2)}
                        </p>
                        <p className="text-[10px] text-gray-600 mt-0.5">goles esperados</p>
                      </div>
                      <div className="bg-gray-800 rounded-lg px-4 py-3 text-center">
                        <p className="text-xs text-gray-500 mb-1 truncate">{match.away_team}</p>
                        <p className="text-2xl font-bold text-blue-400">
                          {match.expected_away_goals?.toFixed(2)}
                        </p>
                        <p className="text-[10px] text-gray-600 mt-0.5">goles esperados</p>
                      </div>
                    </div>
                    <div className="bg-gray-800/50 rounded-lg px-4 py-2 flex justify-between text-sm">
                      <span className="text-gray-500">Total esperado</span>
                      <span className="font-bold text-white">
                        {((match.expected_home_goals ?? 0) + (match.expected_away_goals ?? 0)).toFixed(2)} goles
                      </span>
                    </div>
                  </Section>

                  <Section icon="📈" title="Ratings ELO">
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="bg-gray-800 rounded-lg px-2 py-3">
                        <p className="text-[10px] text-gray-500 mb-1 truncate">{match.home_team}</p>
                        <p className="text-xl font-bold text-green-400">{match.home_elo?.toFixed(0)}</p>
                      </div>
                      <div className="bg-gray-800 rounded-lg px-2 py-3">
                        <p className="text-[10px] text-gray-500 mb-1">Diferencia</p>
                        <p className={`text-xl font-bold ${
                          (match.home_elo ?? 0) >= (match.away_elo ?? 0)
                            ? 'text-green-400' : 'text-blue-400'
                        }`}>
                          {Math.abs((match.home_elo ?? 0) - (match.away_elo ?? 0)).toFixed(0)}
                        </p>
                      </div>
                      <div className="bg-gray-800 rounded-lg px-2 py-3">
                        <p className="text-[10px] text-gray-500 mb-1 truncate">{match.away_team}</p>
                        <p className="text-xl font-bold text-blue-400">{match.away_elo?.toFixed(0)}</p>
                      </div>
                    </div>
                  </Section>

                  <Section icon="🔬" title="Desglose por Modelo">
                    <div className="overflow-hidden rounded-lg border border-gray-700">
                      <table className="w-full text-sm">
                        <thead className="bg-gray-800">
                          <tr>
                            <th className="px-3 py-2 text-left text-xs text-gray-500 font-semibold" />
                            <th className="px-3 py-2 text-center text-xs text-gray-400 font-semibold">Poisson</th>
                            <th className="px-3 py-2 text-center text-xs text-gray-400 font-semibold">ELO</th>
                            <th className="px-3 py-2 text-center text-xs text-gray-400 font-semibold">Combinado</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-800">
                          {[
                            { label: match.home_team, p: match.poisson_home_win, e: match.elo_home_win, c: match.home_win },
                            { label: 'Empate',        p: match.poisson_draw,     e: match.elo_draw,     c: match.draw },
                            { label: match.away_team, p: match.poisson_away_win, e: match.elo_away_win, c: match.away_win },
                          ].map(row => (
                            <tr key={row.label} className="hover:bg-gray-800/40">
                              <td className="px-3 py-2 text-xs text-gray-300 font-medium truncate max-w-[100px]">{row.label}</td>
                              <td className="px-3 py-2 text-center text-xs text-gray-400">{Math.round((row.p ?? 0) * 100)}%</td>
                              <td className="px-3 py-2 text-center text-xs text-gray-400">{Math.round((row.e ?? 0) * 100)}%</td>
                              <td className="px-3 py-2 text-center text-xs font-bold text-white">{Math.round((row.c ?? 0) * 100)}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </Section>

                  {match.top_scores?.length > 0 && (
                    <Section icon="🏆" title="Top 5 Marcadores Mas Probables">
                      {match.top_scores.slice(0, 5).map((s, i) => (
                        <ScoreRow
                          key={`${s.home}-${s.away}-${i}`}
                          rank={i + 1}
                          homeGoals={s.home}
                          awayGoals={s.away}
                          probability={s.probability}
                        />
                      ))}
                    </Section>
                  )}
                </>
              )}

              {/* TAB: Matriz */}
              {activeTab === 'matriz' && (
                <ScoreMatrix
                  matrix={match.score_matrix}
                  homeTeam={match.home_team}
                  awayTeam={match.away_team}
                />
              )}

              {/* TAB: Goles */}
              {activeTab === 'goles' && (
                <GoalDistribution
                  homeDist={match.home_goals_dist}
                  awayDist={match.away_goals_dist}
                  homeTeam={match.home_team}
                  awayTeam={match.away_team}
                  lambdaHome={match.expected_home_goals}
                  lambdaAway={match.expected_away_goals}
                />
              )}

              {/* TAB: Fuerza */}
              {activeTab === 'fuerza' && (
                <StrengthMetrics
                  homeTeam={match.home_team}
                  awayTeam={match.away_team}
                  homeAttack={match.home_attack_strength}
                  homeDefense={match.home_defense_strength}
                  awayAttack={match.away_attack_strength}
                  awayDefense={match.away_defense_strength}
                  leagueAvgHome={match.league_avg_home_goals}
                  leagueAvgAway={match.league_avg_away_goals}
                />
              )}

              {/* TAB: Forma */}
              {activeTab === 'forma' && (
                <div className="flex flex-col gap-6">
                  <TeamForm form={match.form?.home} teamName={match.home_team} />
                  <div className="border-t border-gray-700" />
                  <TeamForm form={match.form?.away} teamName={match.away_team} />
                </div>
              )}

              {/* TAB: H2H */}
              {activeTab === 'h2h' && (
                <H2HAnalysis h2h={match.h2h} />
              )}

              {/* TAB: Monte Carlo */}
              {activeTab === 'montecarlo' && (
                <MonteCarloResults mc={match.monte_carlo} />
              )}

              {/* TAB: Correlacion */}
              {activeTab === 'correlacion' && (
                <CorrelationHeatmap correlation={match.correlation} />
              )}

            </div>
          ) : null}
        </div>
      </aside>
    </>
  )
}

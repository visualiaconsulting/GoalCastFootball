/**
 * Distribucion de goles individual (Poisson) para cada equipo.
 * Barras verticales con linea de goles esperados (lambda).
 */
export default function GoalDistribution({ homeDist, awayDist, homeTeam, awayTeam, lambdaHome, lambdaAway }) {
  if (!homeDist?.length || !awayDist?.length) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        Distribucion no disponible
      </div>
    )
  }

  const maxProb = Math.max(...homeDist, ...awayDist)

  function BarChart({ data, teamName, lambda, color }) {
    return (
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-semibold text-gray-300 truncate max-w-[140px]">
            {teamName}
          </span>
          <span className="text-xs text-gray-500">
            λ = {lambda?.toFixed(2)}
          </span>
        </div>
        <div className="flex items-end gap-1 h-28">
          {data.map((prob, i) => {
            const heightPct = maxProb > 0 ? (prob / maxProb) * 100 : 0
            const isLambda = Math.round(lambda) === i
            return (
              <div key={i} className="flex flex-col items-center flex-1 h-full justify-end">
                <span className="text-[9px] text-gray-500 mb-0.5">
                  {(prob * 100).toFixed(0)}%
                </span>
                <div
                  className={`w-full rounded-t-sm transition-all duration-500 ${
                    isLambda ? `${color} ring-1 ring-white/30` : `${color} opacity-70`
                  }`}
                  style={{ height: `${Math.max(2, heightPct)}%` }}
                />
                <span className="text-[10px] text-gray-500 mt-1">{i}</span>
              </div>
            )
          })}
        </div>
        <div className="text-center text-[10px] text-gray-600">Goles</div>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-2 gap-6">
      <BarChart
        data={homeDist}
        teamName={homeTeam}
        lambda={lambdaHome}
        color="bg-green-500"
      />
      <BarChart
        data={awayDist}
        teamName={awayTeam}
        lambda={lambdaAway}
        color="bg-blue-500"
      />
    </div>
  )
}

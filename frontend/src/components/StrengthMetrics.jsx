/**
 * Metricas de fuerza ofensiva y defensiva de cada equipo.
 * Comparacion con el promedio de la liga.
 */
export default function StrengthMetrics({ homeTeam, awayTeam, homeAttack, homeDefense, awayAttack, awayDefense, leagueAvgHome, leagueAvgAway }) {
  const hasData = homeAttack && homeDefense && awayAttack && awayDefense

  if (!hasData) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        Metricas de fuerza no disponibles
      </div>
    )
  }

  function StrengthBar({ label, value, avgLabel, avgValue }) {
    // Valor > 1 = por encima del promedio (bueno para ataque, malo para defensa)
    const pct = Math.min(100, (value / 2.5) * 100)
    const isAboveAvg = value > 1
    const color = isAboveAvg ? 'bg-green-500' : 'bg-red-500'

    return (
      <div className="flex flex-col gap-1">
        <div className="flex items-center justify-between text-xs">
          <span className="text-gray-400">{label}</span>
          <span className="font-mono font-bold text-white">{value.toFixed(2)}</span>
        </div>
        <div className="flex h-2 rounded-full overflow-hidden bg-gray-700">
          {/* Linea del promedio en 40% (1.0/2.5) */}
          <div className="relative flex-1">
            <div
              className={`h-full rounded-full ${color} transition-all duration-500`}
              style={{ width: `${pct}%` }}
            />
            <div
              className="absolute top-0 h-full w-0.5 bg-yellow-400"
              style={{ left: '40%' }}
              title="Promedio de liga (1.0)"
            />
          </div>
        </div>
        <div className="text-[10px] text-gray-600">
          {avgLabel}: {avgValue?.toFixed(2)}
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Local */}
      <div>
        <h4 className="text-sm font-bold text-green-400 mb-3">{homeTeam}</h4>
        <div className="grid grid-cols-2 gap-4">
          <StrengthBar
            label="Fuerza Ofensiva (Local)"
            value={homeAttack}
            avgLabel="Promedio liga"
            avgValue={leagueAvgHome}
          />
          <StrengthBar
            label="Fuerza Defensiva (Local)"
            value={homeDefense}
            avgLabel="Promedio liga"
            avgValue={leagueAvgAway}
          />
        </div>
      </div>

      {/* Visitante */}
      <div>
        <h4 className="text-sm font-bold text-blue-400 mb-3">{awayTeam}</h4>
        <div className="grid grid-cols-2 gap-4">
          <StrengthBar
            label="Fuerza Ofensiva (Visit.)"
            value={awayAttack}
            avgLabel="Promedio liga"
            avgValue={leagueAvgAway}
          />
          <StrengthBar
            label="Fuerza Defensiva (Visit.)"
            value={awayDefense}
            avgLabel="Promedio liga"
            avgValue={leagueAvgHome}
          />
        </div>
      </div>

      {/* Leyenda */}
      <div className="flex items-center gap-4 text-[10px] text-gray-600 pt-2 border-t border-gray-800">
        <span className="flex items-center gap-1">
          <span className="w-2 h-2 bg-green-500 rounded-full inline-block" />
          Por encima del promedio
        </span>
        <span className="flex items-center gap-1">
          <span className="w-2 h-2 bg-red-500 rounded-full inline-block" />
          Por debajo del promedio
        </span>
        <span className="flex items-center gap-1">
          <span className="w-0.5 h-3 bg-yellow-400 inline-block" />
          Promedio liga (1.0)
        </span>
      </div>
    </div>
  )
}

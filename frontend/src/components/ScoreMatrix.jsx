/**
 * Grid 7x7 de probabilidades de marcador exacto.
 * Heatmap visual: celdas mas probables = verde intenso.
 */
export default function ScoreMatrix({ matrix, homeTeam, awayTeam }) {
  if (!matrix || matrix.length === 0) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        Matriz no disponible
      </div>
    )
  }

  // Encontrar el maximo para escalar colores
  let maxProb = 0
  for (const row of matrix) {
    for (const val of row) {
      if (val > maxProb) maxProb = val
    }
  }

  // Top 3 marcadores para destacar
  const allScores = []
  for (let h = 0; h < matrix.length; h++) {
    for (let a = 0; a < matrix[h].length; a++) {
      allScores.push({ h, a, prob: matrix[h][a] })
    }
  }
  allScores.sort((a, b) => b.prob - a.prob)
  const top3 = new Set(allScores.slice(0, 3).map(s => `${s.h}-${s.a}`))

  function getCellColor(prob) {
    if (prob === 0) return 'bg-gray-900'
    const intensity = prob / maxProb
    if (intensity > 0.7) return 'bg-green-600'
    if (intensity > 0.5) return 'bg-green-700'
    if (intensity > 0.3) return 'bg-green-800'
    if (intensity > 0.15) return 'bg-green-900'
    if (intensity > 0.05) return 'bg-gray-800'
    return 'bg-gray-900/60'
  }

  return (
    <div className="flex flex-col gap-3">
      {/* Leyenda */}
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>Local {homeTeam} →</span>
        <div className="flex items-center gap-1">
          <span>Menos probable</span>
          <div className="flex gap-0.5">
            <div className="w-4 h-3 bg-gray-900/60 rounded" />
            <div className="w-4 h-3 bg-gray-800 rounded" />
            <div className="w-4 h-3 bg-green-900 rounded" />
            <div className="w-4 h-3 bg-green-700 rounded" />
            <div className="w-4 h-3 bg-green-600 rounded" />
          </div>
          <span>Mas probable</span>
        </div>
        <span>↑ {awayTeam} Visitante</span>
      </div>

      {/* Grid */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr>
              <th className="w-10 p-1" />
              {matrix[0].map((_, a) => (
                <th key={a} className="p-1 text-center text-xs font-bold text-blue-400 w-10">
                  {a}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, h) => (
              <tr key={h}>
                <td className="p-1 text-center text-xs font-bold text-green-400 w-10">
                  {h}
                </td>
                {row.map((prob, a) => {
                  const pct = (prob * 100).toFixed(1)
                  const isTop3 = top3.has(`${h}-${a}`)
                  return (
                    <td
                      key={a}
                      className={`p-1 text-center text-xs font-mono rounded-sm
                                  ${getCellColor(prob)} text-gray-200
                                  ${isTop3 ? 'ring-2 ring-yellow-400 ring-inset' : ''}
                                  transition-colors hover:brightness-125 cursor-default`}
                      title={`${homeTeam} ${h} - ${a} ${awayTeam}: ${pct}%`}
                    >
                      <span className={isTop3 ? 'text-yellow-300 font-bold' : ''}>
                        {pct}%
                      </span>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Top 3 destacados */}
      <div className="flex gap-3 justify-center pt-2">
        {allScores.slice(0, 3).map((s, i) => (
          <div
            key={i}
            className="flex items-center gap-2 bg-gray-800 rounded-lg px-3 py-1.5"
          >
            <span className="text-lg">
              {i === 0 ? '🥇' : i === 1 ? '🥈' : '🥉'}
            </span>
            <span className="text-sm font-bold text-white">
              {s.h} – {s.a}
            </span>
            <span className="text-xs text-gray-400">
              ({(s.prob * 100).toFixed(1)}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

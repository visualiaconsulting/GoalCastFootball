/**
 * Heatmap de correlacion entre mercados de apuesta.
 * Muestra que tan correlacionados estan diferentes tipos de apuesta.
 */
export default function CorrelationHeatmap({ correlation }) {
  if (!correlation?.matrix?.length) {
    return (
      <div className="text-center text-gray-500 text-sm py-8">
        Datos de correlacion no disponibles
      </div>
    )
  }

  const { markets, matrix, top_combinations, insights } = correlation

  // Etiquetas cortas para la visualizacion
  const shortLabels = {
    home_win: '1 (Local)',
    draw: 'X (Empate)',
    away_win: '2 (Visit.)',
    over_25: 'Over 2.5',
    under_25: 'Under 2.5',
    btts_yes: 'BTTS Si',
    btts_no: 'BTTS No',
    home_scores_1: 'Local 1+',
    away_scores_1: 'Visit. 1+',
    home_scores_2: 'Local 2+',
    away_scores_2: 'Visit. 2+',
    total_3: 'Total 3+',
    total_4: 'Total 4+',
    'home_scores_1+': 'Local 1+',
    'away_scores_1+': 'Visit. 1+',
    'home_scores_2+': 'Local 2+',
    'away_scores_2+': 'Visit. 2+',
    'total_3+': 'Total 3+',
    'total_4+': 'Total 4+',
  }

  function getCorrColor(val) {
    if (val >= 0.7) return 'bg-red-600'
    if (val >= 0.4) return 'bg-red-500'
    if (val >= 0.2) return 'bg-orange-400'
    if (val >= 0.05) return 'bg-yellow-400'
    if (val > -0.05) return 'bg-gray-700'
    if (val > -0.2) return 'bg-blue-400'
    if (val > -0.4) return 'bg-blue-500'
    return 'bg-blue-700'
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Matriz de correlacion */}
      <div>
        <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Matriz de Correlacion
        </h4>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className="p-1.5 text-[9px] text-gray-500 w-20" />
                {markets.map((m, i) => (
                  <th key={i} className="p-1.5 text-[9px] text-gray-400 text-center max-w-[60px] truncate">
                    {shortLabels[m] || m}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {markets.map((rowName, i) => (
                <tr key={i}>
                  <td className="p-1.5 text-[9px] text-gray-400 font-medium truncate max-w-[60px]">
                    {shortLabels[rowName] || rowName}
                  </td>
                  {matrix[i].map((val, j) => (
                    <td
                      key={j}
                      className={`p-1.5 text-center text-[9px] font-mono rounded-sm ${
                        i === j ? 'bg-gray-800 text-gray-500' : getCorrColor(val)
                      } text-white`}
                      title={`${rowName} vs ${markets[j]}: ${val.toFixed(3)}`}
                    >
                      {i === j ? '1.00' : val.toFixed(2)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center gap-2 mt-2 text-[10px] text-gray-600">
          <span>Rojo = correlacion positiva</span>
          <div className="flex gap-0.5">
            <div className="w-3 h-2 bg-blue-700 rounded" />
            <div className="w-3 h-2 bg-gray-700 rounded" />
            <div className="w-3 h-2 bg-red-600 rounded" />
          </div>
          <span>Azul = correlacion negativa</span>
        </div>
      </div>

      {/* Top combinaciones */}
      {top_combinations?.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Top Combinaciones de Apuestas
          </h4>
          <div className="space-y-2">
            {top_combinations.slice(0, 5).map((combo, i) => (
              <div
                key={i}
                className="flex items-center justify-between bg-gray-800 rounded-lg px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-500 w-5">#{i + 1}</span>
                  <span className="text-sm text-white font-medium">
                    {shortLabels[combo.market_a] || combo.market_a}
                  </span>
                  <span className="text-xs text-gray-600">+</span>
                  <span className="text-sm text-white font-medium">
                    {shortLabels[combo.market_b] || combo.market_b}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs">
                  <span className="text-gray-400">
                    P = {(combo.joint_prob * 100).toFixed(0)}%
                  </span>
                  <span className={`${combo.edge > 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {combo.edge > 0 ? '+' : ''}{(combo.edge * 100).toFixed(0)}% edge
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Insights */}
      {insights?.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Insights del Modelo
          </h4>
          <div className="space-y-1.5">
            {insights.map((insight, i) => (
              <div
                key={i}
                className="flex items-start gap-2 text-sm text-gray-300 bg-gray-800/50 rounded-lg px-3 py-2"
              >
                <span className="text-green-500 mt-0.5">●</span>
                {insight}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

/** Barra horizontal dividida en tres segmentos: Local | Empate | Visitante */
export default function ProbabilityBar({ home, draw, away, size = 'md' }) {
  const pct = (v) => `${(v * 100).toFixed(1)}%`

  const h = Math.round(home * 100)
  const d = Math.round(draw * 100)
  const a = Math.round(away * 100)

  // Clases de texto según tamaño
  const labelCls = size === 'sm' ? 'text-[10px]' : 'text-xs'
  const barH     = size === 'sm' ? 'h-2' : 'h-3'

  return (
    <div className="w-full">
      {/* Barra de colores */}
      <div className={`flex rounded-full overflow-hidden ${barH} gap-px`}>
        {h > 0 && (
          <div
            className="bg-green-500 transition-all duration-500"
            style={{ width: `${h}%` }}
            title={`Local: ${pct(home)}`}
          />
        )}
        {d > 0 && (
          <div
            className="bg-yellow-500 transition-all duration-500"
            style={{ width: `${d}%` }}
            title={`Empate: ${pct(draw)}`}
          />
        )}
        {a > 0 && (
          <div
            className="bg-blue-500 transition-all duration-500"
            style={{ width: `${a}%` }}
            title={`Visitante: ${pct(away)}`}
          />
        )}
      </div>
      {/* Etiquetas */}
      <div className={`flex justify-between mt-1 ${labelCls} text-gray-400`}>
        <span className="text-green-400 font-medium">{pct(home)}</span>
        <span className="text-yellow-400">{pct(draw)}</span>
        <span className="text-blue-400">{pct(away)}</span>
      </div>
    </div>
  )
}

import { COMP_NAMES, COMP_FLAGS, formatDate, formatDateShort } from '../utils/format'

/** Cabecera de columna sortable */
function Th({ label, field, sortField, sortDir, onSort, className = '' }) {
  const active = sortField === field
  return (
    <th
      onClick={() => onSort(field)}
      className={`px-3 py-3 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider
                  cursor-pointer select-none whitespace-nowrap hover:text-gray-200
                  transition-colors ${active ? 'text-green-400' : ''} ${className}`}
    >
      <span className="flex items-center gap-1">
        {label}
        {active ? (
          <span className="text-green-400">{sortDir === 'asc' ? '↑' : '↓'}</span>
        ) : (
          <span className="text-gray-700">↕</span>
        )}
      </span>
    </th>
  )
}

/** Una fila de partido en el overview */
function MatchRow({ match, onAnalyze }) {
  const compName = COMP_NAMES[match.competition] ?? match.competition
  const flag     = COMP_FLAGS[match.competition] ?? '🏆'

  return (
    <tr className="border-b border-gray-800 hover:bg-gray-800/50 transition-colors group">
      {/* Fecha */}
      <td className="px-3 py-3 text-sm text-gray-300 whitespace-nowrap">
        {formatDateShort(match.utc_date)}
      </td>

      {/* Liga */}
      <td className="px-3 py-3 whitespace-nowrap">
        <span className="inline-flex items-center gap-1.5 text-xs font-medium
                         bg-gray-800 group-hover:bg-gray-700 text-gray-200 px-2 py-1 rounded-full">
          <span>{flag}</span>
          <span className="hidden sm:inline">{compName}</span>
          <span className="sm:hidden">{match.competition}</span>
        </span>
      </td>

      {/* Local */}
      <td className="px-3 py-3 text-sm font-semibold text-gray-100 max-w-[160px]">
        <span className="truncate block">{match.home_team}</span>
      </td>

      {/* vs */}
      <td className="px-2 py-3 text-xs text-gray-600 font-bold text-center">vs</td>

      {/* Visitante */}
      <td className="px-3 py-3 text-sm font-semibold text-gray-100 max-w-[160px]">
        <span className="truncate block">{match.away_team}</span>
      </td>

      {/* Jornada */}
      <td className="px-3 py-3 text-xs text-gray-500 text-center hidden lg:table-cell">
        {match.matchday ? `J${match.matchday}` : '—'}
      </td>

      {/* Acción: analizar esta liga */}
      <td className="px-3 py-3">
        <button
          onClick={() => onAnalyze(match.competition)}
          className="opacity-0 group-hover:opacity-100 transition-opacity
                     text-xs px-3 py-1.5 bg-green-600 hover:bg-green-500
                     text-white rounded-lg font-medium whitespace-nowrap"
        >
          Analizar liga
        </button>
      </td>
    </tr>
  )
}

/** Tabla principal de overview con todos los próximos partidos */
export default function MatchTable({
  matches,
  sortField,
  sortDir,
  onSort,
  onAnalyzeLeague,
}) {
  if (!matches.length) {
    return (
      <div className="card p-12 text-center">
        <p className="text-gray-500 text-lg">No se encontraron partidos</p>
        <p className="text-gray-600 text-sm mt-2">
          Prueba cambiando los filtros o actualizando los datos.
        </p>
      </div>
    )
  }

  return (
    <div className="card overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-gray-800/80">
            <tr>
              <Th label="Fecha"      field="utc_date"    sortField={sortField} sortDir={sortDir} onSort={onSort} />
              <Th label="Liga"       field="competition" sortField={sortField} sortDir={sortDir} onSort={onSort} />
              <Th label="Local"      field="home_team"   sortField={sortField} sortDir={sortDir} onSort={onSort} />
              <th className="px-2 py-3" />
              <Th label="Visitante"  field="away_team"   sortField={sortField} sortDir={sortDir} onSort={onSort} />
              <th className="px-3 py-3 text-xs text-gray-400 uppercase hidden lg:table-cell">Jorn.</th>
              <th className="px-3 py-3 w-24" />
            </tr>
          </thead>
          <tbody>
            {matches.map(match => (
              <MatchRow
                key={match.match_id}
                match={match}
                onAnalyze={onAnalyzeLeague}
              />
            ))}
          </tbody>
        </table>
      </div>

      <div className="px-4 py-3 border-t border-gray-800 text-xs text-gray-500 flex justify-between">
        <span>{matches.length} partidos</span>
        <span>Haz clic en "Analizar liga" para ver predicciones</span>
      </div>
    </div>
  )
}

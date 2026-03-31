/** Chips de filtro por liga + input de búsqueda */
export default function LeagueFilter({
  competitions,
  activeFilter,
  onFilterChange,
  searchText,
  onSearchChange,
  totalShown,
  totalAll,
}) {
  return (
    <div className="flex flex-col gap-3">
      {/* Búsqueda */}
      <div className="relative">
        <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500"
          fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
        <input
          type="text"
          placeholder="Buscar equipo…"
          value={searchText}
          onChange={e => onSearchChange(e.target.value)}
          className="w-full pl-9 pr-4 py-2 bg-gray-800 border border-gray-700 rounded-lg
                     text-sm text-gray-100 placeholder-gray-500 focus:outline-none
                     focus:ring-2 focus:ring-green-500 focus:border-transparent"
        />
      </div>

      {/* Chips de liga */}
      <div className="flex flex-wrap gap-2 items-center">
        {/* Chip "Todas" */}
        <button
          onClick={() => onFilterChange(null)}
          className={`badge cursor-pointer transition-colors duration-150 ${
            activeFilter === null
              ? 'bg-green-600 text-white'
              : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
          }`}
        >
          Todas
          <span className="ml-1.5 text-[10px] opacity-75">{totalAll}</span>
        </button>

        {competitions.map(comp => (
          <button
            key={comp.id}
            onClick={() => onFilterChange(comp.id === activeFilter ? null : comp.id)}
            className={`badge cursor-pointer transition-colors duration-150 ${
              activeFilter === comp.id
                ? 'bg-green-600 text-white'
                : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
            }`}
          >
            <span className="mr-1">{COMP_FLAGS[comp.id] ?? '🏆'}</span>
            {comp.name}
            <span className="ml-1.5 text-[10px] opacity-75">{comp.match_count}</span>
          </button>
        ))}

        {/* Contador de resultados */}
        <span className="ml-auto text-xs text-gray-500">
          Mostrando {totalShown} partidos
        </span>
      </div>
    </div>
  )
}

/** Flags/emojis para cada competición */
const COMP_FLAGS = {
  PL:  '🏴󠁧󠁢󠁥󠁮󠁧󠁿',
  ELC: '🏴󠁧󠁢󠁥󠁮󠁧󠁿',
  DED: '🇳🇱',
  FL1: '🇫🇷',
  BL1: '🇩🇪',
  SA:  '🇮🇹',
  PPL: '🇵🇹',
  SPL: '🏴󠁧󠁢󠁳󠁣󠁴󠁿',
  CL:  '🌍',
  EL:  '🌍',
  EC:  '🌍',
  WC:  '🌎',
}

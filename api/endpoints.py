"""
Constantes de endpoints para la API football-data.org v4.

Todos los paths son relativos a BASE_URL definida en config.py.
"""

# Listar todas las competiciones disponibles
COMPETITIONS = "/competitions"

# Partidos de una competicion especifica
# Uso: COMPETITION_MATCHES.format(code="PL")
COMPETITION_MATCHES = "/competitions/{code}/matches"

# Clasificacion / tabla de posiciones
COMPETITION_STANDINGS = "/competitions/{code}/standings"

# Detalle de un partido individual
# Uso: MATCH_DETAIL.format(match_id=12345)
MATCH_DETAIL = "/matches/{match_id}"

# Datos de un equipo (incluye plantel)
# Uso: TEAM_DETAIL.format(team_id=64)
TEAM_DETAIL = "/teams/{team_id}"

# Partidos del dia (sin filtro de competicion)
MATCHES_TODAY = "/matches"

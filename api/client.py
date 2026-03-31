"""
Cliente para la API football-data.org v4.

Proporciona clasificaciones, partidos programados/finalizados, detalles de
equipos y partidos para las 12 competiciones del plan gratuito.

Incluye rate limiting (10 req/min), cache de respuestas en disco y manejo
robusto de errores para no interrumpir la ejecucion ante fallos parciales.

API docs: https://www.football-data.org/documentation/api
"""

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import requests

import config
from api.endpoints import (
    COMPETITIONS,
    COMPETITION_MATCHES,
    COMPETITION_STANDINGS,
    MATCH_DETAIL,
    TEAM_DETAIL,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Rate Limiter
# ---------------------------------------------------------------------------

class RateLimiter:
    """Rate limiter para el plan free de football-data.org (10 req/min)."""

    def __init__(
        self,
        max_requests: int = config.RATE_LIMIT_MAX_REQUESTS,
        window_seconds: int = config.RATE_LIMIT_WINDOW_SECONDS,
    ):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: list[float] = []

    def wait_if_needed(self) -> None:
        """Bloquea la ejecucion hasta que se pueda hacer una peticion."""
        now = time.time()

        # Descartar timestamps fuera de la ventana
        self._timestamps = [
            ts for ts in self._timestamps
            if now - ts < self.window_seconds
        ]

        if len(self._timestamps) >= self.max_requests:
            oldest = self._timestamps[0]
            wait_time = self.window_seconds - (now - oldest) + 0.1
            if wait_time > 0:
                logger.info(
                    "Rate limit: esperando %.1f s (%d/%d peticiones en ventana)",
                    wait_time, len(self._timestamps), self.max_requests,
                )
                time.sleep(wait_time)

        self._timestamps.append(time.time())


# ---------------------------------------------------------------------------
# Response Cache
# ---------------------------------------------------------------------------

class ResponseCache:
    """Cache basado en archivos JSON para respuestas de la API."""

    def __init__(
        self,
        cache_dir: Optional[str] = None,
        ttl: int = config.CACHE_TTL,
    ):
        self.cache_dir = Path(cache_dir or config.CACHE_DIR)
        self.ttl = ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, key: str) -> Path:
        """Devuelve la ruta de archivo para una clave de cache."""
        safe_key = (
            key.replace("/", "_")
            .replace("?", "_")
            .replace("&", "_")
            .replace("=", "_")
            .replace("{", "_")
            .replace("}", "_")
            .replace('"', "_")
            .replace(":", "_")
            .replace("'", "_")
        )
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str) -> Optional[dict]:
        """Recupera respuesta cacheada si no ha expirado."""
        path = self._cache_path(key)
        if not path.exists():
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                cached = json.load(f)
            cached_at = cached.get("cached_at", "")
            if cached_at:
                cached_time = datetime.fromisoformat(cached_at)
                age = (datetime.now(timezone.utc) - cached_time).total_seconds()
                if age < self.ttl:
                    logger.debug("Cache hit para %s (edad: %.0fs)", key, age)
                    return cached.get("data")
        except (json.JSONDecodeError, IOError, ValueError) as exc:
            logger.warning("Error leyendo cache para %s: %s", key, exc)

        return None

    def set(self, key: str, data: Any) -> None:
        """Almacena una respuesta en el cache."""
        path = self._cache_path(key)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "cached_at": datetime.now(timezone.utc).isoformat(),
                        "data": data,
                    },
                    f,
                    ensure_ascii=False,
                )
        except IOError as exc:
            logger.warning("Error escribiendo cache para %s: %s", key, exc)


# ---------------------------------------------------------------------------
# Football API Client
# ---------------------------------------------------------------------------

class FootballAPIClient:
    """
    Cliente principal para football-data.org v4.

    Proporciona metodos para obtener partidos (programados y finalizados),
    clasificaciones, detalles de equipo y detalles de partido individual
    para las 12 competiciones del plan gratuito.
    """

    def __init__(self, api_key: Optional[str] = None) -> None:
        """
        Inicializa el cliente de la API.

        Args:
            api_key: Clave de API. Si no se proporciona, se usa la de config.
        """
        self.api_key: str = api_key or config.FOOTBALL_DATA_API_KEY
        if not self.api_key:
            raise ValueError(
                "FOOTBALL_DATA_API_KEY es requerida. "
                "Configurala en .env o pasala como argumento. "
                "Registrate gratis en https://www.football-data.org/client/register"
            )

        self.session = requests.Session()
        self.session.headers.update({
            "X-Auth-Token": self.api_key,
            "Content-Type": "application/json",
        })

        self.rate_limiter = RateLimiter()
        self.cache = ResponseCache()

    # ------------------------------------------------------------------
    # Request interno
    # ------------------------------------------------------------------

    def _request(
        self,
        endpoint: str,
        params: Optional[dict[str, str]] = None,
        use_cache: bool = True,
    ) -> dict:
        """
        Realiza una peticion a la API con rate limiting y cache.

        Args:
            endpoint: Path del endpoint (ej. '/competitions/PL/matches').
            params:   Parametros de query string.
            use_cache: Si True, intenta leer/escribir del cache.

        Returns:
            Dict con la respuesta JSON de la API.

        Raises:
            ValueError: Si la API key es invalida (403) o recurso no existe (404).
            RuntimeError: Si la peticion falla por motivos de red.
        """
        cache_key = f"{endpoint}_{json.dumps(params or {}, sort_keys=True)}"

        if use_cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached

        # Respetar rate limit
        self.rate_limiter.wait_if_needed()

        url = f"{config.BASE_URL}{endpoint}"
        logger.info("Solicitando %s", url)

        try:
            response = self.session.get(
                url, params=params, timeout=config.REQUEST_TIMEOUT,
            )

            # Manejar rate limit del servidor (429)
            if response.status_code == 429:
                retry_after = int(
                    response.headers.get("X-RequestCounter-Reset", 60)
                )
                logger.warning(
                    "Rate limit de football-data.org alcanzado, "
                    "esperando %d segundos",
                    retry_after,
                )
                time.sleep(retry_after)
                # Reintentar una vez
                self.rate_limiter.wait_if_needed()
                response = self.session.get(
                    url, params=params, timeout=config.REQUEST_TIMEOUT,
                )

            response.raise_for_status()
            data: dict = response.json()

            if use_cache:
                self.cache.set(cache_key, data)

            return data

        except requests.exceptions.HTTPError as exc:
            if exc.response is not None:
                status = exc.response.status_code
                if status == 403:
                    raise ValueError(
                        "API key invalida o nivel de acceso insuficiente. "
                        "Verifica FOOTBALL_DATA_API_KEY en .env"
                    ) from exc
                if status == 404:
                    raise ValueError(
                        f"Recurso no encontrado: {endpoint}. "
                        f"Codigos de competicion validos: "
                        f"{config.COMPETITION_IDS}"
                    ) from exc
            raise
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(
                f"Peticion a football-data.org fallida: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Competiciones
    # ------------------------------------------------------------------

    def get_competitions(self) -> list[dict[str, Any]]:
        """
        Obtiene la lista de competiciones disponibles en el plan free.

        Returns:
            Lista de dicts con informacion de cada competicion:
            code, name, country, type, emblem.
        """
        data = self._request(COMPETITIONS)

        result: list[dict[str, Any]] = []
        for comp in data.get("competitions", []):
            code = comp.get("code", "")
            # Solo incluir competiciones del plan gratuito
            if code in config.COMPETITIONS:
                area = comp.get("area", {})
                result.append({
                    "code": code,
                    "name": comp.get("name", ""),
                    "country": area.get("name", ""),
                    "type": comp.get("type", ""),
                    "emblem": comp.get("emblem", ""),
                })

        return result

    # ------------------------------------------------------------------
    # Partidos
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_match(match: dict) -> dict[str, Any]:
        """
        Transforma un objeto de partido de la API al formato interno.

        Args:
            match: Dict crudo de un partido de la API.

        Returns:
            Dict normalizado con los campos relevantes.
        """
        home = match.get("homeTeam", {})
        away = match.get("awayTeam", {})
        score = match.get("score", {})
        full_time = score.get("fullTime", {})

        return {
            "match_id": match.get("id"),
            "competition": match.get("competition", {}).get("code", ""),
            "matchday": match.get("matchday"),
            "status": match.get("status"),
            "utc_date": match.get("utcDate"),
            "home_team": home.get("name"),
            "home_team_id": home.get("id"),
            "away_team": away.get("name"),
            "away_team_id": away.get("id"),
            "home_score": full_time.get("home"),
            "away_score": full_time.get("away"),
            "winner": score.get("winner"),
            "referees": [
                {"name": r.get("name"), "nationality": r.get("nationality")}
                for r in match.get("referees", [])
            ],
        }

    def get_matches(
        self,
        competition_code: str,
        status: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Obtiene partidos de una competicion con filtros opcionales.

        Args:
            competition_code: Codigo de competicion (ej. 'PL', 'CL').
            status: Filtro de estado: 'SCHEDULED', 'TIMED', 'FINISHED',
                    'IN_PLAY'. Puede combinar: 'SCHEDULED,TIMED'.
            date_from: Fecha de inicio (YYYY-MM-DD).
            date_to: Fecha de fin (YYYY-MM-DD).

        Returns:
            Dict con claves:
            - competition: codigo de competicion
            - matches: lista de partidos normalizados
            - count: cantidad de partidos
        """
        endpoint = COMPETITION_MATCHES.format(code=competition_code)
        params: dict[str, str] = {}
        if status:
            params["status"] = status
        if date_from:
            params["dateFrom"] = date_from
        if date_to:
            params["dateTo"] = date_to

        data = self._request(endpoint, params=params)

        matches = [self._parse_match(m) for m in data.get("matches", [])]

        return {
            "competition": competition_code,
            "matches": matches,
            "count": len(matches),
        }

    def get_scheduled_matches(
        self, competition_code: str,
    ) -> dict[str, Any]:
        """
        Obtiene partidos programados (aun no jugados) de una competicion.

        Args:
            competition_code: Codigo de competicion.

        Returns:
            Dict con matches programados (status SCHEDULED o TIMED).
        """
        return self.get_matches(
            competition_code, status="SCHEDULED,TIMED",
        )

    def get_finished_matches(
        self, competition_code: str,
    ) -> dict[str, Any]:
        """
        Obtiene partidos finalizados de una competicion.

        Args:
            competition_code: Codigo de competicion.

        Returns:
            Dict con matches finalizados (status FINISHED).
        """
        return self.get_matches(competition_code, status="FINISHED")

    def get_all_scheduled(self) -> dict[str, list[dict[str, Any]]]:
        """
        Obtiene partidos programados de TODAS las competiciones del plan free.

        Itera sobre config.COMPETITION_IDS. Si una competicion falla,
        se registra el warning y se continua con las demas.

        Returns:
            Dict[codigo_competicion, lista_de_partidos].
        """
        all_matches: dict[str, list[dict[str, Any]]] = {}

        for code in config.COMPETITION_IDS:
            try:
                result = self.get_scheduled_matches(code)
                matches = result.get("matches", [])
                if matches:
                    all_matches[code] = matches
                    logger.info(
                        "%s: %d partidos programados", code, len(matches),
                    )
                else:
                    logger.debug("%s: sin partidos programados", code)
            except Exception as exc:
                logger.warning(
                    "Error obteniendo partidos programados de %s: %s",
                    code, exc,
                )

        total = sum(len(m) for m in all_matches.values())
        logger.info(
            "Total: %d partidos programados en %d competiciones",
            total, len(all_matches),
        )
        return all_matches

    def get_all_finished(self) -> dict[str, list[dict[str, Any]]]:
        """
        Obtiene partidos finalizados de TODAS las competiciones del plan free.

        Itera sobre config.COMPETITION_IDS. Si una competicion falla,
        se registra el warning y se continua con las demas.

        Returns:
            Dict[codigo_competicion, lista_de_partidos].
        """
        all_matches: dict[str, list[dict[str, Any]]] = {}

        for code in config.COMPETITION_IDS:
            try:
                result = self.get_finished_matches(code)
                matches = result.get("matches", [])
                if matches:
                    all_matches[code] = matches
                    logger.info(
                        "%s: %d partidos finalizados", code, len(matches),
                    )
                else:
                    logger.debug("%s: sin partidos finalizados", code)
            except Exception as exc:
                logger.warning(
                    "Error obteniendo partidos finalizados de %s: %s",
                    code, exc,
                )

        total = sum(len(m) for m in all_matches.values())
        logger.info(
            "Total: %d partidos finalizados en %d competiciones",
            total, len(all_matches),
        )
        return all_matches

    # ------------------------------------------------------------------
    # Clasificacion / Standings
    # ------------------------------------------------------------------

    def get_standings(self, competition_code: str) -> dict[str, Any]:
        """
        Obtiene la tabla de clasificacion de una competicion.

        Busca primero el tipo TOTAL; si no existe, usa la primera disponible.

        Args:
            competition_code: Codigo de competicion (ej. 'PL', 'BL1').

        Returns:
            Dict con claves:
            - competition: nombre de la competicion
            - competition_code: codigo
            - season: temporada (ej. '2025/2026')
            - matchday: jornada actual
            - standings: lista de entradas con position, team, points, etc.
        """
        endpoint = COMPETITION_STANDINGS.format(code=competition_code)
        data = self._request(endpoint)

        standings: list[dict[str, Any]] = []

        # Buscar tabla tipo TOTAL
        for standing_type in data.get("standings", []):
            if standing_type.get("type") == "TOTAL":
                for entry in standing_type.get("table", []):
                    team_data = entry.get("team", {})
                    standings.append({
                        "position": entry.get("position"),
                        "team": team_data.get("name"),
                        "team_id": team_data.get("id"),
                        "team_crest": team_data.get("crest"),
                        "played": entry.get("playedGames"),
                        "won": entry.get("won"),
                        "draw": entry.get("draw"),
                        "lost": entry.get("lost"),
                        "goals_for": entry.get("goalsFor"),
                        "goals_against": entry.get("goalsAgainst"),
                        "goal_difference": entry.get("goalDifference"),
                        "points": entry.get("points"),
                        "form": entry.get("form"),
                    })
                break

        # Fallback: usar la primera tabla disponible
        if not standings and data.get("standings"):
            first = data["standings"][0]
            for entry in first.get("table", []):
                team_data = entry.get("team", {})
                standings.append({
                    "position": entry.get("position"),
                    "team": team_data.get("name"),
                    "team_id": team_data.get("id"),
                    "team_crest": team_data.get("crest"),
                    "played": entry.get("playedGames"),
                    "won": entry.get("won"),
                    "draw": entry.get("draw"),
                    "lost": entry.get("lost"),
                    "goals_for": entry.get("goalsFor"),
                    "goals_against": entry.get("goalsAgainst"),
                    "goal_difference": entry.get("goalDifference"),
                    "points": entry.get("points"),
                    "form": entry.get("form"),
                })

        competition_info = data.get("competition", {})
        season = data.get("season", {})
        start_year = season.get("startDate", "")[:4]
        end_year = season.get("endDate", "")[:4]

        return {
            "competition": competition_info.get("name", ""),
            "competition_code": competition_code,
            "season": f"{start_year}/{end_year}",
            "matchday": season.get("currentMatchday"),
            "standings": standings,
        }

    # ------------------------------------------------------------------
    # Equipo
    # ------------------------------------------------------------------

    def get_team(self, team_id: int) -> dict[str, Any]:
        """
        Obtiene informacion de un equipo y su plantilla.

        Args:
            team_id: ID del equipo en football-data.org.

        Returns:
            Dict con team, team_id, short_name, crest, venue, coach,
            squad (lista de jugadores) y squad_size.
        """
        endpoint = TEAM_DETAIL.format(team_id=team_id)
        data = self._request(endpoint)

        squad: list[dict[str, Any]] = []
        for player in data.get("squad", []):
            squad.append({
                "id": player.get("id"),
                "name": player.get("name"),
                "position": player.get("position"),
                "date_of_birth": player.get("dateOfBirth"),
                "nationality": player.get("nationality"),
                "shirt_number": player.get("shirtNumber"),
            })

        return {
            "team": data.get("name"),
            "team_id": data.get("id"),
            "short_name": data.get("shortName"),
            "crest": data.get("crest"),
            "venue": data.get("venue"),
            "coach": data.get("coach", {}).get("name"),
            "squad": squad,
            "squad_size": len(squad),
        }

    # ------------------------------------------------------------------
    # Detalle de partido
    # ------------------------------------------------------------------

    def get_match_detail(self, match_id: int) -> dict[str, Any]:
        """
        Obtiene el detalle completo de un partido individual.

        Args:
            match_id: ID del partido en football-data.org.

        Returns:
            Dict normalizado con toda la informacion del partido:
            match_id, competition, matchday, status, utc_date,
            home/away team + score, winner, referees, head2head.
        """
        endpoint = MATCH_DETAIL.format(match_id=match_id)
        data = self._request(endpoint)

        parsed = self._parse_match(data)

        # Agregar datos extras que solo aparecen en el detalle
        score = data.get("score", {})
        half_time = score.get("halfTime", {})
        parsed["ht_home"] = half_time.get("home")
        parsed["ht_away"] = half_time.get("away")
        parsed["duration"] = score.get("duration")
        parsed["venue"] = data.get("venue")
        parsed["stage"] = data.get("stage")
        parsed["group"] = data.get("group")

        # Head-to-head si esta disponible
        h2h = data.get("head2head", {})
        if h2h:
            parsed["head2head"] = {
                "number_of_matches": h2h.get("numberOfMatches"),
                "total_goals": h2h.get("totalGoals"),
                "home_wins": h2h.get("homeTeam", {}).get("wins"),
                "away_wins": h2h.get("awayTeam", {}).get("wins"),
                "draws": h2h.get("homeTeam", {}).get("draws"),
            }

        return parsed

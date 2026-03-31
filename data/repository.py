"""
Capa de persistencia local para partidos y ratings ELO.

Lee y escribe archivos JSON en disco.  Proporciona metodos de
consulta y estadisticas basicas sobre los partidos almacenados.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import DATA_DIR, ELO_RATINGS_FILE, MATCHES_FILE

logger = logging.getLogger(__name__)


class MatchRepository:
    """Repositorio local de partidos y ratings ELO en formato JSON."""

    # ------------------------------------------------------------------
    # Construccion
    # ------------------------------------------------------------------

    def __init__(
        self,
        matches_file: Optional[str] = None,
        elo_file: Optional[str] = None,
    ) -> None:
        """Inicializa el repositorio.

        Parameters
        ----------
        matches_file:
            Ruta al archivo JSON de partidos.
            Si es ``None`` usa ``config.MATCHES_FILE``.
        elo_file:
            Ruta al archivo JSON de ratings ELO.
            Si es ``None`` usa ``config.ELO_RATINGS_FILE``.
        """
        self._matches_path = Path(matches_file or MATCHES_FILE)
        self._elo_path = Path(elo_file or ELO_RATINGS_FILE)

        # Crear directorios padres si no existen
        self._matches_path.parent.mkdir(parents=True, exist_ok=True)
        self._elo_path.parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Partidos – persistencia
    # ------------------------------------------------------------------

    def save_matches(self, matches: list[dict]) -> None:
        """Guarda partidos fusionandolos con los ya existentes.

        Los partidos se identifican por ``match_id``.  Si un partido ya
        existe se sobreescribe con los datos nuevos; los que no estan en
        *matches* se conservan intactos.

        Parameters
        ----------
        matches:
            Lista de diccionarios de partido.  Cada dict debe contener
            al menos: ``match_id``, ``competition``, ``home_team``,
            ``away_team``, ``status``, ``utc_date``, ``home_score``,
            ``away_score``.
        """
        existing = self.load_matches()

        # Indexar existentes por match_id para merge O(n)
        index: dict[int, dict] = {m["match_id"]: m for m in existing}

        for match in matches:
            mid = match.get("match_id")
            if mid is None:
                logger.warning("Partido sin match_id ignorado: %s", match)
                continue
            index[mid] = match

        merged = list(index.values())

        try:
            with open(self._matches_path, "w", encoding="utf-8") as fh:
                json.dump(merged, fh, ensure_ascii=False, indent=2)
            logger.info(
                "Guardados %d partidos en %s", len(merged), self._matches_path
            )
        except OSError as exc:
            logger.error("Error al guardar partidos: %s", exc)
            raise

    def load_matches(self) -> list[dict]:
        """Carga todos los partidos del archivo JSON local.

        Returns
        -------
        list[dict]
            Lista de diccionarios de partido.  Devuelve lista vacia si
            el archivo no existe o no es JSON valido.
        """
        if not self._matches_path.exists():
            logger.debug("Archivo de partidos no encontrado: %s", self._matches_path)
            return []

        try:
            with open(self._matches_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            logger.error(
                "Error decodificando JSON de partidos (%s): %s",
                self._matches_path,
                exc,
            )
            return []
        except OSError as exc:
            logger.error("Error leyendo archivo de partidos: %s", exc)
            return []

        if not isinstance(data, list):
            logger.warning(
                "Se esperaba una lista en %s, se obtuvo %s",
                self._matches_path,
                type(data).__name__,
            )
            return []

        return data

    # ------------------------------------------------------------------
    # Partidos – consultas
    # ------------------------------------------------------------------

    def get_scheduled(self) -> list[dict]:
        """Devuelve partidos programados (SCHEDULED o TIMED).

        Returns
        -------
        list[dict]
            Partidos cuyo ``status`` es ``"SCHEDULED"`` o ``"TIMED"``.
        """
        return [
            m
            for m in self.load_matches()
            if m.get("status") in ("SCHEDULED", "TIMED")
        ]

    def get_finished(self) -> list[dict]:
        """Devuelve partidos finalizados.

        Returns
        -------
        list[dict]
            Partidos cuyo ``status`` es ``"FINISHED"``.
        """
        return [
            m for m in self.load_matches() if m.get("status") == "FINISHED"
        ]

    def get_team_matches(self, team_name: str) -> list[dict]:
        """Filtra partidos donde participa un equipo dado.

        La comparacion es *case-insensitive* y admite coincidencia
        parcial (``"liver"`` encuentra ``"Liverpool FC"``).

        Parameters
        ----------
        team_name:
            Nombre (o fragmento) del equipo a buscar.

        Returns
        -------
        list[dict]
            Partidos que coinciden con la busqueda.
        """
        needle = team_name.lower()
        return [
            m
            for m in self.load_matches()
            if needle in m.get("home_team", "").lower()
            or needle in m.get("away_team", "").lower()
        ]

    def get_match_by_id(self, match_id: int) -> Optional[dict]:
        """Devuelve un partido concreto por su ``match_id``.

        Parameters
        ----------
        match_id:
            Identificador unico del partido.

        Returns
        -------
        dict or None
            Diccionario del partido, o ``None`` si no existe.
        """
        for m in self.load_matches():
            if m.get("match_id") == match_id:
                return m
        return None

    def get_competition_matches(self, competition_code: str) -> list[dict]:
        """Filtra partidos de una competicion concreta.

        Parameters
        ----------
        competition_code:
            Codigo de competicion (ej. ``"PL"``, ``"CL"``).
            Comparacion case-insensitive.

        Returns
        -------
        list[dict]
            Partidos de la competicion indicada.
        """
        code = competition_code.upper()
        return [
            m
            for m in self.load_matches()
            if m.get("competition", "").upper() == code
        ]

    # ------------------------------------------------------------------
    # Estadisticas de equipo
    # ------------------------------------------------------------------

    def get_team_stats(self, team_name: str) -> dict:
        """Calcula estadisticas basicas de un equipo a partir de partidos finalizados.

        Parameters
        ----------
        team_name:
            Nombre (o fragmento) del equipo.  Se usa coincidencia
            parcial case-insensitive igual que :meth:`get_team_matches`.

        Returns
        -------
        dict
            Diccionario con claves: ``games_played``, ``wins``,
            ``draws``, ``losses``, ``goals_for``, ``goals_against``,
            ``avg_goals_scored``, ``avg_goals_conceded``, ``home_wins``,
            ``away_wins``.  Si no hay datos devuelve todo en cero.
        """
        needle = team_name.lower()
        finished = self.get_finished()

        stats: dict = {
            "games_played": 0,
            "wins": 0,
            "draws": 0,
            "losses": 0,
            "goals_for": 0,
            "goals_against": 0,
            "avg_goals_scored": 0.0,
            "avg_goals_conceded": 0.0,
            "home_wins": 0,
            "away_wins": 0,
        }

        for m in finished:
            home = m.get("home_team", "").lower()
            away = m.get("away_team", "").lower()

            home_score = m.get("home_score")
            away_score = m.get("away_score")

            # Determinar si el equipo participa y en que rol
            is_home = needle in home
            is_away = needle in away

            if not (is_home or is_away):
                continue

            # Marcadores pueden ser None si el partido no tiene datos
            if home_score is None or away_score is None:
                continue

            try:
                hs = int(home_score)
                as_ = int(away_score)
            except (ValueError, TypeError):
                continue

            stats["games_played"] += 1

            if is_home:
                stats["goals_for"] += hs
                stats["goals_against"] += as_
                if hs > as_:
                    stats["wins"] += 1
                    stats["home_wins"] += 1
                elif hs == as_:
                    stats["draws"] += 1
                else:
                    stats["losses"] += 1
            else:
                # is_away
                stats["goals_for"] += as_
                stats["goals_against"] += hs
                if as_ > hs:
                    stats["wins"] += 1
                    stats["away_wins"] += 1
                elif as_ == hs:
                    stats["draws"] += 1
                else:
                    stats["losses"] += 1

        gp = stats["games_played"]
        if gp > 0:
            stats["avg_goals_scored"] = round(stats["goals_for"] / gp, 2)
            stats["avg_goals_conceded"] = round(stats["goals_against"] / gp, 2)

        return stats

    # ------------------------------------------------------------------
    # ELO ratings
    # ------------------------------------------------------------------

    def save_elo_ratings(self, ratings: dict[str, float]) -> None:
        """Guarda el diccionario de ratings ELO en JSON.

        Parameters
        ----------
        ratings:
            Mapa ``{nombre_equipo: rating_elo}``.
        """
        try:
            with open(self._elo_path, "w", encoding="utf-8") as fh:
                json.dump(ratings, fh, ensure_ascii=False, indent=2)
            logger.info(
                "Guardados %d ratings ELO en %s", len(ratings), self._elo_path
            )
        except OSError as exc:
            logger.error("Error al guardar ratings ELO: %s", exc)
            raise

    def load_elo_ratings(self) -> dict[str, float]:
        """Carga ratings ELO desde JSON.

        Returns
        -------
        dict[str, float]
            Mapa ``{nombre_equipo: rating_elo}``.
            Devuelve dict vacio si el archivo no existe o es invalido.
        """
        if not self._elo_path.exists():
            logger.debug("Archivo ELO no encontrado: %s", self._elo_path)
            return {}

        try:
            with open(self._elo_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            logger.error(
                "Error decodificando JSON de ELO (%s): %s",
                self._elo_path,
                exc,
            )
            return {}
        except OSError as exc:
            logger.error("Error leyendo archivo ELO: %s", exc)
            return {}

        if not isinstance(data, dict):
            logger.warning(
                "Se esperaba un dict en %s, se obtuvo %s",
                self._elo_path,
                type(data).__name__,
            )
            return {}

        return data

    # ------------------------------------------------------------------
    # Metadatos
    # ------------------------------------------------------------------

    def get_last_update(self) -> Optional[str]:
        """Devuelve la fecha de ultima modificacion del archivo de partidos.

        Returns
        -------
        str or None
            Timestamp ISO-8601 en UTC, o ``None`` si el archivo no
            existe.
        """
        if not self._matches_path.exists():
            return None

        try:
            mtime = self._matches_path.stat().st_mtime
            dt = datetime.fromtimestamp(mtime, tz=timezone.utc)
            return dt.isoformat()
        except OSError as exc:
            logger.error("Error obteniendo mtime de %s: %s", self._matches_path, exc)
            return None

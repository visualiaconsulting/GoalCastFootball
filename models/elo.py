"""
Modelo ELO para prediccion de partidos de futbol.

Implementa un sistema de rating ELO adaptado al futbol:
- Ratings dinamicos actualizados tras cada partido historico.
- Ventaja de local configurable.
- Conversion de ratings a probabilidades 1X2 con estimacion
  empirica de probabilidad de empate.

No requiere dependencias externas (solo math de la stdlib).
"""

import logging
import math
from typing import Any

from config import ELO_HOME_ADVANTAGE, ELO_INITIAL_RATING, ELO_K_FACTOR

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constantes internas para conversion ELO -> 1X2
# ---------------------------------------------------------------------------
_DRAW_FACTOR: float = 0.26      # Base de probabilidad de empate (~media historica futbol)
_MAX_DRAW: float = 0.36         # Techo para probabilidad de empate
_MIN_DRAW: float = 0.10         # Piso para probabilidad de empate
_ELO_DIVISOR: float = 400.0     # Divisor estandar de la formula ELO
_DRAW_SCALING: float = 800.0    # Escalado para atenuar empate segun diferencia de rating


class EloModel:
    """Sistema de rating ELO adaptado a futbol profesional.

    Attributes:
        initial_rating: Rating asignado a equipos nuevos.
        k_factor: Factor de ajuste por partido (sensibilidad).
        home_advantage: Puntos ELO adicionales para el equipo local.
        ratings: Diccionario {nombre_equipo: rating_actual}.
    """

    def __init__(
        self,
        initial_rating: float | None = None,
        k_factor: float | None = None,
        home_advantage: float | None = None,
    ) -> None:
        self.initial_rating: float = (
            initial_rating if initial_rating is not None else ELO_INITIAL_RATING
        )
        self.k_factor: float = (
            k_factor if k_factor is not None else ELO_K_FACTOR
        )
        self.home_advantage: float = (
            home_advantage if home_advantage is not None else ELO_HOME_ADVANTAGE
        )
        self.ratings: dict[str, float] = {}

        logger.info(
            "EloModel inicializado  |  initial=%.1f  k=%.1f  home_adv=%.1f",
            self.initial_rating,
            self.k_factor,
            self.home_advantage,
        )

    # ------------------------------------------------------------------
    # Gestion de ratings
    # ------------------------------------------------------------------

    def get_rating(self, team_name: str) -> float:
        """Devuelve el rating actual de un equipo.

        Si el equipo no se ha visto antes, devuelve ``initial_rating``.

        Args:
            team_name: Nombre del equipo (tal como viene de la API).

        Returns:
            Rating ELO actual del equipo.
        """
        return self.ratings.get(team_name, self.initial_rating)

    def set_ratings(self, ratings: dict[str, float]) -> None:
        """Carga masiva de ratings (p.ej. desde JSON persistido).

        Args:
            ratings: Diccionario {nombre_equipo: rating}.
        """
        self.ratings.update(ratings)
        logger.info("Ratings cargados para %d equipos.", len(ratings))

    def get_all_ratings(self) -> dict[str, float]:
        """Devuelve una copia de todos los ratings almacenados.

        Returns:
            Diccionario {nombre_equipo: rating}.
        """
        return dict(self.ratings)

    # ------------------------------------------------------------------
    # Formulas ELO base
    # ------------------------------------------------------------------

    @staticmethod
    def expected_score(rating_a: float, rating_b: float) -> float:
        """Calcula el resultado esperado de *A* frente a *B*.

        Formula estandar:
            E_a = 1 / (1 + 10^((rating_b - rating_a) / 400))

        Args:
            rating_a: Rating del jugador/equipo A.
            rating_b: Rating del jugador/equipo B.

        Returns:
            Valor entre 0.0 y 1.0 representando la expectativa de A.
        """
        exponent = (rating_b - rating_a) / _ELO_DIVISOR
        return 1.0 / (1.0 + math.pow(10.0, exponent))

    def update_rating(
        self, current_rating: float, expected: float, actual: float
    ) -> float:
        """Calcula el nuevo rating tras un partido.

        Formula:
            new_rating = current_rating + k_factor * (actual - expected)

        Args:
            current_rating: Rating antes del partido.
            expected: Resultado esperado (de ``expected_score``).
            actual: Resultado real (1.0 = victoria, 0.5 = empate, 0.0 = derrota).

        Returns:
            Nuevo rating actualizado.
        """
        return current_rating + self.k_factor * (actual - expected)

    # ------------------------------------------------------------------
    # Procesamiento de partidos
    # ------------------------------------------------------------------

    def process_match(
        self,
        home_team: str,
        away_team: str,
        home_goals: int,
        away_goals: int,
    ) -> dict[str, float]:
        """Procesa un partido finalizado y actualiza los ratings.

        1. Obtiene ratings actuales.
        2. Calcula expected scores (con ventaja de local).
        3. Determina resultados reales (1 / 0.5 / 0).
        4. Actualiza ambos ratings.

        Args:
            home_team: Nombre del equipo local.
            away_team: Nombre del equipo visitante.
            home_goals: Goles del local.
            away_goals: Goles del visitante.

        Returns:
            Diccionario con ratings antes/despues y expected scores.
        """
        home_elo_before = self.get_rating(home_team)
        away_elo_before = self.get_rating(away_team)

        # Ajustar home por ventaja de local para el calculo de expectativa
        home_adjusted = home_elo_before + self.home_advantage
        home_expected = self.expected_score(home_adjusted, away_elo_before)
        away_expected = 1.0 - home_expected

        # Resultado real
        if home_goals > away_goals:
            home_actual, away_actual = 1.0, 0.0
        elif home_goals < away_goals:
            home_actual, away_actual = 0.0, 1.0
        else:
            home_actual, away_actual = 0.5, 0.5

        # Actualizar ratings (sin ventaja de local en el rating almacenado)
        home_elo_after = self.update_rating(
            home_elo_before, home_expected, home_actual
        )
        away_elo_after = self.update_rating(
            away_elo_before, away_expected, away_actual
        )

        self.ratings[home_team] = home_elo_after
        self.ratings[away_team] = away_elo_after

        logger.debug(
            "%s (%.0f->%.0f) vs %s (%.0f->%.0f)  %d-%d",
            home_team,
            home_elo_before,
            home_elo_after,
            away_team,
            away_elo_before,
            away_elo_after,
            home_goals,
            away_goals,
        )

        return {
            "home_elo_before": home_elo_before,
            "home_elo_after": home_elo_after,
            "away_elo_before": away_elo_before,
            "away_elo_after": away_elo_after,
            "home_expected": home_expected,
            "away_expected": away_expected,
        }

    def process_historical(self, matches: list[dict[str, Any]]) -> None:
        """Procesa una lista de partidos historicos para calibrar los ratings.

        Solo considera partidos con ``status == "FINISHED"`` y con marcador
        completo (``fullTime.home`` y ``fullTime.away`` no ``None``).

        Los partidos se ordenan por ``utcDate`` antes de procesarse para
        respetar la cronologia.

        Args:
            matches: Lista de dicts tal como vienen del repositorio/API.
                     Cada dict debe tener al menos:
                     - ``utcDate``  (str ISO 8601)
                     - ``status``   ("FINISHED", "SCHEDULED", ...)
                     - ``homeTeam.name``
                     - ``awayTeam.name``
                     - ``score.fullTime.home``  (int | None)
                     - ``score.fullTime.away``  (int | None)
        """
        # Ordenar cronologicamente
        sorted_matches = sorted(
            matches, key=lambda m: m.get("utcDate", "")
        )

        processed = 0
        for match in sorted_matches:
            if match.get("status") != "FINISHED":
                continue

            score = match.get("score", {})
            full_time = score.get("fullTime", {}) if score else {}

            home_goals = full_time.get("home") if full_time else None
            away_goals = full_time.get("away") if full_time else None

            if home_goals is None or away_goals is None:
                continue

            home_team_info = match.get("homeTeam", {})
            away_team_info = match.get("awayTeam", {})
            home_name: str = home_team_info.get("name", "") if home_team_info else ""
            away_name: str = away_team_info.get("name", "") if away_team_info else ""

            if not home_name or not away_name:
                continue

            self.process_match(home_name, away_name, int(home_goals), int(away_goals))
            processed += 1

        logger.info(
            "Procesados %d partidos historicos. Equipos con rating: %d.",
            processed,
            len(self.ratings),
        )

    # ------------------------------------------------------------------
    # Prediccion 1X2
    # ------------------------------------------------------------------

    def win_probabilities(
        self, home_team: str, away_team: str
    ) -> dict[str, float]:
        """Calcula probabilidades 1X2 a partir de los ratings ELO.

        Metodo:
        1. Obtiene ratings y aplica ventaja de local.
        2. Calcula expectativa logistica (home expected).
        3. Estima probabilidad de empate con aproximacion empirica:
           ``p_draw = draw_factor * (1 - |d| / 800)``  acotado a [min, max].
        4. Distribuye la probabilidad restante proporcionalmente.

        Args:
            home_team: Nombre del equipo local.
            away_team: Nombre del equipo visitante.

        Returns:
            Diccionario con claves:
            - ``home_win``: probabilidad de victoria local  (0..1)
            - ``draw``:     probabilidad de empate          (0..1)
            - ``away_win``: probabilidad de victoria visitante (0..1)
            - ``home_elo``: rating actual del local (sin ajuste)
            - ``away_elo``: rating actual del visitante
        """
        home_rating = self.get_rating(home_team)
        away_rating = self.get_rating(away_team)

        home_elo_adj = home_rating + self.home_advantage
        d = home_elo_adj - away_rating

        # Expectativa logistica
        e_home = 1.0 / (1.0 + math.pow(10.0, -d / _ELO_DIVISOR))
        e_away = 1.0 - e_home

        # Probabilidad de empate empirica
        p_draw = _DRAW_FACTOR * (1.0 - abs(d) / _DRAW_SCALING)
        p_draw = max(_MIN_DRAW, min(_MAX_DRAW, p_draw))

        # Distribuir el resto proporcionalmente
        remaining = 1.0 - p_draw
        p_home = remaining * e_home
        p_away = remaining * e_away

        return {
            "home_win": p_home,
            "draw": p_draw,
            "away_win": p_away,
            "home_elo": home_rating,
            "away_elo": away_rating,
        }

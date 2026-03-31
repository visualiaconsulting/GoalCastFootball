"""
Modelo de distribucion de Poisson para prediccion de partidos de futbol.

Calcula probabilidades de marcador asumiendo que los goles de cada equipo
siguen distribuciones de Poisson independientes. La tasa esperada (lambda)
se obtiene a partir de la fuerza ofensiva/defensiva del equipo relativa
al promedio de la liga.

Referencia estadistica:
    P(X = k) = (lambda^k * e^(-lambda)) / k!
    donde lambda = attack_strength * defense_strength * league_average

Uso tipico:
    >>> model = PoissonModel()
    >>> prediction = model.predict("Liverpool FC", "Arsenal FC", matches)
"""

import logging
from typing import Any

import numpy as np
from scipy.stats import poisson

from config import POISSON_MAX_GOALS

logger = logging.getLogger(__name__)

# Numero minimo de partidos finalizados para generar predicciones fiables
_MIN_FINISHED_MATCHES = 5


class PoissonModel:
    """
    Modelo de prediccion basado en la distribucion de Poisson.

    Genera una matriz de probabilidades de marcador (max_goals+1 x max_goals+1)
    y a partir de ella deriva probabilidades 1X2, Over/Under 2.5, BTTS
    y los marcadores exactos mas probables.
    """

    def __init__(self, max_goals: int | None = None) -> None:
        """
        Inicializa el modelo.

        Args:
            max_goals: Maximo de goles a considerar por equipo en la matriz.
                       Por defecto usa ``config.POISSON_MAX_GOALS`` (6).
        """
        self.max_goals: int = max_goals if max_goals is not None else POISSON_MAX_GOALS

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    @staticmethod
    def _is_finished_with_score(match: dict[str, Any]) -> bool:
        """Devuelve True si el partido esta finalizado y tiene marcador."""
        return (
            match.get("status") == "FINISHED"
            and match.get("home_score") is not None
            and match.get("away_score") is not None
        )

    # ------------------------------------------------------------------
    # Promedios de liga
    # ------------------------------------------------------------------

    @staticmethod
    def calculate_league_averages(matches: list[dict[str, Any]]) -> dict[str, float]:
        """
        Calcula promedios de goles de la liga a partir de partidos finalizados.

        Solo considera partidos con status ``FINISHED`` y marcadores no nulos.

        Args:
            matches: Lista de dicts de partidos (formato interno del cliente API).

        Returns:
            Dict con claves:
            - ``avg_home_goals``: promedio de goles anotados por equipos locales.
            - ``avg_away_goals``: promedio de goles anotados por equipos visitantes.
            - ``avg_total_goals``: promedio de goles totales por partido.
        """
        total_home_goals = 0
        total_away_goals = 0
        count = 0

        for m in matches:
            if (
                m.get("status") == "FINISHED"
                and m.get("home_score") is not None
                and m.get("away_score") is not None
            ):
                total_home_goals += m["home_score"]
                total_away_goals += m["away_score"]
                count += 1

        if count == 0:
            logger.warning("Sin partidos finalizados para calcular promedios de liga")
            return {
                "avg_home_goals": 1.5,
                "avg_away_goals": 1.2,
                "avg_total_goals": 2.7,
            }

        avg_home = total_home_goals / count
        avg_away = total_away_goals / count

        logger.debug(
            "Promedios de liga: home=%.3f  away=%.3f  total=%.3f  (%d partidos)",
            avg_home, avg_away, avg_home + avg_away, count,
        )

        return {
            "avg_home_goals": avg_home,
            "avg_away_goals": avg_away,
            "avg_total_goals": avg_home + avg_away,
        }

    # ------------------------------------------------------------------
    # Fuerza de equipo
    # ------------------------------------------------------------------

    @staticmethod
    def calculate_team_strength(
        team_name: str,
        matches: list[dict[str, Any]],
        league_avg: dict[str, float],
    ) -> dict[str, Any]:
        """
        Calcula la fuerza ofensiva y defensiva de un equipo relativa a la liga.

        Para cada rol (local / visitante) se calcula:
          - ``attack_strength``  = (goles a favor / partidos jugados) / promedio liga
          - ``defense_strength`` = (goles en contra / partidos jugados) / promedio liga

        Un valor > 1.0 indica rendimiento por encima del promedio (ofensivo)
        o que concede mas goles que el promedio (defensivo).

        Args:
            team_name:  Nombre exacto del equipo (tal como viene de la API).
            matches:    Lista completa de partidos (incluye finalizados y no).
            league_avg: Dict devuelto por :meth:`calculate_league_averages`.

        Returns:
            Dict con claves:
            - ``attack_strength_home``: fuerza ofensiva como local.
            - ``attack_strength_away``: fuerza ofensiva como visitante.
            - ``defense_strength_home``: fuerza defensiva como local (goles
              recibidos relativo al promedio de goles visitantes de la liga).
            - ``defense_strength_away``: fuerza defensiva como visitante (goles
              recibidos relativo al promedio de goles locales de la liga).
            - ``home_games``: partidos jugados como local.
            - ``away_games``: partidos jugados como visitante.
        """
        home_goals_scored = 0
        home_goals_conceded = 0
        home_games = 0

        away_goals_scored = 0
        away_goals_conceded = 0
        away_games = 0

        for m in matches:
            if (
                m.get("status") != "FINISHED"
                or m.get("home_score") is None
                or m.get("away_score") is None
            ):
                continue

            if m.get("home_team") == team_name:
                home_goals_scored += m["home_score"]
                home_goals_conceded += m["away_score"]
                home_games += 1
            elif m.get("away_team") == team_name:
                away_goals_scored += m["away_score"]
                away_goals_conceded += m["home_score"]
                away_games += 1

        avg_home = league_avg["avg_home_goals"]
        avg_away = league_avg["avg_away_goals"]

        # Fuerza ofensiva como local
        if home_games > 0 and avg_home > 0:
            attack_home = (home_goals_scored / home_games) / avg_home
        else:
            attack_home = 1.0

        # Fuerza ofensiva como visitante
        if away_games > 0 and avg_away > 0:
            attack_away = (away_goals_scored / away_games) / avg_away
        else:
            attack_away = 1.0

        # Fuerza defensiva como local: goles recibidos en casa vs promedio
        # visitante de la liga
        if home_games > 0 and avg_away > 0:
            defense_home = (home_goals_conceded / home_games) / avg_away
        else:
            defense_home = 1.0

        # Fuerza defensiva como visitante: goles recibidos fuera vs promedio
        # local de la liga
        if away_games > 0 and avg_home > 0:
            defense_away = (away_goals_conceded / away_games) / avg_home
        else:
            defense_away = 1.0

        logger.debug(
            "Fuerza de %s: atk_h=%.3f atk_a=%.3f def_h=%.3f def_a=%.3f "
            "(H:%d A:%d)",
            team_name, attack_home, attack_away, defense_home, defense_away,
            home_games, away_games,
        )

        return {
            "attack_strength_home": attack_home,
            "attack_strength_away": attack_away,
            "defense_strength_home": defense_home,
            "defense_strength_away": defense_away,
            "home_games": home_games,
            "away_games": away_games,
        }

    # ------------------------------------------------------------------
    # Probabilidades individuales
    # ------------------------------------------------------------------

    @staticmethod
    def expected_goals(
        attack: float,
        defense: float,
        league_avg: float,
    ) -> float:
        """
        Calcula los goles esperados (lambda) para un equipo en un partido.

        lambda = attack * defense * league_average

        Args:
            attack:     Fuerza ofensiva del equipo (en su rol: local/visitante).
            defense:    Fuerza defensiva del rival (en su rol: visitante/local).
            league_avg: Promedio de goles de la liga para ese rol.

        Returns:
            Goles esperados (float >= 0). Se aplica un minimo de 0.1 para
            evitar lambdas degeneradas.
        """
        lam = attack * defense * league_avg
        return max(lam, 0.1)

    @staticmethod
    def score_probability(goals: int, expected: float) -> float:
        """
        Calcula P(X = goals) usando la distribucion de Poisson.

        Args:
            goals:    Numero de goles (entero >= 0).
            expected: Goles esperados (lambda, float > 0).

        Returns:
            Probabilidad entre 0 y 1.
        """
        return float(poisson.pmf(goals, expected))

    # ------------------------------------------------------------------
    # Matriz de marcadores
    # ------------------------------------------------------------------

    def generate_score_matrix(
        self,
        lambda_home: float,
        lambda_away: float,
    ) -> np.ndarray:
        """
        Genera una matriz de probabilidades de marcador.

        Asume independencia entre los goles de cada equipo:
            P(home=h, away=a) = P_poisson(h, lambda_home) * P_poisson(a, lambda_away)

        Args:
            lambda_home: Goles esperados del equipo local.
            lambda_away: Goles esperados del equipo visitante.

        Returns:
            ndarray de forma (max_goals+1, max_goals+1) donde
            ``matrix[h][a]`` = P(home=h, away=a).
        """
        size = self.max_goals + 1
        home_probs = poisson.pmf(np.arange(size), lambda_home)
        away_probs = poisson.pmf(np.arange(size), lambda_away)

        # Producto exterior: matriz[h][a] = P(home=h) * P(away=a)
        matrix: np.ndarray = np.outer(home_probs, away_probs)

        return matrix

    # ------------------------------------------------------------------
    # Prediccion principal
    # ------------------------------------------------------------------

    def predict(
        self,
        home_team: str,
        away_team: str,
        matches: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Genera prediccion completa para un partido usando el modelo Poisson.

        Pasos:
        1. Filtra partidos finalizados y calcula promedios de liga.
        2. Calcula fuerza de ambos equipos.
        3. Calcula lambdas (goles esperados) para local y visitante.
        4. Genera la matriz de marcadores.
        5. Deriva probabilidades 1X2, Over/Under 2.5, BTTS y top marcadores.

        Args:
            home_team: Nombre del equipo local.
            away_team: Nombre del equipo visitante.
            matches:   Lista de todos los partidos de la liga/competicion.

        Returns:
            Dict con:
            - ``home_win``, ``draw``, ``away_win``: probabilidades 1X2 (0..1).
            - ``over_25``, ``under_25``: probabilidades Over/Under 2.5 goles.
            - ``btts_yes``, ``btts_no``: probabilidades ambos marcan.
            - ``top_scores``: lista de tuplas (home_goals, away_goals, prob).
            - ``lambda_home``, ``lambda_away``: goles esperados.
            - ``data_points``: partidos finalizados usados.
            - ``insufficient_data``: True si los datos son insuficientes.
        """
        # --- Filtrar partidos finalizados ---
        finished = [m for m in matches if self._is_finished_with_score(m)]
        data_points = len(finished)

        logger.info(
            "Prediccion Poisson: %s vs %s  (%d partidos finalizados)",
            home_team, away_team, data_points,
        )

        # --- Datos insuficientes: devolver probabilidades neutrales ---
        if data_points < _MIN_FINISHED_MATCHES:
            logger.warning(
                "Datos insuficientes (%d < %d) para %s vs %s. "
                "Devolviendo probabilidades neutrales.",
                data_points, _MIN_FINISHED_MATCHES, home_team, away_team,
            )
            return {
                "home_win": 1.0 / 3.0,
                "draw": 1.0 / 3.0,
                "away_win": 1.0 / 3.0,
                "over_25": 0.5,
                "under_25": 0.5,
                "btts_yes": 0.5,
                "btts_no": 0.5,
                "top_scores": [
                    (1, 1, 0.20),
                    (1, 0, 0.15),
                    (0, 1, 0.15),
                    (2, 1, 0.10),
                    (0, 0, 0.10),
                ],
                "lambda_home": 1.5,
                "lambda_away": 1.2,
                "data_points": data_points,
                "insufficient_data": True,
            }

        # --- 1. Promedios de liga ---
        league_avg = self.calculate_league_averages(matches)

        # --- 2. Fuerza de cada equipo ---
        home_strength = self.calculate_team_strength(
            home_team, matches, league_avg,
        )
        away_strength = self.calculate_team_strength(
            away_team, matches, league_avg,
        )

        # --- 3. Goles esperados ---
        # Local: ataque local del home * defensa visitante del away * avg_home
        lambda_home = self.expected_goals(
            attack=home_strength["attack_strength_home"],
            defense=away_strength["defense_strength_away"],
            league_avg=league_avg["avg_home_goals"],
        )

        # Visitante: ataque visitante del away * defensa local del home * avg_away
        lambda_away = self.expected_goals(
            attack=away_strength["attack_strength_away"],
            defense=home_strength["defense_strength_home"],
            league_avg=league_avg["avg_away_goals"],
        )

        logger.debug(
            "Lambdas: home=%.3f  away=%.3f", lambda_home, lambda_away,
        )

        # --- 4. Matriz de marcadores ---
        matrix = self.generate_score_matrix(lambda_home, lambda_away)

        # --- 5. Derivar probabilidades ---
        home_win = 0.0
        draw = 0.0
        away_win = 0.0
        over_25 = 0.0
        btts_yes = 0.0
        scores: list[tuple[int, int, float]] = []

        size = self.max_goals + 1
        for h in range(size):
            for a in range(size):
                prob = float(matrix[h][a])
                scores.append((h, a, prob))

                if h > a:
                    home_win += prob
                elif h == a:
                    draw += prob
                else:
                    away_win += prob

                if h + a >= 3:
                    over_25 += prob

                if h >= 1 and a >= 1:
                    btts_yes += prob

        under_25 = 1.0 - over_25
        btts_no = 1.0 - btts_yes

        # Top 5 marcadores mas probables
        scores.sort(key=lambda x: x[2], reverse=True)
        top_scores = scores[:5]

        logger.info(
            "Resultado Poisson %s vs %s: "
            "1=%.1f%%  X=%.1f%%  2=%.1f%%  O2.5=%.1f%%  BTTS=%.1f%%",
            home_team, away_team,
            home_win * 100, draw * 100, away_win * 100,
            over_25 * 100, btts_yes * 100,
        )

        return {
            "home_win": home_win,
            "draw": draw,
            "away_win": away_win,
            "over_25": over_25,
            "under_25": under_25,
            "btts_yes": btts_yes,
            "btts_no": btts_no,
            "top_scores": top_scores,
            "lambda_home": lambda_home,
            "lambda_away": lambda_away,
            "data_points": data_points,
            "insufficient_data": False,
        }

"""
Motor combinado de prediccion de partidos.

Fusiona los modelos Poisson y ELO para generar probabilidades 1X2,
Over/Under 2.5, BTTS (Both Teams To Score), marcadores exactos mas
probables y un indice de confianza del pronostico.

Pesos por defecto:
    - Poisson: 0.6  (modela goles esperados, marcadores, over/under, BTTS)
    - ELO:     0.4  (modela fuerza relativa basada en resultados historicos)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from models.poisson import PoissonModel
from models.elo import EloModel
from config import POISSON_WEIGHT, ELO_WEIGHT

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Dataclass de prediccion
# ---------------------------------------------------------------------------

@dataclass
class MatchPrediction:
    """Resultado completo de la prediccion de un partido."""

    # Identificacion del partido
    home_team: str
    away_team: str
    competition: str
    match_date: str

    # 1X2 combinado (Poisson + ELO)
    home_win: float
    draw: float
    away_win: float

    # Over/Under 2.5 goles (solo Poisson)
    over_25: float
    under_25: float

    # Ambos marcan (solo Poisson)
    btts_yes: float
    btts_no: float

    # Top 5 marcadores exactos mas probables (solo Poisson)
    # Cada elemento: (goles_local, goles_visitante, probabilidad)
    top_scores: list[tuple[int, int, float]]

    # Goles esperados (solo Poisson)
    expected_home_goals: float
    expected_away_goals: float

    # Ratings ELO actuales
    home_elo: float
    away_elo: float

    # Confianza del pronostico (0-100)
    confidence: float

    # Pronostico recomendado: "HOME", "DRAW" o "AWAY"
    prediction: str

    # Bandera de datos insuficientes
    insufficient_data: bool = False

    # Identificador unico del partido (del repositorio)
    match_id: int = 0

    # Resultados individuales de cada modelo (transparencia)
    poisson_home_win: float = 0.0
    poisson_draw: float = 0.0
    poisson_away_win: float = 0.0
    elo_home_win: float = 0.0
    elo_draw: float = 0.0
    elo_away_win: float = 0.0

    # ---- Campos extendidos para analisis detallado ----

    # Matriz completa de marcadores (7x7 aplanada como lista de listas)
    # score_matrix[h][a] = probabilidad de marcador h-a
    score_matrix: list[list[float]] = field(default_factory=list)

    # Distribucion de goles individual (0..6) para cada equipo
    home_goals_dist: list[float] = field(default_factory=list)
    away_goals_dist: list[float] = field(default_factory=list)

    # Fuerza ofensiva/defensiva de cada equipo
    home_attack_strength: float = 1.0
    home_defense_strength: float = 1.0
    away_attack_strength: float = 1.0
    away_defense_strength: float = 1.0

    # Promedios de liga para contexto
    league_avg_home_goals: float = 0.0
    league_avg_away_goals: float = 0.0

    # Forma reciente de cada equipo (string tipo "WDLWW")
    home_form: str = ""
    away_form: str = ""

    # Historial directo (H2H): lista de dicts serializables
    h2h_matches: list[dict] = field(default_factory=list)

    # Datos Monte Carlo
    monte_carlo: dict = field(default_factory=dict)

    # Datos de correlacion
    correlation: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Valores por defecto cuando no hay datos
# ---------------------------------------------------------------------------

_NEUTRAL_1X2: dict[str, float] = {
    "home_win": 0.40,
    "draw": 0.27,
    "away_win": 0.33,
}


# ---------------------------------------------------------------------------
# Motor de prediccion
# ---------------------------------------------------------------------------

class MatchPredictor:
    """
    Combina PoissonModel y EloModel para generar predicciones de partido.

    Parameters
    ----------
    poisson_model:
        Instancia del modelo Poisson ya inicializada.
    elo_model:
        Instancia del modelo ELO ya inicializada.
    poisson_weight:
        Peso del modelo Poisson en la combinacion (default: ``config.POISSON_WEIGHT``).
    elo_weight:
        Peso del modelo ELO en la combinacion (default: ``config.ELO_WEIGHT``).
    """

    def __init__(
        self,
        poisson_model: PoissonModel,
        elo_model: EloModel,
        poisson_weight: Optional[float] = None,
        elo_weight: Optional[float] = None,
    ) -> None:
        self.poisson = poisson_model
        self.elo = elo_model
        self.poisson_weight: float = (
            poisson_weight if poisson_weight is not None else POISSON_WEIGHT
        )
        self.elo_weight: float = (
            elo_weight if elo_weight is not None else ELO_WEIGHT
        )

        # Validar que los pesos sumen ~1.0
        total = self.poisson_weight + self.elo_weight
        if abs(total - 1.0) > 1e-6:
            logger.warning(
                "Pesos no suman 1.0 (poisson=%.2f, elo=%.2f, total=%.2f). "
                "Se normalizaran automaticamente.",
                self.poisson_weight,
                self.elo_weight,
                total,
            )
            self.poisson_weight /= total
            self.elo_weight /= total

    # ------------------------------------------------------------------
    # Prediccion de un partido individual
    # ------------------------------------------------------------------

    def predict_match(
        self,
        home_team: str,
        away_team: str,
        competition: str,
        match_date: str,
        historical_matches: list[dict],
    ) -> MatchPrediction:
        """
        Genera una prediccion completa para un partido.

        Parameters
        ----------
        home_team:
            Nombre del equipo local.
        away_team:
            Nombre del equipo visitante.
        competition:
            Codigo de competicion (ej. ``"PL"``, ``"CL"``).
        match_date:
            Fecha del partido en formato ISO-8601.
        historical_matches:
            Lista de dicts de partidos finalizados para alimentar
            los modelos.  Cada dict debe contener al menos:
            ``home_team``, ``away_team``, ``home_score``, ``away_score``.

        Returns
        -------
        MatchPrediction
            Prediccion con todas las probabilidades calculadas.
        """
        logger.debug(
            "Prediciendo %s vs %s (%s, %s)",
            home_team, away_team, competition, match_date,
        )

        # ---- 1. Modelo Poisson ----------------------------------------
        poisson_result = self._get_poisson_prediction(
            home_team, away_team, historical_matches,
        )

        # ---- 2. Modelo ELO --------------------------------------------
        elo_result = self._get_elo_prediction(home_team, away_team)

        # ---- 3. Determinar si hay datos insuficientes ------------------
        poisson_insufficient = poisson_result.get("insufficient_data", False)
        data_points = poisson_result.get("data_points", 0)
        insufficient = poisson_insufficient and data_points < 3

        # ---- 4. Combinar 1X2 ------------------------------------------
        if insufficient:
            # Sin datos Poisson fiables: usar solo ELO (o neutral si
            # tampoco hay ELO)
            elo_hw = elo_result.get("home_win", _NEUTRAL_1X2["home_win"])
            elo_dw = elo_result.get("draw", _NEUTRAL_1X2["draw"])
            elo_aw = elo_result.get("away_win", _NEUTRAL_1X2["away_win"])
            combined_home = elo_hw
            combined_draw = elo_dw
            combined_away = elo_aw
            logger.info(
                "Datos Poisson insuficientes para %s vs %s; "
                "usando solo ELO.",
                home_team, away_team,
            )
        else:
            combined_home = (
                poisson_result["home_win"] * self.poisson_weight
                + elo_result["home_win"] * self.elo_weight
            )
            combined_draw = (
                poisson_result["draw"] * self.poisson_weight
                + elo_result["draw"] * self.elo_weight
            )
            combined_away = (
                poisson_result["away_win"] * self.poisson_weight
                + elo_result["away_win"] * self.elo_weight
            )

        # Normalizar para que sumen 1.0
        combined_home, combined_draw, combined_away = self._normalize(
            combined_home, combined_draw, combined_away,
        )

        # ---- 5. Over/Under 2.5 y BTTS (solo Poisson) ------------------
        over_25 = poisson_result.get("over_25", 0.50)
        under_25 = poisson_result.get("under_25", 0.50)
        btts_yes = poisson_result.get("btts_yes", 0.45)
        btts_no = poisson_result.get("btts_no", 0.55)

        # ---- 6. Top marcadores exactos (solo Poisson) ------------------
        top_scores: list[tuple[int, int, float]] = poisson_result.get(
            "top_scores", [],
        )

        # ---- 7. Goles esperados ----------------------------------------
        expected_home = poisson_result.get("expected_home_goals", 1.3)
        expected_away = poisson_result.get("expected_away_goals", 1.1)

        # ---- 8. ELO ratings actuales -----------------------------------
        home_elo = elo_result.get("home_elo", 1500.0)
        away_elo = elo_result.get("away_elo", 1500.0)

        # ---- 9. Pronostico (mayor probabilidad) ------------------------
        prediction = self._determine_prediction(
            combined_home, combined_draw, combined_away,
        )

        # ---- 10. Confianza ---------------------------------------------
        confidence = self._calculate_confidence(
            poisson_result=poisson_result,
            elo_result=elo_result,
            combined_home=combined_home,
            combined_draw=combined_draw,
            combined_away=combined_away,
        )

        return MatchPrediction(
            home_team=home_team,
            away_team=away_team,
            competition=competition,
            match_date=match_date,
            home_win=round(combined_home, 4),
            draw=round(combined_draw, 4),
            away_win=round(combined_away, 4),
            over_25=round(over_25, 4),
            under_25=round(under_25, 4),
            btts_yes=round(btts_yes, 4),
            btts_no=round(btts_no, 4),
            top_scores=top_scores,
            expected_home_goals=round(expected_home, 2),
            expected_away_goals=round(expected_away, 2),
            home_elo=round(home_elo, 1),
            away_elo=round(away_elo, 1),
            confidence=round(confidence, 1),
            prediction=prediction,
            insufficient_data=insufficient,
            poisson_home_win=round(poisson_result.get("home_win", 0.0), 4),
            poisson_draw=round(poisson_result.get("draw", 0.0), 4),
            poisson_away_win=round(poisson_result.get("away_win", 0.0), 4),
            elo_home_win=round(elo_result.get("home_win", 0.0), 4),
            elo_draw=round(elo_result.get("draw", 0.0), 4),
            elo_away_win=round(elo_result.get("away_win", 0.0), 4),
            # Campos extendidos: se llenan en el endpoint de detalle
            score_matrix=[],
            home_goals_dist=[],
            away_goals_dist=[],
            home_attack_strength=poisson_result.get("home_attack_strength", 1.0),
            home_defense_strength=poisson_result.get("home_defense_strength", 1.0),
            away_attack_strength=poisson_result.get("away_attack_strength", 1.0),
            away_defense_strength=poisson_result.get("away_defense_strength", 1.0),
            league_avg_home_goals=poisson_result.get("league_avg_home", 0.0),
            league_avg_away_goals=poisson_result.get("league_avg_away", 0.0),
            home_form="",
            away_form="",
            h2h_matches=[],
            monte_carlo={},
            correlation={},
        )

    # ------------------------------------------------------------------
    # Prediccion por lotes
    # ------------------------------------------------------------------

    def predict_all(
        self,
        scheduled_matches: list[dict],
        historical_matches: list[dict],
    ) -> list[MatchPrediction]:
        """
        Genera predicciones para una lista de partidos programados.

        Parameters
        ----------
        scheduled_matches:
            Lista de dicts de partidos por jugar.  Cada dict debe
            contener al menos: ``home_team``, ``away_team``,
            ``competition`` y ``utc_date`` (o ``match_date``).
        historical_matches:
            Partidos finalizados para alimentar los modelos.

        Returns
        -------
        list[MatchPrediction]
            Una prediccion por cada partido programado.
        """
        predictions: list[MatchPrediction] = []

        for i, match in enumerate(scheduled_matches, start=1):
            home = match.get("home_team", "Desconocido")
            away = match.get("away_team", "Desconocido")
            comp = match.get("competition", "")
            date = match.get("utc_date") or match.get("match_date", "")

            logger.info(
                "[%d/%d] Prediciendo: %s vs %s (%s)",
                i, len(scheduled_matches), home, away, comp,
            )

            try:
                pred = self.predict_match(
                    home_team=home,
                    away_team=away,
                    competition=comp,
                    match_date=date,
                    historical_matches=historical_matches,
                )
                pred.match_id = match.get("match_id", 0)
                predictions.append(pred)
            except Exception as exc:
                logger.error(
                    "Error prediciendo %s vs %s: %s", home, away, exc,
                )
                # Generar prediccion fallback con datos neutrales
                fallback = self._fallback_prediction(home, away, comp, date)
                fallback.match_id = match.get("match_id", 0)
                predictions.append(fallback)

        logger.info(
            "Generadas %d predicciones de %d partidos programados.",
            len(predictions), len(scheduled_matches),
        )
        return predictions

    # ------------------------------------------------------------------
    # Helpers privados: llamadas a cada modelo
    # ------------------------------------------------------------------

    def _get_poisson_prediction(
        self,
        home_team: str,
        away_team: str,
        historical_matches: list[dict],
    ) -> dict:
        """
        Obtiene prediccion del modelo Poisson.

        Returns
        -------
        dict
            Claves esperadas: ``home_win``, ``draw``, ``away_win``,
            ``over_25``, ``under_25``, ``btts_yes``, ``btts_no``,
            ``top_scores``, ``expected_home_goals``,
            ``expected_away_goals``, ``insufficient_data``,
            ``data_points``.
        """
        try:
            result = self.poisson.predict(
                home_team=home_team,
                away_team=away_team,
                matches=historical_matches,
            )
            # Normalize key names: Poisson returns lambda_home/lambda_away
            result.setdefault(
                "expected_home_goals", result.get("lambda_home", 1.3)
            )
            result.setdefault(
                "expected_away_goals", result.get("lambda_away", 1.1)
            )

            # Campos extendidos: fuerza y promedios de liga
            league_avg = self.poisson.calculate_league_averages(historical_matches)
            home_str = self.poisson.calculate_team_strength(
                home_team, historical_matches, league_avg,
            )
            away_str = self.poisson.calculate_team_strength(
                away_team, historical_matches, league_avg,
            )
            result["home_attack_strength"] = home_str["attack_strength_home"]
            result["home_defense_strength"] = home_str["defense_strength_home"]
            result["away_attack_strength"] = away_str["attack_strength_away"]
            result["away_defense_strength"] = away_str["defense_strength_away"]
            result["league_avg_home"] = league_avg["avg_home_goals"]
            result["league_avg_away"] = league_avg["avg_away_goals"]

            # Matriz de marcadores y distribuciones individuales
            lam_h = result.get("lambda_home", 1.3)
            lam_a = result.get("lambda_away", 1.1)
            matrix = self.poisson.generate_score_matrix(lam_h, lam_a)
            result["score_matrix"] = matrix.tolist()

            import numpy as np
            from scipy.stats import poisson as poisson_dist
            size = self.poisson.max_goals + 1
            result["home_goals_dist"] = poisson_dist.pmf(
                np.arange(size), lam_h
            ).tolist()
            result["away_goals_dist"] = poisson_dist.pmf(
                np.arange(size), lam_a
            ).tolist()

            return result
        except Exception as exc:
            logger.warning(
                "Poisson fallo para %s vs %s: %s. "
                "Usando probabilidades neutrales.",
                home_team, away_team, exc,
            )
            return {
                "home_win": _NEUTRAL_1X2["home_win"],
                "draw": _NEUTRAL_1X2["draw"],
                "away_win": _NEUTRAL_1X2["away_win"],
                "over_25": 0.50,
                "under_25": 0.50,
                "btts_yes": 0.45,
                "btts_no": 0.55,
                "top_scores": [],
                "expected_home_goals": 1.3,
                "expected_away_goals": 1.1,
                "insufficient_data": True,
                "data_points": 0,
            }

    def _get_elo_prediction(
        self,
        home_team: str,
        away_team: str,
    ) -> dict:
        """
        Obtiene prediccion del modelo ELO.

        Returns
        -------
        dict
            Claves esperadas: ``home_win``, ``draw``, ``away_win``,
            ``home_elo``, ``away_elo``.
        """
        try:
            result = self.elo.win_probabilities(
                home_team=home_team,
                away_team=away_team,
            )
            return result
        except Exception as exc:
            logger.warning(
                "ELO fallo para %s vs %s: %s. "
                "Usando probabilidades neutrales.",
                home_team, away_team, exc,
            )
            return {
                "home_win": _NEUTRAL_1X2["home_win"],
                "draw": _NEUTRAL_1X2["draw"],
                "away_win": _NEUTRAL_1X2["away_win"],
                "home_elo": 1500.0,
                "away_elo": 1500.0,
            }

    # ------------------------------------------------------------------
    # Helpers privados: combinacion y confianza
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize(
        home: float, draw: float, away: float,
    ) -> tuple[float, float, float]:
        """Normaliza tres probabilidades para que sumen 1.0."""
        total = home + draw + away
        if total <= 0:
            return (1 / 3, 1 / 3, 1 / 3)
        return (home / total, draw / total, away / total)

    @staticmethod
    def _determine_prediction(
        home_win: float, draw: float, away_win: float,
    ) -> str:
        """Devuelve ``'HOME'``, ``'DRAW'`` o ``'AWAY'`` segun la mayor probabilidad."""
        max_prob = max(home_win, draw, away_win)
        if max_prob == home_win:
            return "HOME"
        if max_prob == away_win:
            return "AWAY"
        return "DRAW"

    def _calculate_confidence(
        self,
        poisson_result: dict,
        elo_result: dict,
        combined_home: float,
        combined_draw: float,
        combined_away: float,
    ) -> float:
        """
        Calcula un indice de confianza del pronostico (0-99).

        Logica:
        1. Base = probabilidad maxima del 1X2 combinado * 100
        2. Modificadores:
           - Si ``insufficient_data``: retorna 30 directamente.
           - Si ``data_points`` < 20: reduce un 20 %.
           - Si ambos modelos coinciden en el ganador: +10 %.
           - Si discrepan: -15 %.
        3. Clamp al rango [0, 99].
        """
        insufficient = poisson_result.get("insufficient_data", False)
        data_points = poisson_result.get("data_points", 0)

        # Caso especial: datos insuficientes
        if insufficient and data_points < 3:
            return 30.0

        # Base: probabilidad maxima * 100
        base = max(combined_home, combined_draw, combined_away) * 100.0

        # Determinar ganador segun cada modelo
        poisson_winner = self._determine_prediction(
            poisson_result.get("home_win", 0),
            poisson_result.get("draw", 0),
            poisson_result.get("away_win", 0),
        )
        elo_winner = self._determine_prediction(
            elo_result.get("home_win", 0),
            elo_result.get("draw", 0),
            elo_result.get("away_win", 0),
        )

        # Modificador por cantidad de datos
        if data_points < 20:
            base *= 0.80  # -20 %

        # Modificador por concordancia de modelos
        if poisson_winner == elo_winner:
            base *= 1.10  # +10 %
        else:
            base *= 0.85  # -15 %

        # Clamp [0, 99]
        return max(0.0, min(99.0, base))

    # ------------------------------------------------------------------
    # Fallback: prediccion neutral cuando todo falla
    # ------------------------------------------------------------------

    @staticmethod
    def _fallback_prediction(
        home_team: str,
        away_team: str,
        competition: str,
        match_date: str,
    ) -> MatchPrediction:
        """
        Genera una prediccion con valores neutrales cuando los modelos
        fallan por completo.

        Parameters
        ----------
        home_team, away_team, competition, match_date:
            Datos identificativos del partido.

        Returns
        -------
        MatchPrediction
            Prediccion conservadora marcada como ``insufficient_data``.
        """
        return MatchPrediction(
            home_team=home_team,
            away_team=away_team,
            competition=competition,
            match_date=match_date,
            home_win=round(_NEUTRAL_1X2["home_win"], 4),
            draw=round(_NEUTRAL_1X2["draw"], 4),
            away_win=round(_NEUTRAL_1X2["away_win"], 4),
            over_25=0.50,
            under_25=0.50,
            btts_yes=0.45,
            btts_no=0.55,
            top_scores=[],
            expected_home_goals=1.3,
            expected_away_goals=1.1,
            home_elo=1500.0,
            away_elo=1500.0,
            confidence=30.0,
            prediction="HOME",
            insufficient_data=True,
            poisson_home_win=0.0,
            poisson_draw=0.0,
            poisson_away_win=0.0,
            elo_home_win=0.0,
            elo_draw=0.0,
            elo_away_win=0.0,
        )

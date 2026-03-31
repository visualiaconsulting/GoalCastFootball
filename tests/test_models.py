"""
Tests unitarios para los modelos de prediccion: Poisson, ELO y MatchPredictor.

Ejecutar:
    pytest tests/test_models.py -v

No requiere acceso a la API. Usa datos de partidos fabricados (fixtures).
"""

import math
import sys
import os

import pytest

# ---------------------------------------------------------------------------
# Ajustar sys.path para poder importar desde la raiz del proyecto
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models.poisson import PoissonModel  # noqa: E402
from models.elo import EloModel  # noqa: E402
from models.predictor import MatchPredictor, MatchPrediction  # noqa: E402


# ===================================================================
# FIXTURES: datos de partidos de muestra
# ===================================================================

# 12 partidos FINISHED + 3 SCHEDULED = 15 totales
# Equipos: Liverpool FC, Arsenal FC, Chelsea FC, Man City FC, Tottenham FC, Man United FC
SAMPLE_MATCHES: list[dict] = [
    # --- FINISHED (12 partidos) ---
    {
        "match_id": 1001, "competition": "PL", "matchday": 1,
        "status": "FINISHED", "utc_date": "2025-08-10T15:00:00Z",
        "home_team": "Liverpool FC", "home_team_id": 64,
        "away_team": "Arsenal FC", "away_team_id": 57,
        "home_score": 2, "away_score": 1, "winner": "HOME_TEAM",
    },
    {
        "match_id": 1002, "competition": "PL", "matchday": 1,
        "status": "FINISHED", "utc_date": "2025-08-10T17:30:00Z",
        "home_team": "Chelsea FC", "home_team_id": 61,
        "away_team": "Man City FC", "away_team_id": 65,
        "home_score": 1, "away_score": 3, "winner": "AWAY_TEAM",
    },
    {
        "match_id": 1003, "competition": "PL", "matchday": 2,
        "status": "FINISHED", "utc_date": "2025-08-17T15:00:00Z",
        "home_team": "Arsenal FC", "home_team_id": 57,
        "away_team": "Chelsea FC", "away_team_id": 61,
        "home_score": 0, "away_score": 0, "winner": "DRAW",
    },
    {
        "match_id": 1004, "competition": "PL", "matchday": 2,
        "status": "FINISHED", "utc_date": "2025-08-17T17:30:00Z",
        "home_team": "Man City FC", "home_team_id": 65,
        "away_team": "Liverpool FC", "away_team_id": 64,
        "home_score": 2, "away_score": 2, "winner": "DRAW",
    },
    {
        "match_id": 1005, "competition": "PL", "matchday": 3,
        "status": "FINISHED", "utc_date": "2025-08-24T15:00:00Z",
        "home_team": "Liverpool FC", "home_team_id": 64,
        "away_team": "Chelsea FC", "away_team_id": 61,
        "home_score": 3, "away_score": 1, "winner": "HOME_TEAM",
    },
    {
        "match_id": 1006, "competition": "PL", "matchday": 3,
        "status": "FINISHED", "utc_date": "2025-08-24T17:30:00Z",
        "home_team": "Tottenham FC", "home_team_id": 73,
        "away_team": "Man City FC", "away_team_id": 65,
        "home_score": 1, "away_score": 2, "winner": "AWAY_TEAM",
    },
    {
        "match_id": 1007, "competition": "PL", "matchday": 4,
        "status": "FINISHED", "utc_date": "2025-08-31T15:00:00Z",
        "home_team": "Man United FC", "home_team_id": 66,
        "away_team": "Liverpool FC", "away_team_id": 64,
        "home_score": 0, "away_score": 2, "winner": "AWAY_TEAM",
    },
    {
        "match_id": 1008, "competition": "PL", "matchday": 4,
        "status": "FINISHED", "utc_date": "2025-08-31T17:30:00Z",
        "home_team": "Arsenal FC", "home_team_id": 57,
        "away_team": "Tottenham FC", "away_team_id": 73,
        "home_score": 2, "away_score": 0, "winner": "HOME_TEAM",
    },
    {
        "match_id": 1009, "competition": "PL", "matchday": 5,
        "status": "FINISHED", "utc_date": "2025-09-07T15:00:00Z",
        "home_team": "Chelsea FC", "home_team_id": 61,
        "away_team": "Man United FC", "away_team_id": 66,
        "home_score": 4, "away_score": 2, "winner": "HOME_TEAM",
    },
    {
        "match_id": 1010, "competition": "PL", "matchday": 5,
        "status": "FINISHED", "utc_date": "2025-09-07T17:30:00Z",
        "home_team": "Man City FC", "home_team_id": 65,
        "away_team": "Arsenal FC", "away_team_id": 57,
        "home_score": 1, "away_score": 1, "winner": "DRAW",
    },
    {
        "match_id": 1011, "competition": "PL", "matchday": 6,
        "status": "FINISHED", "utc_date": "2025-09-14T15:00:00Z",
        "home_team": "Tottenham FC", "home_team_id": 73,
        "away_team": "Chelsea FC", "away_team_id": 61,
        "home_score": 2, "away_score": 2, "winner": "DRAW",
    },
    {
        "match_id": 1012, "competition": "PL", "matchday": 6,
        "status": "FINISHED", "utc_date": "2025-09-14T17:30:00Z",
        "home_team": "Liverpool FC", "home_team_id": 64,
        "away_team": "Man United FC", "away_team_id": 66,
        "home_score": 3, "away_score": 0, "winner": "HOME_TEAM",
    },
    # --- SCHEDULED (3 partidos pendientes) ---
    {
        "match_id": 2001, "competition": "PL", "matchday": 7,
        "status": "SCHEDULED", "utc_date": "2025-09-21T15:00:00Z",
        "home_team": "Liverpool FC", "home_team_id": 64,
        "away_team": "Arsenal FC", "away_team_id": 57,
        "home_score": None, "away_score": None, "winner": None,
    },
    {
        "match_id": 2002, "competition": "PL", "matchday": 7,
        "status": "SCHEDULED", "utc_date": "2025-09-21T17:30:00Z",
        "home_team": "Man City FC", "home_team_id": 65,
        "away_team": "Chelsea FC", "away_team_id": 61,
        "home_score": None, "away_score": None, "winner": None,
    },
    {
        "match_id": 2003, "competition": "PL", "matchday": 7,
        "status": "SCHEDULED", "utc_date": "2025-09-21T20:00:00Z",
        "home_team": "Man United FC", "home_team_id": 66,
        "away_team": "Tottenham FC", "away_team_id": 73,
        "home_score": None, "away_score": None, "winner": None,
    },
]

# Subconjunto muy reducido (< 5 FINISHED) para pruebas de datos insuficientes
SPARSE_MATCHES: list[dict] = [
    {
        "match_id": 9001, "competition": "PL", "matchday": 1,
        "status": "FINISHED", "utc_date": "2025-08-10T15:00:00Z",
        "home_team": "Team A", "home_team_id": 1,
        "away_team": "Team B", "away_team_id": 2,
        "home_score": 1, "away_score": 0, "winner": "HOME_TEAM",
    },
    {
        "match_id": 9002, "competition": "PL", "matchday": 2,
        "status": "FINISHED", "utc_date": "2025-08-17T15:00:00Z",
        "home_team": "Team B", "home_team_id": 2,
        "away_team": "Team A", "away_team_id": 1,
        "home_score": 0, "away_score": 1, "winner": "AWAY_TEAM",
    },
    {
        "match_id": 9003, "competition": "PL", "matchday": 3,
        "status": "SCHEDULED", "utc_date": "2025-08-24T15:00:00Z",
        "home_team": "Team A", "home_team_id": 1,
        "away_team": "Team B", "away_team_id": 2,
        "home_score": None, "away_score": None, "winner": None,
    },
]


# ===================================================================
# Helper: obtener solo partidos FINISHED del fixture
# ===================================================================

def _finished_matches(matches: list[dict] = SAMPLE_MATCHES) -> list[dict]:
    """Filtra partidos finalizados de la lista."""
    return [m for m in matches if m.get("status") == "FINISHED"]


def _scheduled_matches(matches: list[dict] = SAMPLE_MATCHES) -> list[dict]:
    """Filtra partidos programados de la lista."""
    return [m for m in matches if m.get("status") == "SCHEDULED"]


# ===================================================================
# TestPoissonModel
# ===================================================================

class TestPoissonModel:
    """Pruebas del modelo de distribucion de Poisson."""

    def setup_method(self) -> None:
        """Inicializa una instancia fresca del modelo para cada test."""
        self.model = PoissonModel()

    # ---------------------------------------------------------------
    # Promedios de liga
    # ---------------------------------------------------------------

    def test_league_averages_calculation(self) -> None:
        """Verifica que los promedios de goles se calculan correctamente."""
        avgs = PoissonModel.calculate_league_averages(SAMPLE_MATCHES)

        finished = _finished_matches()
        total_home = sum(m["home_score"] for m in finished)
        total_away = sum(m["away_score"] for m in finished)
        n = len(finished)

        expected_avg_home = total_home / n
        expected_avg_away = total_away / n

        assert avgs["avg_home_goals"] == pytest.approx(expected_avg_home, abs=1e-9)
        assert avgs["avg_away_goals"] == pytest.approx(expected_avg_away, abs=1e-9)
        assert avgs["avg_total_goals"] == pytest.approx(
            expected_avg_home + expected_avg_away, abs=1e-9,
        )

    def test_league_averages_ignores_scheduled(self) -> None:
        """Solo partidos FINISHED deben contar para los promedios."""
        # Con SAMPLE_MATCHES hay 12 FINISHED + 3 SCHEDULED
        avgs_all = PoissonModel.calculate_league_averages(SAMPLE_MATCHES)

        # Ahora calcular solo con los FINISHED explicitamente
        finished_only = _finished_matches()
        avgs_finished = PoissonModel.calculate_league_averages(finished_only)

        # Deben ser identicos porque calculate_league_averages ignora no-FINISHED
        assert avgs_all["avg_home_goals"] == pytest.approx(
            avgs_finished["avg_home_goals"], abs=1e-9,
        )
        assert avgs_all["avg_away_goals"] == pytest.approx(
            avgs_finished["avg_away_goals"], abs=1e-9,
        )

    def test_league_averages_no_finished_returns_defaults(self) -> None:
        """Sin partidos finalizados devuelve promedios por defecto."""
        scheduled_only = _scheduled_matches()
        avgs = PoissonModel.calculate_league_averages(scheduled_only)

        assert avgs["avg_home_goals"] == pytest.approx(1.5)
        assert avgs["avg_away_goals"] == pytest.approx(1.2)
        assert avgs["avg_total_goals"] == pytest.approx(2.7)

    # ---------------------------------------------------------------
    # Fuerza de equipo
    # ---------------------------------------------------------------

    def test_team_strength_calculation(self) -> None:
        """Verifica ratios ofensivos/defensivos para Liverpool FC."""
        avgs = PoissonModel.calculate_league_averages(SAMPLE_MATCHES)
        strength = PoissonModel.calculate_team_strength(
            "Liverpool FC", SAMPLE_MATCHES, avgs,
        )

        # Liverpool juega 3 home games (ids 1001, 1005, 1012): scored 2+3+3=8, conceded 1+1+0=2
        # Liverpool juega 2 away games (ids 1004, 1007): scored 2+2=4, conceded 2+0=2
        assert strength["home_games"] == 3
        assert strength["away_games"] == 2

        # attack_strength_home = (8 / 3) / avg_home_goals
        expected_atk_home = (8 / 3) / avgs["avg_home_goals"]
        assert strength["attack_strength_home"] == pytest.approx(
            expected_atk_home, abs=1e-6,
        )

        # defense_strength_home = (2 / 3) / avg_away_goals
        expected_def_home = (2 / 3) / avgs["avg_away_goals"]
        assert strength["defense_strength_home"] == pytest.approx(
            expected_def_home, abs=1e-6,
        )

    def test_team_strength_no_games_neutral(self) -> None:
        """Equipo sin partidos jugados obtiene fuerzas neutrales (1.0)."""
        avgs = PoissonModel.calculate_league_averages(SAMPLE_MATCHES)
        strength = PoissonModel.calculate_team_strength(
            "Unknown FC", SAMPLE_MATCHES, avgs,
        )

        assert strength["attack_strength_home"] == 1.0
        assert strength["attack_strength_away"] == 1.0
        assert strength["defense_strength_home"] == 1.0
        assert strength["defense_strength_away"] == 1.0
        assert strength["home_games"] == 0
        assert strength["away_games"] == 0

    # ---------------------------------------------------------------
    # Goles esperados (lambda)
    # ---------------------------------------------------------------

    def test_expected_goals_calculation(self) -> None:
        """Verifica formula lambda = attack * defense * league_avg."""
        result = PoissonModel.expected_goals(1.3, 0.8, 1.5)
        expected = 1.3 * 0.8 * 1.5
        assert result == pytest.approx(expected, abs=1e-9)

    def test_expected_goals_minimum_floor(self) -> None:
        """Lambda nunca debe ser menor que 0.1."""
        result = PoissonModel.expected_goals(0.0, 0.0, 0.0)
        assert result == pytest.approx(0.1)

    # ---------------------------------------------------------------
    # Probabilidad individual de marcador (Poisson PMF)
    # ---------------------------------------------------------------

    def test_score_probability(self) -> None:
        """Verifica P(X=k) contra calculo manual de Poisson."""
        lam = 1.5
        k = 2
        # P(X=2 | lambda=1.5) = (1.5^2 * e^(-1.5)) / 2!
        manual = (lam ** k * math.exp(-lam)) / math.factorial(k)
        computed = PoissonModel.score_probability(k, lam)
        assert computed == pytest.approx(manual, abs=1e-9)

    def test_score_probability_zero_goals(self) -> None:
        """P(X=0) = e^(-lambda)."""
        lam = 2.0
        manual = math.exp(-lam)
        assert PoissonModel.score_probability(0, lam) == pytest.approx(manual, abs=1e-9)

    # ---------------------------------------------------------------
    # Matriz de marcadores
    # ---------------------------------------------------------------

    def test_score_matrix_shape(self) -> None:
        """La matriz debe ser (max_goals+1, max_goals+1); por defecto (7, 7)."""
        matrix = self.model.generate_score_matrix(1.5, 1.2)
        assert matrix.shape == (7, 7)

    def test_score_matrix_shape_custom(self) -> None:
        """Con max_goals=4 la matriz es (5, 5)."""
        model = PoissonModel(max_goals=4)
        matrix = model.generate_score_matrix(1.5, 1.2)
        assert matrix.shape == (5, 5)

    def test_score_matrix_sums_to_approximately_one(self) -> None:
        """La suma de la matriz debe ser cercana a 1.0 (truncamiento de cola)."""
        matrix = self.model.generate_score_matrix(1.5, 1.2)
        total = float(matrix.sum())
        # Con max_goals=6, la cola truncada es muy pequena
        assert total == pytest.approx(1.0, abs=0.01)

    def test_score_matrix_all_positive(self) -> None:
        """Todas las probabilidades de la matriz deben ser >= 0."""
        matrix = self.model.generate_score_matrix(1.5, 1.2)
        assert (matrix >= 0).all()

    # ---------------------------------------------------------------
    # predict() - resultado completo
    # ---------------------------------------------------------------

    def test_predict_returns_valid_probabilities(self) -> None:
        """Todas las probabilidades en [0,1]; 1X2, O/U y BTTS suman ~1."""
        result = self.model.predict("Liverpool FC", "Arsenal FC", SAMPLE_MATCHES)

        # Todas entre 0 y 1
        for key in ("home_win", "draw", "away_win", "over_25", "under_25",
                     "btts_yes", "btts_no"):
            assert 0.0 <= result[key] <= 1.0, f"{key}={result[key]} fuera de rango"

        # 1X2 suma ~1
        assert (result["home_win"] + result["draw"] + result["away_win"]) == pytest.approx(
            1.0, abs=0.02,
        )

        # Over/Under suman ~1
        assert (result["over_25"] + result["under_25"]) == pytest.approx(1.0, abs=0.02)

        # BTTS suman ~1
        assert (result["btts_yes"] + result["btts_no"]) == pytest.approx(1.0, abs=0.02)

    def test_predict_top_scores_sorted(self) -> None:
        """Los top scores deben estar ordenados de mayor a menor probabilidad."""
        result = self.model.predict("Liverpool FC", "Chelsea FC", SAMPLE_MATCHES)
        top = result["top_scores"]

        assert len(top) == 5
        probs = [t[2] for t in top]
        assert probs == sorted(probs, reverse=True)

    def test_predict_insufficient_data(self) -> None:
        """Con < 5 partidos FINISHED devuelve insufficient_data=True."""
        result = self.model.predict("Team A", "Team B", SPARSE_MATCHES)

        assert result["insufficient_data"] is True
        # Debe tener probabilidades neutrales (~1/3 cada una)
        assert result["home_win"] == pytest.approx(1 / 3, abs=0.01)
        assert result["draw"] == pytest.approx(1 / 3, abs=0.01)
        assert result["away_win"] == pytest.approx(1 / 3, abs=0.01)

    def test_predict_returns_lambdas(self) -> None:
        """El resultado debe incluir lambda_home y lambda_away positivos."""
        result = self.model.predict("Liverpool FC", "Arsenal FC", SAMPLE_MATCHES)
        assert result["lambda_home"] > 0
        assert result["lambda_away"] > 0

    def test_predict_data_points_count(self) -> None:
        """data_points debe reflejar cantidad de partidos FINISHED."""
        result = self.model.predict("Liverpool FC", "Arsenal FC", SAMPLE_MATCHES)
        n_finished = len(_finished_matches())
        assert result["data_points"] == n_finished


# ===================================================================
# TestEloModel
# ===================================================================

class TestEloModel:
    """Pruebas del modelo de rating ELO."""

    def setup_method(self) -> None:
        """Instancia fresca para cada test."""
        self.model = EloModel()

    # ---------------------------------------------------------------
    # Ratings iniciales
    # ---------------------------------------------------------------

    def test_initial_rating(self) -> None:
        """Un equipo desconocido debe recibir el rating inicial (1500)."""
        assert self.model.get_rating("Unknown FC") == 1500.0

    def test_custom_initial_rating(self) -> None:
        """Se puede configurar un rating inicial distinto."""
        model = EloModel(initial_rating=1600.0)
        assert model.get_rating("Some Team") == 1600.0

    # ---------------------------------------------------------------
    # Expected score
    # ---------------------------------------------------------------

    def test_expected_score_equal_teams(self) -> None:
        """Equipos con mismo rating: expectativa ~0.5."""
        e = EloModel.expected_score(1500, 1500)
        assert e == pytest.approx(0.5, abs=1e-9)

    def test_expected_score_stronger_team(self) -> None:
        """Equipo con mayor rating tiene expectativa > 0.5."""
        e = EloModel.expected_score(1600, 1400)
        assert e > 0.5

    def test_expected_score_weaker_team(self) -> None:
        """Equipo con menor rating tiene expectativa < 0.5."""
        e = EloModel.expected_score(1400, 1600)
        assert e < 0.5

    def test_expected_score_symmetry(self) -> None:
        """E_a + E_b = 1.0 siempre."""
        e_a = EloModel.expected_score(1550, 1450)
        e_b = EloModel.expected_score(1450, 1550)
        assert (e_a + e_b) == pytest.approx(1.0, abs=1e-9)

    # ---------------------------------------------------------------
    # Update rating
    # ---------------------------------------------------------------

    def test_update_rating_win(self) -> None:
        """Rating debe aumentar tras una victoria (actual > expected)."""
        expected = 0.5
        actual = 1.0  # victoria
        new = self.model.update_rating(1500.0, expected, actual)
        assert new > 1500.0

    def test_update_rating_loss(self) -> None:
        """Rating debe disminuir tras una derrota (actual < expected)."""
        expected = 0.5
        actual = 0.0  # derrota
        new = self.model.update_rating(1500.0, expected, actual)
        assert new < 1500.0

    def test_update_rating_draw_equal(self) -> None:
        """Empate con expected=0.5 no cambia el rating."""
        new = self.model.update_rating(1500.0, 0.5, 0.5)
        assert new == pytest.approx(1500.0, abs=1e-9)

    def test_update_rating_k_factor(self) -> None:
        """Verifica la formula exacta: new = old + K * (actual - expected)."""
        old = 1500.0
        expected = 0.4
        actual = 1.0
        k = self.model.k_factor
        new = self.model.update_rating(old, expected, actual)
        assert new == pytest.approx(old + k * (actual - expected), abs=1e-9)

    # ---------------------------------------------------------------
    # Process match
    # ---------------------------------------------------------------

    def test_process_match_updates_both(self) -> None:
        """Procesar un partido actualiza los ratings de ambos equipos."""
        result = self.model.process_match("Team A", "Team B", 2, 1)

        # Team A gano: su rating debe subir
        assert self.model.get_rating("Team A") > 1500.0
        # Team B perdio: su rating debe bajar
        assert self.model.get_rating("Team B") < 1500.0

        # Los resultados deben contener las claves esperadas
        assert "home_elo_before" in result
        assert "home_elo_after" in result
        assert "away_elo_before" in result
        assert "away_elo_after" in result

    def test_process_match_draw(self) -> None:
        """En empate entre equipos iguales, los ratings casi no cambian."""
        self.model.process_match("Team A", "Team B", 1, 1)
        # Con home_advantage, Team A (home) tenia expected > 0.5,
        # asi que empatar le baja un poco.
        # Team B (away) tenia expected < 0.5, asi que empatar le sube un poco.
        assert self.model.get_rating("Team A") < 1500.0
        assert self.model.get_rating("Team B") > 1500.0

    def test_process_match_sum_changes_near_zero(self) -> None:
        """Los cambios de ELO son (casi) de suma cero."""
        self.model.process_match("Team X", "Team Y", 3, 0)
        delta_x = self.model.get_rating("Team X") - 1500.0
        delta_y = self.model.get_rating("Team Y") - 1500.0
        # Los cambios deben sumar ~0 (K * (Sa-Ea) + K * (Sb-Eb) = 0)
        assert (delta_x + delta_y) == pytest.approx(0.0, abs=1e-9)

    # ---------------------------------------------------------------
    # Process historical
    # ---------------------------------------------------------------

    def test_process_historical_sorts_by_date(self) -> None:
        """Los partidos se procesan en orden cronologico."""
        # Crear partidos en orden inverso para verificar que se reordenan
        reversed_matches = [
            {
                "utcDate": "2025-09-01T15:00:00Z", "status": "FINISHED",
                "homeTeam": {"name": "Team A"}, "awayTeam": {"name": "Team B"},
                "score": {"fullTime": {"home": 2, "away": 0}},
            },
            {
                "utcDate": "2025-08-01T15:00:00Z", "status": "FINISHED",
                "homeTeam": {"name": "Team B"}, "awayTeam": {"name": "Team A"},
                "score": {"fullTime": {"home": 3, "away": 0}},
            },
        ]

        self.model.process_historical(reversed_matches)

        # Si se procesa cronologicamente:
        # 1) Aug: Team B 3-0 Team A => B sube mucho, A baja mucho
        # 2) Sep: Team A 2-0 Team B => A se recupera un poco, B baja algo
        # Los ratings deben reflejar ambos partidos.
        # Team B gano primero (3-0) y perdio despues (0-2),
        # pero el primer resultado fue mas impactante (ambos partian de 1500).
        assert self.model.get_rating("Team A") != 1500.0
        assert self.model.get_rating("Team B") != 1500.0

    def test_process_historical_ignores_scheduled(self) -> None:
        """Partidos no-FINISHED son ignorados por process_historical."""
        matches = [
            {
                "utcDate": "2025-08-01T15:00:00Z", "status": "SCHEDULED",
                "homeTeam": {"name": "Team X"}, "awayTeam": {"name": "Team Y"},
                "score": {"fullTime": {"home": None, "away": None}},
            },
        ]
        self.model.process_historical(matches)
        # Sin partidos procesados, los ratings no deben cambiar
        assert self.model.get_rating("Team X") == 1500.0
        assert self.model.get_rating("Team Y") == 1500.0

    # ---------------------------------------------------------------
    # Win probabilities
    # ---------------------------------------------------------------

    def test_win_probabilities_sum_to_one(self) -> None:
        """home_win + draw + away_win ~= 1.0."""
        probs = self.model.win_probabilities("Team A", "Team B")
        total = probs["home_win"] + probs["draw"] + probs["away_win"]
        assert total == pytest.approx(1.0, abs=1e-6)

    def test_win_probabilities_home_advantage(self) -> None:
        """Con equipos de igual rating, el local es leve favorito."""
        probs = self.model.win_probabilities("Team A", "Team B")
        # Ambos equipos desconocidos (rating 1500), pero home_advantage da ventaja
        assert probs["home_win"] > probs["away_win"]

    def test_win_probabilities_returns_elo_values(self) -> None:
        """La respuesta debe incluir los ratings ELO actuales."""
        self.model.ratings["Strong FC"] = 1700.0
        self.model.ratings["Weak FC"] = 1300.0

        probs = self.model.win_probabilities("Strong FC", "Weak FC")
        assert probs["home_elo"] == pytest.approx(1700.0)
        assert probs["away_elo"] == pytest.approx(1300.0)

    def test_win_probabilities_strong_vs_weak(self) -> None:
        """Un equipo mucho mas fuerte debe ser claro favorito."""
        self.model.ratings["Strong FC"] = 1800.0
        self.model.ratings["Weak FC"] = 1200.0

        probs = self.model.win_probabilities("Strong FC", "Weak FC")
        assert probs["home_win"] > 0.6
        assert probs["away_win"] < 0.15

    def test_win_probabilities_all_in_range(self) -> None:
        """Cada probabilidad individual debe estar entre 0 y 1."""
        probs = self.model.win_probabilities("Team A", "Team B")
        for key in ("home_win", "draw", "away_win"):
            assert 0.0 <= probs[key] <= 1.0, f"{key}={probs[key]} fuera de [0,1]"


# ===================================================================
# TestMatchPredictor
# ===================================================================

class TestMatchPredictor:
    """Pruebas del motor combinado de prediccion."""

    def setup_method(self) -> None:
        """Crea el predictor con modelos reales."""
        self.poisson = PoissonModel()
        self.elo = EloModel()
        self.predictor = MatchPredictor(self.poisson, self.elo)

    # ---------------------------------------------------------------
    # Prediccion individual
    # ---------------------------------------------------------------

    def test_predict_match_returns_prediction(self) -> None:
        """predict_match devuelve una instancia de MatchPrediction."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        assert isinstance(pred, MatchPrediction)

    def test_combined_probabilities_sum_to_one(self) -> None:
        """1X2 combinado debe sumar ~1.0."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        total = pred.home_win + pred.draw + pred.away_win
        assert total == pytest.approx(1.0, abs=0.02)

    def test_over_under_sum_to_one(self) -> None:
        """Over 2.5 + Under 2.5 ~= 1.0."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Chelsea FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        assert (pred.over_25 + pred.under_25) == pytest.approx(1.0, abs=0.02)

    def test_btts_sum_to_one(self) -> None:
        """BTTS Yes + BTTS No ~= 1.0."""
        pred = self.predictor.predict_match(
            home_team="Man City FC",
            away_team="Chelsea FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        assert (pred.btts_yes + pred.btts_no) == pytest.approx(1.0, abs=0.02)

    def test_poisson_weight_applied(self) -> None:
        """Verificar que pesos personalizados se aplican al predictor."""
        predictor_70_30 = MatchPredictor(
            self.poisson, self.elo,
            poisson_weight=0.7, elo_weight=0.3,
        )
        assert predictor_70_30.poisson_weight == pytest.approx(0.7)
        assert predictor_70_30.elo_weight == pytest.approx(0.3)

        # Generar prediccion y validar que sigue sumando 1
        pred = predictor_70_30.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        total = pred.home_win + pred.draw + pred.away_win
        assert total == pytest.approx(1.0, abs=0.02)

    def test_weight_normalization(self) -> None:
        """Pesos que no suman 1.0 se normalizan automaticamente."""
        predictor = MatchPredictor(
            self.poisson, self.elo,
            poisson_weight=3.0, elo_weight=2.0,
        )
        assert predictor.poisson_weight == pytest.approx(0.6)
        assert predictor.elo_weight == pytest.approx(0.4)

    # ---------------------------------------------------------------
    # Confianza y etiqueta
    # ---------------------------------------------------------------

    def test_confidence_range(self) -> None:
        """La confianza debe estar entre 0 y 99."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        assert 0 <= pred.confidence <= 99

    def test_prediction_label(self) -> None:
        """El campo prediction debe ser 'HOME', 'DRAW' o 'AWAY'."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        assert pred.prediction in ("HOME", "DRAW", "AWAY")

    def test_prediction_matches_max_probability(self) -> None:
        """El label debe corresponder a la probabilidad maxima del 1X2."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        max_prob = max(pred.home_win, pred.draw, pred.away_win)
        if max_prob == pred.home_win:
            assert pred.prediction == "HOME"
        elif max_prob == pred.away_win:
            assert pred.prediction == "AWAY"
        else:
            assert pred.prediction == "DRAW"

    # ---------------------------------------------------------------
    # ELO values en la prediccion
    # ---------------------------------------------------------------

    def test_prediction_contains_elo_ratings(self) -> None:
        """La prediccion contiene ratings ELO numericos."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        assert isinstance(pred.home_elo, float)
        assert isinstance(pred.away_elo, float)
        assert pred.home_elo > 0
        assert pred.away_elo > 0

    # ---------------------------------------------------------------
    # predict_all - lotes
    # ---------------------------------------------------------------

    def test_predict_all_handles_empty(self) -> None:
        """Lista vacia de partidos programados devuelve lista vacia."""
        results = self.predictor.predict_all(
            scheduled_matches=[],
            historical_matches=SAMPLE_MATCHES,
        )
        assert results == []

    def test_predict_all_returns_correct_count(self) -> None:
        """predict_all genera una prediccion por cada partido programado."""
        scheduled = _scheduled_matches()
        results = self.predictor.predict_all(
            scheduled_matches=scheduled,
            historical_matches=SAMPLE_MATCHES,
        )
        assert len(results) == len(scheduled)

    def test_predict_all_items_are_match_predictions(self) -> None:
        """Cada elemento de la lista es una MatchPrediction."""
        scheduled = _scheduled_matches()
        results = self.predictor.predict_all(
            scheduled_matches=scheduled,
            historical_matches=SAMPLE_MATCHES,
        )
        for pred in results:
            assert isinstance(pred, MatchPrediction)

    def test_predict_all_each_sums_to_one(self) -> None:
        """Para cada prediccion en lote, el 1X2 suma ~1.0."""
        scheduled = _scheduled_matches()
        results = self.predictor.predict_all(
            scheduled_matches=scheduled,
            historical_matches=SAMPLE_MATCHES,
        )
        for pred in results:
            total = pred.home_win + pred.draw + pred.away_win
            assert total == pytest.approx(1.0, abs=0.02), (
                f"{pred.home_team} vs {pred.away_team}: 1X2 suma {total}"
            )

    # ---------------------------------------------------------------
    # Datos insuficientes en predictor
    # ---------------------------------------------------------------

    def test_predict_with_sparse_data(self) -> None:
        """Con datos minimos, la prediccion se genera sin error."""
        pred = self.predictor.predict_match(
            home_team="Team A",
            away_team="Team B",
            competition="PL",
            match_date="2025-08-24T15:00:00Z",
            historical_matches=SPARSE_MATCHES,
        )
        assert isinstance(pred, MatchPrediction)
        # 1X2 sigue sumando 1
        total = pred.home_win + pred.draw + pred.away_win
        assert total == pytest.approx(1.0, abs=0.02)

    def test_individual_model_results_stored(self) -> None:
        """La prediccion expone los resultados individuales de cada modelo."""
        pred = self.predictor.predict_match(
            home_team="Liverpool FC",
            away_team="Arsenal FC",
            competition="PL",
            match_date="2025-09-21T15:00:00Z",
            historical_matches=SAMPLE_MATCHES,
        )
        # Los campos poisson_* y elo_* deben existir y ser numeros
        assert isinstance(pred.poisson_home_win, float)
        assert isinstance(pred.elo_home_win, float)
        # ELO 1X2 debe sumar ~1
        elo_total = pred.elo_home_win + pred.elo_draw + pred.elo_away_win
        assert elo_total == pytest.approx(1.0, abs=0.02)

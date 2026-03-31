"""
Matriz de correlacion entre tipos de apuesta.

Calcula la correlacion estadistica entre diferentes mercados
(1X2, Over/Under, BTTS, marcadores) usando la matriz de
probabilidades de Poisson. Esto ayuda a identificar apuestas
combinadas con mayor probabilidad de exito.

Correlaciones utiles:
- Home Win + Over 2.5: equipos fuertes que marcan mucho
- Home Win + BTTS No: equipos solidos defensivamente
- Draw + Under 2.5: partidos cerrados
- Away Win + BTTS Yes: equipos ofensivos visitantes
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def build_correlation_matrix(
    score_matrix: np.ndarray,
    home_win: float,
    draw: float,
    away_win: float,
    over_25: float,
    btts_yes: float,
    lambda_home: float,
    lambda_away: float,
) -> dict[str, Any]:
    """
    Construye una matriz de correlacion entre mercados de apuesta.

    Parameters
    ----------
    score_matrix:
        Matriz de probabilidades de marcador (max_goals+1 x max_goals+1).
    home_win, draw, away_win:
        Probabilidades 1X2 (0..1).
    over_25:
        Probabilidad de Over 2.5 goles (0..1).
    btts_yes:
        Probabilidad de ambos marcan (0..1).
    lambda_home, lambda_away:
        Goles esperados de cada equipo.

    Returns
    -------
    dict con:
    - ``markets``: lista de nombres de mercados
    - ``matrix``: matriz de correlacion (lista de listas)
    - ``top_combinations``: top 5 combinaciones con mayor probabilidad conjunta
    - ``insights``: lista de insights interpretables
    """
    size = score_matrix.shape[0]

    # Definir eventos binarios basados en la matriz de marcadores
    events = {
        "home_win": lambda h, a: h > a,
        "draw": lambda h, a: h == a,
        "away_win": lambda h, a: h < a,
        "over_25": lambda h, a: h + a >= 3,
        "under_25": lambda h, a: h + a <= 2,
        "btts_yes": lambda h, a: h >= 1 and a >= 1,
        "btts_no": lambda h, a: h == 0 or a == 0,
        "home_scores_1+": lambda h, a: h >= 1,
        "away_scores_1+": lambda h, a: a >= 1,
        "home_scores_2+": lambda h, a: h >= 2,
        "away_scores_2+": lambda h, a: a >= 2,
        "total_3+": lambda h, a: h + a >= 3,
        "total_4+": lambda h, a: h + a >= 4,
    }

    market_names = list(events.keys())
    n_markets = len(market_names)

    # Calcular P(A and B) para cada par de eventos
    joint_probs = np.zeros((n_markets, n_markets))
    marginal_probs = np.zeros(n_markets)

    for i, (name_a, cond_a) in enumerate(events.items()):
        prob_a = 0.0
        for j, (name_b, cond_b) in enumerate(events.items()):
            prob_b = 0.0
            joint = 0.0
            for h in range(size):
                for a in range(size):
                    p = score_matrix[h][a]
                    is_a = cond_a(h, a)
                    is_b = cond_b(h, a)
                    if is_a:
                        prob_a += p
                    if is_b:
                        prob_b += p
                    if is_a and is_b:
                        joint += p
            joint_probs[i][j] = joint
            marginal_probs[i] = prob_a
            marginal_probs[j] = prob_b

    # Calcular correlacion: phi coefficient para variables binarias
    # phi = (P(AB) - P(A)*P(B)) / sqrt(P(A)*(1-P(A))*P(B)*(1-P(B)))
    corr_matrix = np.zeros((n_markets, n_markets))
    for i in range(n_markets):
        for j in range(n_markets):
            if i == j:
                corr_matrix[i][j] = 1.0
                continue

            pa = marginal_probs[i]
            pb = marginal_probs[j]
            pab = joint_probs[i][j]

            denom = np.sqrt(pa * (1 - pa) * pb * (1 - pb))
            if denom < 1e-10:
                corr_matrix[i][j] = 0.0
            else:
                corr_matrix[i][j] = (pab - pa * pb) / denom

    # Top combinaciones (excluyendo correlaciones triviales 1.0 y -1.0)
    combinations: list[dict[str, Any]] = []
    for i in range(n_markets):
        for j in range(i + 1, n_markets):
            # Probabilidad conjunta real
            joint = joint_probs[i][j]
            corr = corr_matrix[i][j]
            # Probabilidad esperada si fueran independientes
            expected = marginal_probs[i] * marginal_probs[j]
            # Edge: cuanto mas probable es vs independencia
            edge = joint - expected if expected > 0 else 0

            combinations.append({
                "market_a": market_names[i],
                "market_b": market_names[j],
                "joint_prob": round(joint, 4),
                "correlation": round(corr, 4),
                "expected_if_independent": round(expected, 4),
                "edge": round(edge, 4),
            })

    # Ordenar por probabilidad conjunta descendente
    combinations.sort(key=lambda x: x["joint_prob"], reverse=True)
    top_combinations = combinations[:10]

    # Generar insights interpretables
    insights = _generate_insights(
        market_names, corr_matrix, marginal_probs, top_combinations,
        home_win, draw, away_win, over_25, btts_yes,
        lambda_home, lambda_away,
    )

    # Redondear matriz para serializacion
    matrix_rounded = [
        [round(float(corr_matrix[i][j]), 3) for j in range(n_markets)]
        for i in range(n_markets)
    ]

    return {
        "markets": market_names,
        "matrix": matrix_rounded,
        "marginal_probs": {
            name: round(float(marginal_probs[i]), 4)
            for i, name in enumerate(market_names)
        },
        "top_combinations": top_combinations,
        "insights": insights,
    }


def _generate_insights(
    market_names: list[str],
    corr_matrix: np.ndarray,
    marginal_probs: np.ndarray,
    top_combinations: list[dict],
    home_win: float,
    draw: float,
    away_win: float,
    over_25: float,
    btts_yes: float,
    lambda_home: float,
    lambda_away: float,
) -> list[str]:
    """Genera insights en lenguaje natural basados en las correlaciones."""
    insights: list[str] = []

    # Insight sobre el favorito
    max_1x2 = max(home_win, draw, away_win)
    if max_1x2 == home_win:
        insights.append(f"El local es favorito con {home_win*100:.0f}% de victoria")
    elif max_1x2 == away_win:
        insights.append(f"El visitante es favorito con {away_win*100:.0f}% de victoria")
    else:
        insights.append(f"Partido equilibrado: empate con {draw*100:.0f}%")

    # Insight sobre goles
    total_expected = lambda_home + lambda_away
    if total_expected > 3.0:
        insights.append(f"Partido con muchos goles esperados ({total_expected:.1f})")
    elif total_expected < 2.0:
        insights.append(f"Partido con pocos goles esperados ({total_expected:.1f})")

    # Insight sobre BTTS
    if btts_yes > 0.55:
        insights.append("Alta probabilidad de que ambos equipos marquen")
    elif btts_yes < 0.35:
        insights.append("Probable que al menos un equipo no marque")

    # Insight sobre correlacion Home Win + Over
    try:
        hw_idx = market_names.index("home_win")
        o25_idx = market_names.index("over_25")
        hw_o25_corr = corr_matrix[hw_idx][o25_idx]
        if hw_o25_corr > 0.3:
            insights.append("Victoria del local correlacionada con muchos goles")
        elif hw_o25_corr < -0.2:
            insights.append("Victoria del local asociada a partido con pocos goles")
    except ValueError:
        pass

    # Insight sobre combinacion mas probable
    if top_combinations:
        tc = top_combinations[0]
        insights.append(
            f"Combinacion mas probable: {tc['market_a']} + {tc['market_b']} "
            f"({tc['joint_prob']*100:.0f}%)"
        )

    # Insight sobre valor (edge positivo)
    positive_edge = [c for c in top_combinations if c["edge"] > 0.05]
    if positive_edge:
        best = positive_edge[0]
        insights.append(
            f"Mayor valor: {best['market_a']} + {best['market_b']} "
            f"(+{best['edge']*100:.0f}% vs independencia)"
        )

    return insights

"""
Simulacion Monte Carlo para partidos de futbol.

Ejecuta miles de simulaciones del partido usando las distribuciones
de Poisson de cada equipo para generar una distribucion empirica
de resultados. Proporciona intervalos de confianza y percentiles
que complementan las probabilidades analiticas del modelo Poisson.

Uso:
    >>> result = monte_carlo_simulate(
    ...     lambda_home=1.8, lambda_away=1.2, n_simulations=10000
    ... )
    >>> print(result["home_win_pct"])
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
from scipy.stats import poisson

logger = logging.getLogger(__name__)

_DEFAULT_SIMULATIONS = 10000


def monte_carlo_simulate(
    lambda_home: float,
    lambda_away: float,
    n_simulations: int = _DEFAULT_SIMULATIONS,
    seed: int | None = None,
) -> dict[str, Any]:
    """
    Simula un partido N veces usando distribuciones de Poisson.

    Parameters
    ----------
    lambda_home:
        Goles esperados del equipo local.
    lambda_away:
        Goles esperados del equipo visitante.
    n_simulations:
        Numero de simulaciones a ejecutar (default: 10000).
    seed:
        Semilla para reproducibilidad (opcional).

    Returns
    -------
    dict con:
    - ``home_wins``, ``draws``, ``away_wins``: contadores
    - ``home_win_pct``, ``draw_pct``, ``away_win_pct``: porcentajes
    - ``total_goals``: dict con estadisticas de goles totales
      (mean, median, std, p5, p25, p50, p75, p95, min, max)
    - ``home_goals_dist``: distribucion de goles del local (0..6)
    - ``away_goals_dist``: distribucion de goles del visitante (0..6)
    - ``score_frequencies``: top 15 marcadores mas frecuentes
    - ``confidence_intervals``: IC al 95% para 1X2
    - ``over_under_dist``: probabilidades de Over/Under para varias lineas
    - ``btts_pct``: porcentaje de simulaciones donde ambos marcan
    """
    if seed is not None:
        np.random.seed(seed)

    # Generar goles simulados para cada equipo
    home_goals = np.random.poisson(lambda_home, n_simulations)
    away_goals = np.random.poisson(lambda_away, n_simulations)

    # Determinar resultados
    home_wins = int(np.sum(home_goals > away_goals))
    draws = int(np.sum(home_goals == away_goals))
    away_wins = int(np.sum(home_goals < away_goals))

    total_goals = home_goals + away_goals
    btts_yes = int(np.sum((home_goals >= 1) & (away_goals >= 1)))

    # Distribuciones de goles individuales
    max_g = 7
    home_dist = [
        round(float(np.mean(home_goals == g)), 4) for g in range(max_g)
    ]
    away_dist = [
        round(float(np.mean(away_goals == g)), 4) for g in range(max_g)
    ]

    # Frecuencias de marcadores
    score_counts: dict[tuple[int, int], int] = {}
    for h, a in zip(home_goals, away_goals):
        key = (int(h), int(a))
        score_counts[key] = score_counts.get(key, 0) + 1

    score_freqs = sorted(
        [
            {"home": h, "away": a, "count": c, "pct": round(c / n_simulations * 100, 2)}
            for (h, a), c in score_counts.items()
        ],
        key=lambda x: x["count"],
        reverse=True,
    )[:15]

    # Estadisticas de goles totales
    tg_stats = {
        "mean": round(float(np.mean(total_goals)), 2),
        "median": round(float(np.median(total_goals)), 2),
        "std": round(float(np.std(total_goals)), 2),
        "p5": round(float(np.percentile(total_goals, 5)), 2),
        "p25": round(float(np.percentile(total_goals, 25)), 2),
        "p50": round(float(np.percentile(total_goals, 50)), 2),
        "p75": round(float(np.percentile(total_goals, 75)), 2),
        "p95": round(float(np.percentile(total_goals, 95)), 2),
        "min": int(np.min(total_goals)),
        "max": int(np.max(total_goals)),
    }

    # Intervalos de confianza al 95% para 1X2 (bootstrap simple)
    n_bootstrap = 1000
    bootstrap_size = min(1000, n_simulations)
    hw_boot, dw_boot, aw_boot = [], [], []
    for _ in range(n_bootstrap):
        idx = np.random.choice(n_simulations, bootstrap_size, replace=True)
        h = np.sum(home_goals[idx] > away_goals[idx]) / bootstrap_size
        d = np.sum(home_goals[idx] == away_goals[idx]) / bootstrap_size
        a = np.sum(home_goals[idx] < away_goals[idx]) / bootstrap_size
        hw_boot.append(h)
        dw_boot.append(d)
        aw_boot.append(a)

    confidence_intervals = {
        "home_win": {
            "lower": round(float(np.percentile(hw_boot, 2.5)), 4),
            "upper": round(float(np.percentile(hw_boot, 97.5)), 4),
            "mean": round(float(np.mean(hw_boot)), 4),
        },
        "draw": {
            "lower": round(float(np.percentile(dw_boot, 2.5)), 4),
            "upper": round(float(np.percentile(dw_boot, 97.5)), 4),
            "mean": round(float(np.mean(dw_boot)), 4),
        },
        "away_win": {
            "lower": round(float(np.percentile(aw_boot, 2.5)), 4),
            "upper": round(float(np.percentile(aw_boot, 97.5)), 4),
            "mean": round(float(np.mean(aw_boot)), 4),
        },
    }

    # Over/Under para varias lineas
    lines = [0.5, 1.5, 2.5, 3.5, 4.5]
    over_under = {}
    for line in lines:
        over = float(np.mean(total_goals > line))
        over_under[str(line)] = {
            "over": round(over, 4),
            "under": round(1 - over, 4),
        }

    logger.info(
        "Monte Carlo (%d sims): H=%.1f%% D=%.1f%% A=%.1f%% | "
        "Total goles: %.2f | BTTS: %.1f%%",
        n_simulations,
        home_wins / n_simulations * 100,
        draws / n_simulations * 100,
        away_wins / n_simulations * 100,
        tg_stats["mean"],
        btts_yes / n_simulations * 100,
    )

    return {
        "n_simulations": n_simulations,
        "home_wins": home_wins,
        "draws": draws,
        "away_wins": away_wins,
        "home_win_pct": round(home_wins / n_simulations * 100, 2),
        "draw_pct": round(draws / n_simulations * 100, 2),
        "away_win_pct": round(away_wins / n_simulations * 100, 2),
        "total_goals": tg_stats,
        "home_goals_dist": home_dist,
        "away_goals_dist": away_dist,
        "score_frequencies": score_freqs,
        "confidence_intervals": confidence_intervals,
        "over_under": over_under,
        "btts_pct": round(btts_yes / n_simulations * 100, 2),
    }


def monte_carlo_vs_poisson(
    lambda_home: float,
    lambda_away: float,
    n_simulations: int = _DEFAULT_SIMULATIONS,
) -> dict[str, Any]:
    """
    Compara resultados Monte Carlo vs Poisson analitico.

    Parameters
    ----------
    lambda_home, lambda_away:
        Goles esperados de cada equipo.
    n_simulations:
        Numero de simulaciones Monte Carlo.

    Returns
    -------
    dict con comparacion lado a lado de ambos metodos.
    """
    mc = monte_carlo_simulate(lambda_home, lambda_away, n_simulations)

    # Poisson analitico
    max_g = 7
    home_probs = poisson.pmf(np.arange(max_g), lambda_home)
    away_probs = poisson.pmf(np.arange(max_g), lambda_away)
    matrix = np.outer(home_probs, away_probs)

    hw_analytic = float(np.sum(matrix[np.triu_indices(max_g, 1)]))
    draw_analytic = float(np.sum(np.diag(matrix)))
    aw_analytic = float(np.sum(matrix[np.tril_indices(max_g, -1)]))

    return {
        "monte_carlo": {
            "home_win": mc["home_win_pct"] / 100,
            "draw": mc["draw_pct"] / 100,
            "away_win": mc["away_win_pct"] / 100,
            "btts": mc["btts_pct"] / 100,
            "avg_total_goals": mc["total_goals"]["mean"],
        },
        "poisson_analytic": {
            "home_win": round(hw_analytic, 4),
            "draw": round(draw_analytic, 4),
            "away_win": round(aw_analytic, 4),
            "btts": round(
                float(1 - np.sum(matrix[0, :]) - np.sum(matrix[:, 0]) + matrix[0, 0]),
                4,
            ),
            "avg_total_goals": round(lambda_home + lambda_away, 2),
        },
        "differences": {
            "home_win": round(mc["home_win_pct"] / 100 - hw_analytic, 4),
            "draw": round(mc["draw_pct"] / 100 - draw_analytic, 4),
            "away_win": round(mc["away_win_pct"] / 100 - aw_analytic, 4),
        },
    }

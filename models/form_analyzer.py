"""
Analisis de forma reciente de equipos de futbol.

Calcula estadisticas de los ultimos N partidos de un equipo
para identificar tendencias de rendimiento (mejorando, estable,
empeorando) y patrones de goles.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

_FORM_MATCHES = 5  # Numero de partidos recientes a analizar


def _is_finished_with_score(match: dict[str, Any]) -> bool:
    """Devuelve True si el partido esta finalizado y tiene marcador."""
    return (
        match.get("status") == "FINISHED"
        and match.get("home_score") is not None
        and match.get("away_score") is not None
    )


def _match_result_for_team(
    match: dict[str, Any], team_name: str
) -> dict[str, Any] | None:
    """
    Extrae el resultado de un partido para un equipo especifico.

    Returns dict con: result (W/D/L), goals_for, goals_against, is_home, date
    o None si el equipo no participo o no hay marcador.
    """
    if not _is_finished_with_score(match):
        return None

    home = match.get("home_team", "")
    away = match.get("away_team", "")
    home_score = match["home_score"]
    away_score = match["away_score"]

    if home == team_name:
        is_home = True
        gf, ga = home_score, away_score
    elif away == team_name:
        is_home = False
        gf, ga = away_score, home_score
    else:
        return None

    if gf > ga:
        result = "W"
    elif gf == ga:
        result = "D"
    else:
        result = "L"

    return {
        "result": result,
        "goals_for": gf,
        "goals_against": ga,
        "is_home": is_home,
        "opponent": away if is_home else home,
        "date": match.get("utc_date", ""),
        "competition": match.get("competition", ""),
    }


def get_recent_form(
    team_name: str,
    all_matches: list[dict[str, Any]],
    n: int = _FORM_MATCHES,
) -> dict[str, Any]:
    """
    Analiza la forma reciente de un equipo.

    Parameters
    ----------
    team_name:
        Nombre exacto del equipo.
    all_matches:
        Lista de todos los partidos (finalizados y pendientes).
    n:
        Numero de partidos recientes a considerar (default: 5).

    Returns
    -------
    dict con:
    - ``matches``: lista de dicts con resultado de cada partido reciente
    - ``form_string``: string tipo "WDLWW" (W=Win, D=Draw, L=Loss)
    - ``wins``, ``draws``, ``losses``: contadores
    - ``goals_for``, ``goals_against``: totales en forma reciente
    - ``avg_goals_for``, ``avg_goals_against``: promedios
    - ``clean_sheets``: partidos sin recibir goles
    - ``failed_to_score``: partidos sin marcar
    - ``trend``: "improving", "stable", o "declining"
    - ``points``: puntos obtenidos (W=3, D=1, L=0)
    - ``max_points``: puntos maximos posibles (n*3)
    - ``points_pct``: porcentaje de puntos obtenidos
    """
    finished = [m for m in all_matches if _is_finished_with_score(m)]

    # Ordenar por fecha descendente (mas reciente primero)
    finished.sort(key=lambda m: m.get("utc_date", ""), reverse=True)

    recent: list[dict[str, Any]] = []
    for m in finished:
        res = _match_result_for_team(m, team_name)
        if res is not None:
            recent.append(res)
        if len(recent) >= n:
            break

    # Rellenar si hay menos de n partidos
    while len(recent) < n:
        recent.append({
            "result": "—",
            "goals_for": 0,
            "goals_against": 0,
            "is_home": False,
            "opponent": "N/A",
            "date": "",
            "competition": "",
        })

    wins = sum(1 for r in recent if r["result"] == "W")
    draws = sum(1 for r in recent if r["result"] == "D")
    losses = sum(1 for r in recent if r["result"] == "L")
    goals_for = sum(r["goals_for"] for r in recent)
    goals_against = sum(r["goals_against"] for r in recent)
    clean_sheets = sum(1 for r in recent if r["goals_against"] == 0)
    failed_to_score = sum(1 for r in recent if r["goals_for"] == 0)
    points = wins * 3 + draws
    max_points = n * 3

    form_string = "".join(r["result"] for r in recent)

    # Tendencia: comparar primera mitad vs segunda mitad de la forma
    half = n // 2
    if half > 0 and len(recent) >= n:
        first_half_pts = sum(
            3 if r["result"] == "W" else 1 if r["result"] == "D" else 0
            for r in recent[half:]  # mas antiguos
        )
        second_half_pts = sum(
            3 if r["result"] == "W" else 1 if r["result"] == "D" else 0
            for r in recent[:half]  # mas recientes
        )
        diff = second_half_pts - first_half_pts
        if diff >= 2:
            trend = "improving"
        elif diff <= -2:
            trend = "declining"
        else:
            trend = "stable"
    else:
        trend = "stable"

    logger.debug(
        "Forma de %s: %s (%dP/%dP, GF:%d GA:%d, tendencia: %s)",
        team_name, form_string, points, max_points,
        goals_for, goals_against, trend,
    )

    return {
        "matches": recent,
        "form_string": form_string,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "avg_goals_for": round(goals_for / n, 2) if n > 0 else 0,
        "avg_goals_against": round(goals_against / n, 2) if n > 0 else 0,
        "clean_sheets": clean_sheets,
        "failed_to_score": failed_to_score,
        "trend": trend,
        "points": points,
        "max_points": max_points,
        "points_pct": round(points / max_points * 100, 1) if max_points > 0 else 0,
    }


def get_head_to_head(
    home_team: str,
    away_team: str,
    all_matches: list[dict[str, Any]],
    n: int = 10,
) -> dict[str, Any]:
    """
    Analiza el historial directo entre dos equipos.

    Parameters
    ----------
    home_team:
        Nombre del equipo local.
    away_team:
        Nombre del equipo visitante.
    all_matches:
        Lista de todos los partidos.
    n:
        Maximo de enfrentamientos a retornar (default: 10).

    Returns
    -------
    dict con:
    - ``matches``: lista de enfrentamientos directos
    - ``total``: total de enfrentamientos encontrados
    - ``home_wins``: victorias del equipo local (como local)
    - ``away_wins``: victorias del equipo visitante (como visitante)
    - ``draws``: empates
    - ``avg_goals``: promedio de goles totales por enfrentamiento
    - ``home_avg_goals``: promedio de goles del local
    - ``away_avg_goals``: promedio de goles del visitante
    - ``btts_count``: veces que ambos marcaron
    - ``btts_pct``: porcentaje de BTTS
    - ``over_25_count``: veces que hubo mas de 2.5 goles
    - ``over_25_pct``: porcentaje de Over 2.5
    """
    h2h: list[dict[str, Any]] = []

    for m in all_matches:
        if not _is_finished_with_score(m):
            continue

        home = m.get("home_team", "")
        away = m.get("away_team", "")
        hs = m["home_score"]
        aws = m["away_score"]

        # Coincidencia directa (local vs visitante exactos)
        if home == home_team and away == away_team:
            h2h.append({
                "date": m.get("utc_date", ""),
                "competition": m.get("competition", ""),
                "home_team": home,
                "away_team": away,
                "home_score": hs,
                "away_score": aws,
                "winner": "home" if hs > aws else ("away" if aws > hs else "draw"),
            })
        # Coincidencia inversa (el "local" de hoy fue visitante antes)
        elif home == away_team and away == home_team:
            h2h.append({
                "date": m.get("utc_date", ""),
                "competition": m.get("competition", ""),
                "home_team": home,
                "away_team": away,
                "home_score": hs,
                "away_score": aws,
                "winner": "away" if hs > aws else ("home" if aws > hs else "draw"),
            })

    # Ordenar por fecha descendente
    h2h.sort(key=lambda x: x["date"], reverse=True)
    h2h = h2h[:n]

    total = len(h2h)
    if total == 0:
        return {
            "matches": [],
            "total": 0,
            "home_wins": 0,
            "away_wins": 0,
            "draws": 0,
            "avg_goals": 0,
            "home_avg_goals": 0,
            "away_avg_goals": 0,
            "btts_count": 0,
            "btts_pct": 0,
            "over_25_count": 0,
            "over_25_pct": 0,
        }

    home_wins = sum(1 for m in h2h if m["winner"] == "home")
    away_wins = sum(1 for m in h2h if m["winner"] == "away")
    draws = sum(1 for m in h2h if m["winner"] == "draw")

    total_goals = sum(m["home_score"] + m["away_score"] for m in h2h)
    home_goals = sum(m["home_score"] for m in h2h)
    away_goals = sum(m["away_score"] for m in h2h)

    btts = sum(1 for m in h2h if m["home_score"] > 0 and m["away_score"] > 0)
    over_25 = sum(1 for m in h2h if m["home_score"] + m["away_score"] > 2.5)

    logger.debug(
        "H2H %s vs %s: %d partidos (H:%d D:%d A:%d, avg_goals:%.2f)",
        home_team, away_team, total, home_wins, draws, away_wins,
        total_goals / total if total > 0 else 0,
    )

    return {
        "matches": h2h,
        "total": total,
        "home_wins": home_wins,
        "away_wins": away_wins,
        "draws": draws,
        "avg_goals": round(total_goals / total, 2),
        "home_avg_goals": round(home_goals / total, 2),
        "away_avg_goals": round(away_goals / total, 2),
        "btts_count": btts,
        "btts_pct": round(btts / total * 100, 1),
        "over_25_count": over_25,
        "over_25_pct": round(over_25 / total * 100, 1),
    }

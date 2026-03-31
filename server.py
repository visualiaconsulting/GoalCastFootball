"""
FastAPI server para Match Score Soccer.

Expone la lógica Python existente (MatchRepository, MatchPredictor)
como una REST API JSON consumida por el frontend React.

Endpoints:
    GET  /api/competitions   → Lista de ligas con partidos pendientes
    GET  /api/matches        → Partidos futuros (opcional: ?competition=PL)
    GET  /api/predictions    → Partidos + predicciones (?competition=PL)
    POST /api/refresh        → Actualiza datos y recalibra modelos

Uso:
    python server.py
    → http://localhost:8000
"""

import logging
import sys
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import COMPETITIONS, COMPETITION_IDS
from api.client import FootballAPIClient
from data.repository import MatchRepository
from models.poisson import PoissonModel
from models.elo import EloModel
from models.predictor import MatchPredictor, MatchPrediction

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-25s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.FileHandler("match_score.log", encoding="utf-8"),
        logging.StreamHandler(sys.stderr),
    ],
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Estado global de la aplicación (inicializado al arrancar)
# ---------------------------------------------------------------------------

class AppState:
    api_client: FootballAPIClient
    repository: MatchRepository
    predictor: MatchPredictor

state = AppState()


def _to_api_format(flat_matches: list[dict]) -> list[dict]:
    """Convierte formato plano del repo al formato anidado que espera EloModel."""
    result = []
    for m in flat_matches:
        result.append({
            "utcDate": m.get("utc_date", ""),
            "status": m.get("status", ""),
            "homeTeam": {"name": m.get("home_team", "")},
            "awayTeam": {"name": m.get("away_team", "")},
            "score": {
                "fullTime": {
                    "home": m.get("home_score"),
                    "away": m.get("away_score"),
                },
            },
        })
    return result


def _calibrate_and_generate() -> list[MatchPrediction]:
    """Calibra modelos ELO con datos históricos y genera predicciones."""
    finished = state.repository.get_finished()
    if finished:
        api_format = _to_api_format(finished)
        state.predictor.elo.process_historical(api_format)
        updated_ratings = state.predictor.elo.get_all_ratings()
        state.repository.save_elo_ratings(updated_ratings)
        logger.info("ELO calibrado con %d partidos.", len(finished))

    scheduled = state.repository.get_scheduled()
    all_matches = state.repository.load_matches()
    if not scheduled:
        return []

    predictions = state.predictor.predict_all(scheduled, all_matches)
    logger.info("Predicciones generadas: %d.", len(predictions))
    return predictions


# Caché en memoria de las predicciones actuales
_predictions_cache: list[MatchPrediction] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializa componentes al arrancar el servidor."""
    global _predictions_cache

    logger.info("Inicializando componentes...")
    state.api_client = FootballAPIClient()
    state.repository = MatchRepository()

    poisson = PoissonModel()
    elo = EloModel()
    state.predictor = MatchPredictor(poisson, elo)

    # Cargar ratings ELO persistidos
    saved_ratings = state.repository.load_elo_ratings()
    if saved_ratings:
        elo.set_ratings(saved_ratings)
        logger.info("Ratings ELO cargados: %d equipos.", len(saved_ratings))

    # Si hay datos locales, generar predicciones al arranque
    existing = state.repository.load_matches()
    if existing:
        try:
            _predictions_cache = _calibrate_and_generate()
            logger.info("Predicciones iniciales: %d.", len(_predictions_cache))
        except Exception as e:
            logger.warning("No se pudieron generar predicciones iniciales: %s", e)
    else:
        logger.info("Sin datos locales. Usa POST /api/refresh para descargar.")

    yield  # <-- servidor corriendo

    logger.info("Servidor apagado.")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Match Score Soccer API",
    description="Predicciones de partidos de fútbol con modelos Poisson y ELO",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: permite que el dev server de Vite (puerto 5173) llame a la API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:4173", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helpers de serialización
# ---------------------------------------------------------------------------

def _prediction_to_dict(pred: MatchPrediction) -> dict:
    """Convierte MatchPrediction a dict JSON-serializable."""
    d = asdict(pred)
    # top_scores: list of tuples → list of dicts
    d["top_scores"] = [
        {"home": s[0], "away": s[1], "probability": round(s[2], 4)}
        for s in pred.top_scores
    ]
    # Redondear floats a 4 decimales
    for key in ("home_win", "draw", "away_win", "over_25", "under_25",
                "btts_yes", "btts_no", "expected_home_goals", "expected_away_goals",
                "home_elo", "away_elo", "poisson_home_win", "poisson_draw",
                "poisson_away_win", "elo_home_win", "elo_draw", "elo_away_win"):
        if key in d:
            d[key] = round(d[key], 4)
    d["confidence"] = round(pred.confidence, 1)
    # Nombre legible de la competición
    comp_info = COMPETITIONS.get(pred.competition, (pred.competition, ""))
    d["competition_name"] = comp_info[0] if isinstance(comp_info, tuple) else comp_info
    d["competition_country"] = comp_info[1] if isinstance(comp_info, tuple) else ""
    return d


def _match_to_dict(match: dict) -> dict:
    """Enriquece un match dict con el nombre legible de la competición."""
    m = dict(match)
    comp_id = m.get("competition", "")
    comp_info = COMPETITIONS.get(comp_id, (comp_id, ""))
    m["competition_name"] = comp_info[0] if isinstance(comp_info, tuple) else comp_info
    m["competition_country"] = comp_info[1] if isinstance(comp_info, tuple) else ""
    return m


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/competitions")
def get_competitions():
    """
    Lista de ligas/torneos que tienen al menos un partido pendiente en los datos locales.
    """
    scheduled = state.repository.get_scheduled()

    # Contar partidos por competición
    counts: dict[str, int] = {}
    for m in scheduled:
        comp = m.get("competition", "")
        counts[comp] = counts.get(comp, 0) + 1

    result = []
    for comp_id, count in sorted(counts.items(), key=lambda x: -x[1]):
        comp_info = COMPETITIONS.get(comp_id, (comp_id, ""))
        name = comp_info[0] if isinstance(comp_info, tuple) else comp_info
        country = comp_info[1] if isinstance(comp_info, tuple) else ""
        result.append({
            "id": comp_id,
            "name": name,
            "country": country,
            "match_count": count,
        })

    return {"competitions": result, "total": len(scheduled)}


@app.get("/api/matches")
def get_matches(competition: Optional[str] = Query(None)):
    """
    Partidos futuros (SCHEDULED / TIMED).
    Si se pasa ?competition=PL devuelve solo esa liga.
    """
    scheduled = state.repository.get_scheduled()

    if competition:
        comp_upper = competition.upper()
        scheduled = [m for m in scheduled if m.get("competition", "").upper() == comp_upper]

    # Ordenar por fecha ascendente
    scheduled.sort(key=lambda m: m.get("utc_date", ""))

    return {
        "matches": [_match_to_dict(m) for m in scheduled],
        "total": len(scheduled),
        "competition": competition,
        "last_update": state.repository.get_last_update(),
    }


@app.get("/api/predictions")
def get_predictions(competition: Optional[str] = Query(None)):
    """
    Predicciones calculadas para partidos futuros.
    Si se pasa ?competition=PL devuelve solo esa liga.
    """
    global _predictions_cache

    preds = _predictions_cache

    if competition:
        comp_upper = competition.upper()
        preds = [p for p in preds if p.competition.upper() == comp_upper]

    if not preds and _predictions_cache:
        # Competición solicitada no tiene predicciones
        return {"predictions": [], "total": 0, "competition": competition}

    # Ordenar: primero insuficiente_data=False, luego por fecha
    preds_sorted = sorted(
        preds,
        key=lambda p: (p.insufficient_data, p.match_date)
    )

    return {
        "predictions": [_prediction_to_dict(p) for p in preds_sorted],
        "total": len(preds_sorted),
        "competition": competition,
        "last_update": state.repository.get_last_update(),
    }


@app.post("/api/refresh")
def refresh_data():
    """
    Descarga nuevos datos de football-data.org, recalibra modelos y
    regenera predicciones. Puede tardar 1-2 minutos por rate limiting.
    """
    global _predictions_cache

    logger.info("Iniciando actualización desde API...")

    try:
        # Descargar datos
        finished_by_comp = state.api_client.get_all_finished()
        scheduled_by_comp = state.api_client.get_all_scheduled()

        all_matches: list[dict] = []
        for matches in finished_by_comp.values():
            all_matches.extend(matches)
        for matches in scheduled_by_comp.values():
            all_matches.extend(matches)

        state.repository.save_matches(all_matches)
        logger.info("Partidos guardados: %d total.", len(all_matches))

        # Recalibrar y regenerar
        _predictions_cache = _calibrate_and_generate()

        return {
            "success": True,
            "total_matches": len(all_matches),
            "total_predictions": len(_predictions_cache),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        logger.error("Error en refresh: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/status")
def get_status():
    """Estado del servidor: datos disponibles, última actualización."""
    all_matches = state.repository.load_matches()
    scheduled = state.repository.get_scheduled()
    return {
        "total_matches": len(all_matches),
        "scheduled_matches": len(scheduled),
        "predictions_cached": len(_predictions_cache),
        "last_update": state.repository.get_last_update(),
        "competitions_available": len(COMPETITIONS),
    }


# ---------------------------------------------------------------------------
# Servir el frontend React (archivos estáticos del build de Vite)
# ---------------------------------------------------------------------------

FRONTEND_DIST = Path(__file__).parent / "frontend" / "dist"

if FRONTEND_DIST.exists():
    # Sirve los archivos compilados de React en producción
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return {
            "message": "Match Score Soccer API",
            "note": "Ejecuta 'npm run build' en /frontend para servir el frontend.",
            "docs": "/docs",
        }


# ---------------------------------------------------------------------------
# Arranque
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,         # hot-reload en desarrollo
        reload_dirs=["."],
        log_level="info",
    )

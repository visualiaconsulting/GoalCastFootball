"""
Configuracion central del proyecto Match Score Soccer.

Carga variables de entorno desde .env y define constantes
para la API football-data.org y los modelos de prediccion.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Cargar variables de entorno
# ---------------------------------------------------------------------------
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH)

FOOTBALL_DATA_API_KEY: str = os.getenv("FOOTBALL_DATA_API_KEY", "")

if not FOOTBALL_DATA_API_KEY:
    raise RuntimeError(
        "FOOTBALL_DATA_API_KEY no encontrada en .env. "
        "Registrate gratis en https://www.football-data.org/client/register"
    )

# ---------------------------------------------------------------------------
# API football-data.org
# ---------------------------------------------------------------------------
BASE_URL: str = "https://api.football-data.org/v4"
REQUEST_TIMEOUT: int = 15

HEADERS: dict = {
    "X-Auth-Token": FOOTBALL_DATA_API_KEY,
    "Content-Type": "application/json",
}

# Rate limit del plan free: 10 peticiones/minuto
RATE_LIMIT_MAX_REQUESTS: int = int(os.getenv("API_RATE_LIMIT", "10"))
RATE_LIMIT_WINDOW_SECONDS: int = 60
API_DELAY_SECONDS: float = float(os.getenv("API_DELAY_MS", "1000")) / 1000.0

# ---------------------------------------------------------------------------
# Competiciones gratuitas disponibles
# ---------------------------------------------------------------------------
# Mapa: codigo_api -> (nombre_display, pais)
COMPETITIONS: dict[str, tuple[str, str]] = {
    "PL":  ("Premier League", "Inglaterra"),
    "ELC": ("Championship", "Inglaterra"),
    "DED": ("Eredivisie", "Holanda"),
    "FL1": ("Ligue 1", "Francia"),
    "BL1": ("Bundesliga", "Alemania"),
    "SA":  ("Serie A", "Italia"),
    "PPL": ("Primeira Liga", "Portugal"),
    "SPL": ("Scottish Premiership", "Escocia"),
    "CL":  ("UEFA Champions League", "Europa"),
    "EL":  ("UEFA Europa League", "Europa"),
    "EC":  ("European Championship", "Europa"),
    "WC":  ("FIFA World Cup", "Mundial"),
}

# Lista de IDs para iteracion rapida
COMPETITION_IDS: list[str] = list(COMPETITIONS.keys())

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
CACHE_DIR: str = os.path.join(
    Path(__file__).resolve().parent, "data", "cache"
)
CACHE_TTL: int = 300  # 5 minutos

# ---------------------------------------------------------------------------
# Rutas de datos locales
# ---------------------------------------------------------------------------
DATA_DIR: str = os.path.join(Path(__file__).resolve().parent, "data")
MATCHES_FILE: str = os.path.join(DATA_DIR, "matches.json")
ELO_RATINGS_FILE: str = os.path.join(DATA_DIR, "elo_ratings.json")

# ---------------------------------------------------------------------------
# Modelos de prediccion
# ---------------------------------------------------------------------------
# Pesos para combinar modelos
POISSON_WEIGHT: float = 0.6
ELO_WEIGHT: float = 0.4

# ELO
ELO_INITIAL_RATING: float = 1500.0
ELO_K_FACTOR: float = 32.0
ELO_HOME_ADVANTAGE: float = 100.0

# Poisson
POISSON_MAX_GOALS: int = 6  # Matriz de 0..6 (7x7)

# Actualizacion automatica
AUTO_REFRESH_MINUTES: int = int(os.getenv("AUTO_REFRESH_MINUTES", "30"))

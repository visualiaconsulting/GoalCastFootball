# GoalCast ⚽

> Predicciones estadísticas de partidos de fútbol usando modelos Poisson y ELO.

GoalCast analiza los próximos partidos de las principales ligas europeas y mundiales,
calculando probabilidades de resultado mediante dos modelos estadísticos combinados.
Incluye una interfaz de terminal interactiva y un dashboard web moderno.

---

## Características

- **Predicciones 1X2** — Victoria Local · Empate · Victoria Visitante
- **Over/Under 2.5** — Probabilidad de más o menos de 2.5 goles en el partido
- **Ambos Marcan (BTTS)** — Probabilidad de que ambos equipos anoten
- **Top 5 marcadores exactos** — Los resultados más probables con su porcentaje
- **Rating ELO dinámico** — Rating calibrado con resultados históricos y ventaja de local
- **Índice de confianza** — Mide la solidez de cada pronóstico
- **9 competiciones gratuitas** — Premier League, Bundesliga, Serie A, Champions, y más
- **Caché inteligente** — Minimiza llamadas a la API y respeta el rate limit de 10 req/min
- **Doble interfaz** — Terminal interactiva (`main.py`) o dashboard web (`server.py`)

---

## Demo rápida

```
Real Madrid CF  vs  FC Bayern München   │  Champions League  │  07/04/2026
─────────────────────────────────────────────────────────────────────────────
  1X2      Local 32%  │  Empate 22%  │  Visitante 46%
  O/U 2.5  Over  72%  │  Under  28%
  BTTS     Sí    71%  │  No     29%

  Top marcadores:  1-2 (8.4%)  ·  1-1 (8.1%)  ·  2-2 (7.1%)  ·  2-1 (6.8%)

  ELO  Real Madrid 1606  ·  Bayern 1756     Pronóstico: AWAY   Confianza: 50%
```

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Servidor API | Python 3.10 + FastAPI + Uvicorn |
| Modelos estadísticos | NumPy + SciPy (Poisson) · math stdlib (ELO) |
| Dashboard web | React 18 + Vite 5 + Tailwind CSS 3 |
| Datos | football-data.org API v4 (plan gratuito) |
| Persistencia | JSON local (`matches.json`, `elo_ratings.json`) |

---

## Requisitos

- Python **3.10** o superior
- Node.js **18** o superior *(solo si vas a modificar el frontend)*
- API key gratuita de [football-data.org](https://www.football-data.org/client/register)

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/TU_USUARIO/goalcast.git
cd goalcast
```

### 2. Configurar la API key

```bash
cp .env.example .env
# Edita .env y añade tu FOOTBALL_DATA_API_KEY
```

### 3. Instalar dependencias Python

```bash
pip install -r requirements.txt
```

### 4. (Opcional) Reconstruir el frontend

El build de producción ya está incluido en `frontend/dist/`. Solo es necesario si
quieres modificar el código React:

```bash
cd frontend
npm install
npm run build
cd ..
```

---

## Uso

### Modo web *(recomendado)*

```bash
python server.py
```

Abre el navegador en **http://localhost:8000**

La primera vez, si no hay datos locales, pulsa **"Actualizar datos"** en la
interfaz para descargar los partidos (~1-2 min por el rate limit de la API).

### Modo terminal

```bash
python main.py
```

Menú interactivo en consola con las opciones:

| Tecla | Acción |
|---|---|
| `A` | Actualizar datos desde la API |
| `F` | Filtrar por competición |
| `D` | Ver detalles de un partido |
| `S` | Salir |

---

## Endpoints de la API REST

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/status` | Estado del servidor y conteo de datos |
| `GET` | `/api/competitions` | Ligas con partidos pendientes |
| `GET` | `/api/matches?competition=PL` | Partidos futuros (filtrable) |
| `GET` | `/api/predictions?competition=PL` | Predicciones calculadas |
| `POST` | `/api/refresh` | Descarga datos frescos y recalcula |

Documentación interactiva Swagger: **http://localhost:8000/docs**

---

## Desarrollo del frontend

**Terminal 1** — servidor Python con hot-reload:

```bash
python server.py
```

**Terminal 2** — dev server Vite (proxy a :8000):

```bash
cd frontend
npm run dev
# → http://localhost:5173
```

Cuando termines de editar:

```bash
cd frontend && npm run build
```

---

## Competiciones disponibles (plan gratuito)

| Código | Competición | País/Región |
|---|---|---|
| `PL` | Premier League | Inglaterra |
| `ELC` | Championship | Inglaterra |
| `DED` | Eredivisie | Holanda |
| `FL1` | Ligue 1 | Francia |
| `BL1` | Bundesliga | Alemania |
| `SA` | Serie A | Italia |
| `PPL` | Primeira Liga | Portugal |
| `CL` | UEFA Champions League | Europa |
| `WC` | FIFA World Cup | Mundial |

> `SPL` (Scottish Premiership) y `EL` (UEFA Europa League) están en el plan gratuito
> pero actualmente devuelven 403 según temporada.

---

## Cómo funcionan los modelos

### Modelo Poisson

Asume que los goles de cada equipo siguen distribuciones de Poisson independientes.
La tasa esperada (λ) se calcula a partir de la fuerza ofensiva y defensiva de cada
equipo relativa al promedio de la liga:

```
λ_local     = ataque_local     × defensa_visitante × media_liga_local
λ_visitante = ataque_visitante × defensa_local      × media_liga_visitante

P(h, a) = Poisson(h, λ_local) × Poisson(a, λ_visitante)
```

Se genera una matriz de marcadores 7×7 (hasta 6-6) de la que se derivan todas las
probabilidades. Implementado en `models/poisson.py`.

### Modelo ELO

Rating dinámico actualizado tras cada partido:

```
E_local = 1 / (1 + 10^((rating_rival − rating_local − ventaja_local) / 400))
nuevo_rating = rating_actual + K × (resultado_real − E_local)
```

- Rating inicial: **1500**
- K-factor: **32**
- Ventaja de local: **+100 puntos ELO**

Implementado en `models/elo.py`.

### Predicción combinada

```
1X2_final = 0.6 × Poisson + 0.4 × ELO
```

Los pesos son ajustables en `config.py` (`POISSON_WEIGHT`, `ELO_WEIGHT`).
La confianza baja si hay pocos datos históricos o si los dos modelos discrepan.

---

## Estructura del proyecto

```
goalcast/
│
├── .env.example              # Plantilla de variables de entorno
├── .gitignore
├── requirements.txt          # Dependencias Python
├── config.py                 # Configuración central (API, modelos, rutas)
├── main.py                   # Punto de entrada: modo terminal
├── server.py                 # Servidor FastAPI: modo web
│
├── api/
│   ├── client.py             # FootballAPIClient (rate limiting + caché)
│   └── endpoints.py          # Constantes de rutas de la API
│
├── models/
│   ├── poisson.py            # Modelo de distribución Poisson
│   ├── elo.py                # Sistema de rating ELO
│   └── predictor.py          # MatchPredictor → MatchPrediction (dataclass)
│
├── data/
│   ├── repository.py         # MatchRepository: lectura/escritura JSON
│   ├── cache.py              # ResponseCache: caché de respuestas API en disco
│   ├── matches.json          # Partidos almacenados localmente
│   ├── elo_ratings.json      # Ratings ELO persistidos por equipo
│   └── cache/                # Archivos de caché por competición (TTL 5 min)
│
├── ui/
│   └── console.py            # ConsoleUI: interfaz de terminal interactiva
│
├── tests/
│   └── test_models.py        # Tests unitarios (Poisson + ELO)
│
└── frontend/                 # Dashboard web
    ├── src/
    │   ├── App.jsx
    │   ├── api/footballApi.js
    │   ├── components/
    │   │   ├── Header.jsx
    │   │   ├── LeagueFilter.jsx
    │   │   ├── MatchTable.jsx
    │   │   ├── PredictionsTable.jsx
    │   │   └── ProbabilityBar.jsx
    │   ├── hooks/useMatches.js
    │   └── utils/format.js
    └── dist/                 # Build de producción (servido por FastAPI)
```

---

## Variables de entorno

| Variable | Descripción | Default |
|---|---|---|
| `FOOTBALL_DATA_API_KEY` | API key de football-data.org | *(requerida)* |
| `API_RATE_LIMIT` | Máx. peticiones por minuto | `10` |
| `API_DELAY_MS` | Delay entre peticiones (ms) | `1000` |
| `AUTO_REFRESH_MINUTES` | Intervalo de auto-actualización | `30` |

---

## Tests

```bash
pytest tests/ -v
```

Los tests cubren el modelo Poisson (lambdas, matriz de marcadores, 1X2/O-U/BTTS)
y el modelo ELO (expected score, actualización de ratings, probabilidades 1X2).

---

## Limitaciones del plan gratuito

- **Rate limit**: 10 req/min → descarga completa ~1-2 minutos
- **Delay de datos en vivo**: 1 minuto (no afecta: solo usamos `SCHEDULED`)
- **Sin estadísticas avanzadas**: el modelo usa únicamente resultados históricos
  (no hay datos de tiros, posesión, xG, etc.)

---

## Créditos

Datos proporcionados por [football-data.org](https://www.football-data.org) — API REST
gratuita de fútbol.

Metodología estadística basada en el modelo de Dixon & Coles (1997) para predicción
Poisson y el sistema de rating ELO estándar (Arpad Elo, 1960).

---

## Licencia

MIT — libre para uso personal y educativo.

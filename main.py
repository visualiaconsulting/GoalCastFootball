"""
Punto de entrada principal de Match Score Soccer.

Orquesta la descarga de datos desde football-data.org, la calibracion
de los modelos Poisson y ELO, la generacion de predicciones y la
interfaz de consola interactiva.

Uso:
    python main.py
"""

import sys
import logging
from typing import Optional

from config import COMPETITION_IDS, COMPETITIONS
from api.client import FootballAPIClient
from data.repository import MatchRepository
from models.poisson import PoissonModel
from models.elo import EloModel
from models.predictor import MatchPredictor, MatchPrediction

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def setup_logging() -> None:
    """Configura logging a archivo (INFO) y a stderr (WARNING).

    El archivo ``match_score.log`` registra todos los mensajes de nivel
    INFO o superior.  En la consola solo se muestran mensajes de nivel
    WARNING o superior para no interferir con la interfaz de usuario.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Handler: archivo con nivel INFO
    file_handler = logging.FileHandler(
        "match_score.log", encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_fmt = logging.Formatter(
        "%(asctime)s  %(name)-25s  %(levelname)-8s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_fmt)
    root_logger.addHandler(file_handler)

    # Handler: stderr con nivel WARNING
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.WARNING)
    console_fmt = logging.Formatter("%(levelname)s: %(message)s")
    console_handler.setFormatter(console_fmt)
    root_logger.addHandler(console_handler)


# ---------------------------------------------------------------------------
# Inicializacion de componentes
# ---------------------------------------------------------------------------

def initialize() -> tuple:
    """Crea e inicializa todos los componentes principales de la aplicacion.

    Returns:
        Tupla ``(api_client, repository, predictor, ui)`` lista para usar.

    Raises:
        RuntimeError: Si no se puede importar ``ConsoleUI`` (ui/console.py).
    """
    # Importar ConsoleUI aqui para dar un mensaje claro si no existe
    from ui.console import ConsoleUI

    api_client = FootballAPIClient()
    repository = MatchRepository()

    poisson = PoissonModel()
    elo = EloModel()
    predictor = MatchPredictor(poisson, elo)
    ui = ConsoleUI()

    # Cargar ratings ELO persistidos si existen
    saved_ratings = repository.load_elo_ratings()
    if saved_ratings:
        elo.set_ratings(saved_ratings)
        logger.info(
            "Ratings ELO cargados desde disco: %d equipos.", len(saved_ratings),
        )
    else:
        logger.info("Sin ratings ELO persistidos; se usaran valores iniciales.")

    return api_client, repository, predictor, ui


# ---------------------------------------------------------------------------
# Actualizacion de datos
# ---------------------------------------------------------------------------

def update_data(
    api_client: FootballAPIClient,
    repository: MatchRepository,
    ui: "ConsoleUI",  # type: ignore[name-defined]
) -> int:
    """Descarga partidos finalizados y programados y los guarda en el repositorio.

    Pasos:
    1. Muestra indicador de actualizacion en la consola.
    2. Descarga partidos finalizados de todas las competiciones.
    3. Descarga partidos programados de todas las competiciones.
    4. Fusiona ambos conjuntos en una lista unica.
    5. Guarda en el repositorio (merge con datos existentes).
    6. Muestra resumen de la actualizacion.

    Args:
        api_client: Cliente de la API football-data.org.
        repository: Repositorio local de datos.
        ui: Interfaz de consola.

    Returns:
        Cantidad total de partidos almacenados tras la actualizacion.
    """
    ui.print_updating()

    # Contar partidos previos para calcular cuantos son nuevos
    previous_count = len(repository.load_matches())

    # Obtener partidos finalizados de todas las competiciones
    logger.info("Descargando partidos finalizados...")
    finished_by_comp = api_client.get_all_finished()

    # Obtener partidos programados de todas las competiciones
    logger.info("Descargando partidos programados...")
    scheduled_by_comp = api_client.get_all_scheduled()

    # Aplanar diccionarios en una sola lista
    all_matches: list[dict] = []
    for matches in finished_by_comp.values():
        all_matches.extend(matches)
    for matches in scheduled_by_comp.values():
        all_matches.extend(matches)

    # Guardar en repositorio (merge inteligente por match_id)
    repository.save_matches(all_matches)

    total_count = len(repository.load_matches())
    new_count = max(0, total_count - previous_count)

    ui.print_update_complete(new_count, total_count)
    logger.info(
        "Actualizacion completa: %d nuevos, %d totales.", new_count, total_count,
    )

    return total_count


# ---------------------------------------------------------------------------
# Calibracion de modelos
# ---------------------------------------------------------------------------

def calibrate_models(
    repository: MatchRepository,
    predictor: MatchPredictor,
) -> None:
    """Calibra el modelo ELO con los partidos historicos almacenados.

    Pasos:
    1. Carga partidos finalizados del repositorio.
    2. Los pasa por ``EloModel.process_historical`` para actualizar
       los ratings de todos los equipos.
    3. Persiste los ratings actualizados en disco.

    Args:
        repository: Repositorio local de datos.
        predictor: Motor de prediccion (contiene elo_model).
    """
    finished = repository.get_finished()

    if not finished:
        logger.info("Sin partidos finalizados para calibrar modelos.")
        return

    logger.info("Calibrando modelo ELO con %d partidos finalizados...", len(finished))

    # process_historical espera formato con claves anidadas (utcDate,
    # homeTeam.name, score.fullTime.home, etc.).  El repositorio almacena
    # formato plano (utc_date, home_team, home_score).  Convertimos:
    api_format_matches = _to_api_format(finished)

    predictor.elo_model.process_historical(api_format_matches)

    # Persistir ratings actualizados
    updated_ratings = predictor.elo_model.get_all_ratings()
    repository.save_elo_ratings(updated_ratings)

    logger.info(
        "Calibracion ELO completa: %d equipos con rating actualizado.",
        len(updated_ratings),
    )


def _to_api_format(flat_matches: list[dict]) -> list[dict]:
    """Convierte partidos del formato plano del repositorio al formato
    anidado que espera ``EloModel.process_historical``.

    Args:
        flat_matches: Lista de dicts con claves planas (``home_team``,
            ``away_team``, ``home_score``, ``away_score``, ``utc_date``,
            ``status``).

    Returns:
        Lista de dicts con estructura anidada compatible con la API.
    """
    result: list[dict] = []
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


# ---------------------------------------------------------------------------
# Generacion de predicciones
# ---------------------------------------------------------------------------

def generate_predictions(
    repository: MatchRepository,
    predictor: MatchPredictor,
) -> list[MatchPrediction]:
    """Genera predicciones para todos los partidos programados.

    Args:
        repository: Repositorio local de datos.
        predictor: Motor de prediccion combinado.

    Returns:
        Lista de ``MatchPrediction`` con las probabilidades calculadas.
        Puede estar vacia si no hay partidos programados.
    """
    scheduled = repository.get_scheduled()
    all_matches = repository.load_matches()

    if not scheduled:
        logger.info("Sin partidos programados para predecir.")
        return []

    logger.info(
        "Generando predicciones para %d partidos programados...",
        len(scheduled),
    )

    predictions = predictor.predict_all(scheduled, all_matches)

    logger.info("Predicciones generadas: %d.", len(predictions))
    return predictions


# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------

def main_loop(
    api_client: FootballAPIClient,
    repository: MatchRepository,
    predictor: MatchPredictor,
    ui: "ConsoleUI",  # type: ignore[name-defined]
) -> None:
    """Bucle interactivo principal de la aplicacion.

    Si no hay datos locales, ejecuta una descarga automatica antes de
    mostrar el menu.  Luego entra en un ciclo que permite al usuario
    ver predicciones, filtrar por competicion, actualizar datos o salir.

    Args:
        api_client: Cliente de la API.
        repository: Repositorio local.
        predictor: Motor de prediccion.
        ui: Interfaz de consola.
    """
    # --- Auto-descarga si no hay datos ---
    existing = repository.load_matches()
    if not existing:
        print("\nNo se encontraron datos locales. Descargando desde la API...")
        try:
            update_data(api_client, repository, ui)
        except Exception as exc:
            logger.error("Error en descarga inicial: %s", exc)
            print(f"\nError al descargar datos: {exc}")
            print("Puedes reintentar con la opcion [3] del menu.")

    # --- Calibrar modelos ---
    try:
        calibrate_models(repository, predictor)
    except Exception as exc:
        logger.error("Error calibrando modelos: %s", exc)
        print(f"\nAdvertencia: Error calibrando modelos ELO: {exc}")

    # --- Generar predicciones ---
    predictions: list[MatchPrediction] = []
    try:
        predictions = generate_predictions(repository, predictor)
    except Exception as exc:
        logger.error("Error generando predicciones: %s", exc)
        print(f"\nAdvertencia: Error generando predicciones: {exc}")

    # --- Bucle interactivo ---
    while True:
        try:
            ui.clear_screen()
            ui.print_header()
            ui.print_summary(predictions, repository.get_last_update())

            choice = ui.print_main_menu()

            if choice == "1":
                # Ver todas las predicciones con opcion de detalle
                while True:
                    shown = ui.print_predictions(predictions)
                    if not shown:
                        input("\nPresiona Enter para continuar...")
                        break
                    sel = ui.prompt_match_selection(len(shown))
                    if sel is None:
                        break
                    ui.clear_screen()
                    ui.print_header()
                    ui.print_match_detail(shown[sel - 1])
                    input("  Presiona Enter para volver a la lista...")
                    ui.clear_screen()
                    ui.print_header()
                continue  # volver al bucle principal sin pausa extra

            elif choice == "2":
                # Filtrar por competicion con opcion de detalle
                comp = ui.print_competition_menu(COMPETITIONS)
                while True:
                    shown = ui.print_predictions(predictions, comp) if comp else ui.print_predictions(predictions)
                    if not shown:
                        input("\nPresiona Enter para continuar...")
                        break
                    sel = ui.prompt_match_selection(len(shown))
                    if sel is None:
                        break
                    ui.clear_screen()
                    ui.print_header()
                    ui.print_match_detail(shown[sel - 1])
                    input("  Presiona Enter para volver a la lista...")
                    ui.clear_screen()
                    ui.print_header()
                continue  # volver al bucle principal sin pausa extra

            elif choice == "3":
                # Actualizar datos desde la API
                try:
                    update_data(api_client, repository, ui)
                    calibrate_models(repository, predictor)
                    predictions = generate_predictions(repository, predictor)
                except Exception as exc:
                    logger.error("Error actualizando: %s", exc)
                    print(f"\nError al actualizar: {exc}")

            elif choice == "4":
                # Limpiar cache
                try:
                    api_client.cache.cache_dir.mkdir(parents=True, exist_ok=True)
                    for cache_file in api_client.cache.cache_dir.glob("*.json"):
                        cache_file.unlink()
                    print("\nCache limpiado correctamente.")
                    logger.info("Cache limpiado por el usuario.")
                except Exception as exc:
                    logger.error("Error limpiando cache: %s", exc)
                    print(f"\nError limpiando cache: {exc}")

            elif choice == "5":
                print("\nHasta luego!")
                break

            else:
                print(f"\nOpcion no valida: '{choice}'")

            # Pausa antes de volver al menu
            input("\nPresiona Enter para continuar...")

        except KeyboardInterrupt:
            print("\n\nHasta luego!")
            break
        except Exception as exc:
            logger.error("Error inesperado en el bucle principal: %s", exc, exc_info=True)
            print(f"\nError inesperado: {exc}")
            try:
                input("Presiona Enter para continuar...")
            except KeyboardInterrupt:
                print("\n\nHasta luego!")
                break


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    try:
        setup_logging()
        api_client, repository, predictor, ui = initialize()
        main_loop(api_client, repository, predictor, ui)
    except KeyboardInterrupt:
        print("\nSaliendo...")
        sys.exit(0)
    except Exception as e:
        logging.error("Error fatal: %s", e, exc_info=True)
        print(f"\nError fatal: {e}")
        print("Revisa match_score.log para mas detalles.")
        sys.exit(1)

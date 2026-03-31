"""
Cache de respuestas basado en archivos para llamadas a la API.

Almacena respuestas JSON en disco con TTL configurable para evitar
llamadas repetidas a football-data.org y respetar el rate limit
del plan free (10 peticiones/minuto).

Adaptado de: skills/soccer-match-tracker/scripts/football_data.py
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from config import CACHE_DIR, CACHE_TTL

logger = logging.getLogger(__name__)


class ResponseCache:
    """Cache basado en archivos JSON para respuestas de API.

    Cada entrada se guarda como un archivo .json individual dentro del
    directorio de cache. El archivo contiene un timestamp ``cached_at``
    (ISO-8601 UTC) y el campo ``data`` con la respuesta original.

    Attributes:
        cache_dir: Directorio donde se almacenan los archivos de cache.
        ttl: Tiempo de vida en segundos antes de considerar una entrada
             como expirada.
    """

    def __init__(self, cache_dir: Optional[str] = None, ttl: int = CACHE_TTL) -> None:
        """Inicializa el cache.

        Args:
            cache_dir: Ruta al directorio de cache.  Si es ``None`` se usa
                       ``config.CACHE_DIR``.
            ttl: Tiempo de vida en segundos para cada entrada (default:
                 ``config.CACHE_TTL``, 300 s).
        """
        self.cache_dir: Path = Path(cache_dir or CACHE_DIR)
        self.ttl: int = ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    def _cache_path(self, key: str) -> Path:
        """Genera una ruta de archivo segura para la clave dada.

        Reemplaza caracteres problematicos para el sistema de archivos
        (``/``, ``?``, ``&``, ``=``, ``{``, ``}``, ``"``, ``:``, ``'``) por ``_``.

        Args:
            key: Clave identificadora (normalmente endpoint + params).

        Returns:
            ``Path`` absoluta al archivo ``.json`` correspondiente.
        """
        safe_key = (
            key.replace("/", "_")
            .replace("?", "_")
            .replace("&", "_")
            .replace("=", "_")
            .replace("{", "_")
            .replace("}", "_")
            .replace('"', "_")
            .replace(":", "_")
            .replace("'", "_")
        )
        return self.cache_dir / f"{safe_key}.json"

    def _is_expired(self, cached_at: str) -> bool:
        """Determina si una entrada ha expirado segun su timestamp.

        Args:
            cached_at: Timestamp ISO-8601 UTC de cuando se almaceno.

        Returns:
            ``True`` si la edad supera ``self.ttl`` segundos.
        """
        cached_time = datetime.fromisoformat(cached_at)
        age = (datetime.now(timezone.utc) - cached_time).total_seconds()
        return age >= self.ttl

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------

    def get(self, key: str) -> Optional[dict]:
        """Recupera una respuesta cacheada si aun es valida.

        Lee el archivo correspondiente a *key*, verifica que no haya
        expirado segun ``self.ttl`` y devuelve el campo ``data``.

        Args:
            key: Clave identificadora de la entrada.

        Returns:
            El ``dict`` con los datos originales, o ``None`` si no existe,
            esta expirada o hubo un error de lectura.
        """
        path = self._cache_path(key)
        if not path.exists():
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                cached = json.load(f)

            cached_at: str = cached.get("cached_at", "")
            if not cached_at:
                return None

            if self._is_expired(cached_at):
                logger.debug("Cache expirado para %s", key)
                return None

            cached_time = datetime.fromisoformat(cached_at)
            age = (datetime.now(timezone.utc) - cached_time).total_seconds()
            logger.debug("Cache hit para %s (edad: %.0fs)", key, age)
            return cached.get("data")

        except json.JSONDecodeError as exc:
            logger.warning("Error decodificando cache para %s: %s", key, exc)
        except IOError as exc:
            logger.warning("Error de lectura en cache para %s: %s", key, exc)
        except (ValueError, KeyError) as exc:
            logger.warning("Error procesando cache para %s: %s", key, exc)

        return None

    def set(self, key: str, data: Any) -> None:
        """Almacena una respuesta en el cache.

        Escribe un archivo JSON con el timestamp UTC actual y los datos
        proporcionados.

        Args:
            key: Clave identificadora de la entrada.
            data: Datos a cachear (cualquier estructura serializable a JSON).
        """
        path = self._cache_path(key)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "cached_at": datetime.now(timezone.utc).isoformat(),
                        "data": data,
                    },
                    f,
                    ensure_ascii=False,
                )
            logger.debug("Cache guardado para %s", key)
        except IOError as exc:
            logger.warning("Error de escritura en cache para %s: %s", key, exc)

    def clear(self) -> int:
        """Elimina TODOS los archivos de cache.

        Returns:
            Cantidad de archivos eliminados.
        """
        count = 0
        for path in self.cache_dir.glob("*.json"):
            try:
                path.unlink()
                count += 1
            except IOError as exc:
                logger.warning("No se pudo eliminar %s: %s", path.name, exc)
        logger.info("Cache limpiado: %d archivos eliminados", count)
        return count

    def clear_expired(self) -> int:
        """Elimina solo las entradas expiradas del cache.

        Returns:
            Cantidad de archivos expirados eliminados.
        """
        count = 0
        for path in self.cache_dir.glob("*.json"):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                cached_at: str = cached.get("cached_at", "")
                if not cached_at or self._is_expired(cached_at):
                    path.unlink()
                    count += 1
            except json.JSONDecodeError:
                # Archivo corrupto — eliminarlo tambien
                try:
                    path.unlink()
                    count += 1
                except IOError:
                    pass
            except IOError as exc:
                logger.warning(
                    "Error procesando %s para limpieza: %s", path.name, exc
                )
        logger.info("Limpieza de expirados: %d archivos eliminados", count)
        return count

    def get_stats(self) -> dict:
        """Devuelve estadisticas del cache actual.

        Returns:
            Diccionario con:
            - ``total_files``: cantidad de archivos ``.json`` en el cache.
            - ``total_size_kb``: tamano total en kilobytes.
            - ``expired_count``: cantidad de entradas expiradas.
        """
        total_files = 0
        total_size_bytes = 0
        expired_count = 0

        for path in self.cache_dir.glob("*.json"):
            total_files += 1
            try:
                total_size_bytes += path.stat().st_size
                with open(path, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                cached_at: str = cached.get("cached_at", "")
                if not cached_at or self._is_expired(cached_at):
                    expired_count += 1
            except (json.JSONDecodeError, IOError, ValueError):
                # Archivo corrupto cuenta como expirado
                expired_count += 1

        return {
            "total_files": total_files,
            "total_size_kb": round(total_size_bytes / 1024, 2),
            "expired_count": expired_count,
        }

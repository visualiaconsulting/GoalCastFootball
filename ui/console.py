"""
Interfaz interactiva de consola para Match Score Soccer.

Muestra predicciones de partidos de futbol con formato profesional
usando caracteres Unicode de dibujo de caja y colores ANSI opcionales.
Toda la salida se realiza con ``print()`` sin dependencias externas
(no rich, no curses).
"""

from __future__ import annotations

import os
import sys
import platform
from datetime import datetime, timezone
from itertools import groupby
from typing import Optional, TYPE_CHECKING

from config import COMPETITIONS

if TYPE_CHECKING:
    from models.predictor import MatchPrediction

# ---------------------------------------------------------------------------
# Constantes de layout
# ---------------------------------------------------------------------------
BOX_WIDTH: int = 62  # Ancho interior de las cajas (sin bordes)


class ConsoleUI:
    """
    Interfaz de usuario por terminal.

    Detecta automaticamente si la terminal soporta colores ANSI y
    ajusta la salida en consecuencia.  Todos los metodos de impresion
    devuelven ``None``; los metodos de menu devuelven la eleccion del
    usuario.
    """

    # ------------------------------------------------------------------ #
    # Inicializacion
    # ------------------------------------------------------------------ #

    def __init__(self) -> None:
        """Inicializa la UI detectando soporte de color."""
        self.supports_color: bool = self._detect_color_support()

        # Codigos ANSI
        if self.supports_color:
            self.GREEN: str = "\033[92m"
            self.YELLOW: str = "\033[93m"
            self.RED: str = "\033[91m"
            self.CYAN: str = "\033[96m"
            self.BOLD: str = "\033[1m"
            self.DIM: str = "\033[2m"
            self.RESET: str = "\033[0m"
        else:
            self.GREEN = ""
            self.YELLOW = ""
            self.RED = ""
            self.CYAN = ""
            self.BOLD = ""
            self.DIM = ""
            self.RESET = ""

    # ------------------------------------------------------------------ #
    # Deteccion de color
    # ------------------------------------------------------------------ #

    @staticmethod
    def _detect_color_support() -> bool:
        """Devuelve ``True`` si la terminal soporta colores ANSI."""
        # Si no es una tty interactiva, sin color
        if not hasattr(sys.stdout, "isatty") or not sys.stdout.isatty():
            return False
        # Windows: habilitar VT100 si es posible
        if platform.system() == "Windows":
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
                # Habilitar ENABLE_VIRTUAL_TERMINAL_PROCESSING
                kernel32.SetConsoleMode(
                    kernel32.GetStdHandle(-11), 7,
                )
                return True
            except Exception:
                return False
        return True

    # ------------------------------------------------------------------ #
    # Utilidades de formato
    # ------------------------------------------------------------------ #

    @staticmethod
    def format_percentage(value: float) -> str:
        """
        Convierte un float en porcentaje legible.

        Args:
            value: Valor entre 0.0 y 1.0 (ej. 0.423).

        Returns:
            Cadena formateada (ej. ``"42.3%"``).
        """
        return f"{value * 100:.1f}%"

    @staticmethod
    def format_date(utc_date: str) -> str:
        """
        Convierte una fecha ISO-8601 a formato ``DD/MM/YYYY HH:MM UTC``.

        Args:
            utc_date: Cadena ISO (ej. ``"2026-03-30T20:00:00Z"``).

        Returns:
            Fecha formateada o la cadena original si no se puede parsear.
        """
        if not utc_date:
            return "Fecha desconocida"
        for fmt in (
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                dt = datetime.strptime(utc_date.replace("+00:00", "Z"), fmt)
                return dt.strftime("%d/%m/%Y %H:%M") + " UTC"
            except ValueError:
                continue
        return utc_date

    def _color(self, text: str, color: str) -> str:
        """Envuelve *text* en el codigo de color dado."""
        return f"{color}{text}{self.RESET}"

    @staticmethod
    def _pad(text: str, width: int, align: str = "left") -> str:
        """Rellena *text* a *width* caracteres con alineacion."""
        if align == "center":
            return text.center(width)
        if align == "right":
            return text.rjust(width)
        return text.ljust(width)

    # ------------------------------------------------------------------ #
    # Pantalla
    # ------------------------------------------------------------------ #

    def clear_screen(self) -> None:
        """Limpia la pantalla de la terminal."""
        if platform.system() == "Windows":
            os.system("cls")
        else:
            os.system("clear")

    # ------------------------------------------------------------------ #
    # Header
    # ------------------------------------------------------------------ #

    def print_header(self) -> None:
        """Muestra el encabezado principal de la aplicacion."""
        w = BOX_WIDTH
        title = "MATCH SCORE SOCCER - Prediccion de Partidos"
        print()
        print(f"  {self.BOLD}{self.CYAN}" if self.supports_color else "  ", end="")
        print(f"\u2554{'═' * w}\u2557")
        print(f"  \u2551{self._pad(title, w, 'center')}\u2551")
        print(f"  \u255a{'═' * w}\u255d")
        if self.supports_color:
            print(self.RESET, end="")
        print()

    # ------------------------------------------------------------------ #
    # Resumen
    # ------------------------------------------------------------------ #

    def print_summary(
        self,
        predictions: list[MatchPrediction],
        last_update: Optional[str] = None,
    ) -> None:
        """
        Muestra un resumen del estado actual de las predicciones.

        Args:
            predictions: Lista de predicciones disponibles.
            last_update: Timestamp de la ultima actualizacion (ISO u otro).
        """
        count = len(predictions)

        # Recoger competiciones unicas
        comp_codes: set[str] = set()
        for p in predictions:
            comp_codes.add(p.competition)
        comp_names = [
            COMPETITIONS[c][0] if c in COMPETITIONS else c
            for c in sorted(comp_codes)
        ]

        update_str = last_update or "Nunca"

        print(f"  Partidos pendientes: {self.BOLD}{count}{self.RESET}")
        if comp_names:
            names_line = ", ".join(comp_names)
            # Truncar si es muy largo
            if len(names_line) > 55:
                names_line = names_line[:52] + "..."
            print(f"  Competiciones: {names_line}")
        print(f"  Ultima actualizacion: {update_str}")
        print()

    # ------------------------------------------------------------------ #
    # Menu principal
    # ------------------------------------------------------------------ #

    def print_main_menu(self) -> str:
        """
        Muestra el menu principal y devuelve la opcion elegida.

        Returns:
            Cadena con la opcion seleccionada (``"1"``..``"5"``).
        """
        w = BOX_WIDTH
        sep = f"  \u2560{'═' * w}\u2563"
        print(sep)
        print(f"  \u2551  [1] Ver todos los partidos{' ' * (w - 31)}\u2551")
        print(f"  \u2551  [2] Filtrar por competicion{' ' * (w - 32)}\u2551")
        print(f"  \u2551  [3] Actualizar datos de la API{' ' * (w - 35)}\u2551")
        print(f"  \u2551  [4] Limpiar cache{' ' * (w - 22)}\u2551")
        print(f"  \u2551  [5] Salir{' ' * (w - 13)}\u2551")
        print(sep)
        print()

        while True:
            try:
                choice = input("  Selecciona una opcion [1-5]: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return "5"
            if choice in ("1", "2", "3", "4", "5"):
                return choice
            self.print_error("Opcion no valida. Introduce un numero del 1 al 5.")

    # ------------------------------------------------------------------ #
    # Menu de competiciones
    # ------------------------------------------------------------------ #

    def print_competition_menu(
        self,
        competitions: Optional[dict[str, tuple[str, str]]] = None,
    ) -> Optional[str]:
        """
        Muestra la lista de competiciones y devuelve el codigo seleccionado.

        Args:
            competitions: Diccionario ``{codigo: (nombre, pais)}``.
                Si es ``None`` usa ``config.COMPETITIONS``.

        Returns:
            Codigo de competicion (ej. ``"PL"``) o ``None`` para todas.
        """
        comps = competitions if competitions is not None else COMPETITIONS
        entries: list[tuple[int, str, str, str]] = []

        print()
        print(f"  {self.BOLD}Selecciona una competicion:{self.RESET}")
        print()
        print(f"  [0] Todas las competiciones")

        for idx, (code, (name, country)) in enumerate(comps.items(), start=1):
            label = f"  [{idx}] {code:<4} - {name} ({country})"
            print(label)
            entries.append((idx, code, name, country))

        print()

        while True:
            try:
                raw = input("  Selecciona [0-{}]: ".format(len(entries))).strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return None

            if raw == "0":
                return None
            try:
                num = int(raw)
                if 1 <= num <= len(entries):
                    return entries[num - 1][1]
            except ValueError:
                pass
            self.print_error(
                f"Opcion no valida. Introduce un numero del 0 al {len(entries)}.",
            )

    # ------------------------------------------------------------------ #
    # Mostrar predicciones (pantalla principal)
    # ------------------------------------------------------------------ #

    def print_predictions(
        self,
        predictions: list[MatchPrediction],
        competition_filter: Optional[str] = None,
    ) -> list[MatchPrediction]:
        """
        Muestra las predicciones agrupadas por competicion.

        Args:
            predictions: Lista completa de predicciones.
            competition_filter:
                Si se indica, solo muestra partidos de esa competicion.

        Returns:
            Lista ordenada de predicciones tal como fueron mostradas,
            para que el llamador pueda indexarlas por numero (1-based).
        """
        # Filtrar
        if competition_filter:
            filtered = [p for p in predictions if p.competition == competition_filter]
        else:
            filtered = list(predictions)

        if not filtered:
            self.print_no_data_matches()
            return []

        # Agrupar por competicion (mismo orden que la pantalla)
        sorted_preds = sorted(filtered, key=lambda p: p.competition)

        # Contador global para numerar todos los partidos de corrido
        counter = [0]  # lista mutable para pasar por referencia a helper

        for comp_code, group_iter in groupby(sorted_preds, key=lambda p: p.competition):
            group = list(group_iter)
            self._print_competition_block(comp_code, group, counter)

        return sorted_preds

    def _print_competition_block(
        self,
        comp_code: str,
        matches: list[MatchPrediction],
        counter: list[int],
    ) -> None:
        """Imprime un bloque completo para una competicion."""
        w = BOX_WIDTH
        name, country = COMPETITIONS.get(comp_code, (comp_code, ""))
        header_text = f" {name.upper()} - {country}" if country else f" {name.upper()}"

        # Cabecera de competicion
        print(f"  \u250c{'─' * w}\u2510")
        print(f"  \u2502{self._pad(header_text, w)}\u2502")
        print(f"  \u251c{'─' * w}\u2524")

        for i, pred in enumerate(matches):
            counter[0] += 1
            self._print_match_card(pred, w, counter[0])
            if i < len(matches) - 1:
                # Separador ligero entre partidos de la misma competicion
                print(f"  \u2502{'─' * w}\u2502")

        print(f"  \u2514{'─' * w}\u2518")
        print()

    def _print_match_card(self, pred: MatchPrediction, w: int, index: int = 0) -> None:
        """Imprime la tarjeta de un partido dentro de un bloque."""
        # Linea en blanco
        print(f"  \u2502{' ' * w}\u2502")

        # Titulo del partido con numero de indice
        index_tag = f"[{index}] " if index > 0 else ""
        match_title = f"  {index_tag}{pred.home_team} vs {pred.away_team}"
        print(f"  \u2502{self._pad(match_title, w)}\u2502")

        # Fecha
        date_str = f"  Fecha: {self.format_date(pred.match_date)}"
        print(f"  \u2502{self._pad(date_str, w)}\u2502")

        # Espacio
        print(f"  \u2502{' ' * w}\u2502")

        # --- Panel de dos columnas: 1X2 (izq) | Over/Under + BTTS (der) ---
        col_left = 30
        col_right = w - col_left - 1  # -1 para el separador │

        # Encabezados de columna
        l_header = self._pad("  1X2", col_left)
        r_header = self._pad(" OVER/UNDER 2.5", col_right)
        print(f"  \u2502{l_header}\u2502{r_header}\u2502")

        l_sep = self._pad("  " + "─" * 9, col_left)
        r_sep = self._pad(" " + "─" * 13, col_right)
        print(f"  \u2502{l_sep}\u2502{r_sep}\u2502")

        # Determinar colores para 1X2
        probs = {
            "home": pred.home_win,
            "draw": pred.draw,
            "away": pred.away_win,
        }
        fav = max(probs, key=probs.get)  # type: ignore[arg-type]

        home_pct = self.format_percentage(pred.home_win)
        draw_pct = self.format_percentage(pred.draw)
        away_pct = self.format_percentage(pred.away_win)
        over_pct = self.format_percentage(pred.over_25)
        under_pct = self.format_percentage(pred.under_25)

        # Truncar nombres largos para que quepan en la columna
        def _trunc(name: str, maxlen: int) -> str:
            return name[:maxlen] if len(name) > maxlen else name

        home_name = _trunc(pred.home_team, 12)
        away_name = _trunc(pred.away_team, 12)

        # Pre-formatear cadenas internas para evitar f-strings anidados
        home_inner = "{:<12} {:>6}".format(home_name, home_pct)
        draw_inner = "{:<12} {:>6}".format("Empate", draw_pct)
        away_inner = "{:<12} {:>6}".format(away_name, away_pct)

        # Fila 1: home win | Over
        l1_raw = "  {:<12} {:>6}  [1]".format(home_name, home_pct)
        if fav == "home":
            l1_colored = "  " + self._color(home_inner, self.GREEN) + "  [1]"
        else:
            l1_colored = l1_raw
        # Pad manually for colored strings (ANSI codes don't take visual width)
        l1_visual_len = len(l1_raw)
        l1_pad = " " * max(0, col_left - l1_visual_len)
        r1 = self._pad(f" Over  {over_pct:>6}", col_right)
        print(f"  \u2502{l1_colored}{l1_pad}\u2502{r1}\u2502")

        # Fila 2: draw | Under
        l2_raw = "  {:<12} {:>6}  [X]".format("Empate", draw_pct)
        l2_colored = "  " + self._color(draw_inner, self.YELLOW) + "  [X]"
        l2_visual_len = len(l2_raw)
        l2_pad = " " * max(0, col_left - l2_visual_len)
        r2 = self._pad(f" Under {under_pct:>6}", col_right)
        print(f"  \u2502{l2_colored}{l2_pad}\u2502{r2}\u2502")

        # Fila 3: away win | (espacio)
        l3_raw = "  {:<12} {:>6}  [2]".format(away_name, away_pct)
        if fav == "away":
            l3_colored = "  " + self._color(away_inner, self.GREEN) + "  [2]"
        else:
            l3_colored = l3_raw
        l3_visual_len = len(l3_raw)
        l3_pad = " " * max(0, col_left - l3_visual_len)
        r3 = self._pad("", col_right)
        print(f"  \u2502{l3_colored}{l3_pad}\u2502{r3}\u2502")

        # Fila 4: espacio | BTTS header
        l4 = " " * col_left
        r4 = self._pad(" BTTS", col_right)
        print(f"  \u2502{l4}\u2502{r4}\u2502")

        # Fila 5: ELO local | BTTS separador
        elo_home = f"  ELO: {home_name:<12} {pred.home_elo:>6.0f}"
        l5 = self._pad(elo_home, col_left)
        r5 = self._pad(" " + "─" * 13, col_right)
        print(f"  \u2502{l5}\u2502{r5}\u2502")

        # Fila 6: ELO visitante | BTTS valores
        elo_away = f"  ELO: {away_name:<12} {pred.away_elo:>6.0f}"
        l6 = self._pad(elo_away, col_left)
        btts_yes_pct = self.format_percentage(pred.btts_yes)
        btts_no_pct = self.format_percentage(pred.btts_no)
        r6 = self._pad(f" Si {btts_yes_pct:>6}   No {btts_no_pct:>6}", col_right)
        print(f"  \u2502{l6}\u2502{r6}\u2502")

        # Fila 7: espacio | espacio
        print(f"  \u2502{' ' * col_left}\u2502{' ' * col_right}\u2502")

        # Fila 8: Pronostico | Confianza
        pred_team = self._prediction_label(pred)
        l8_raw = f"  PRONOSTICO: {pred_team}"
        l8 = self._pad(l8_raw, col_left)
        conf_str = f" CONFIANZA: {pred.confidence:.0f}%"
        r8 = self._pad(conf_str, col_right)
        print(f"  \u2502{l8}\u2502{r8}\u2502")

        # Espacio
        print(f"  \u2502{' ' * w}\u2502")

        # Marcadores mas probables
        if pred.top_scores:
            scores_parts = [
                f"{h}-{a} ({self.format_percentage(p)})"
                for h, a, p in pred.top_scores[:5]
            ]
            scores_line = " | ".join(scores_parts)
            label = f"  Marcadores mas probables:"
            print(f"  \u2502{self._pad(label, w)}\u2502")
            print(f"  \u2502{self._pad('  ' + scores_line, w)}\u2502")

        # Advertencia de datos insuficientes
        if pred.insufficient_data:
            warn = f"  {self._color('* Datos insuficientes - prediccion aproximada', self.DIM)}"
            warn_raw = "  * Datos insuficientes - prediccion aproximada"
            pad = " " * max(0, w - len(warn_raw))
            print(f"  \u2502{warn}{pad}\u2502")

        # Linea en blanco final
        print(f"  \u2502{' ' * w}\u2502")

    def _prediction_label(self, pred: MatchPrediction) -> str:
        """Devuelve la etiqueta del pronostico (nombre del equipo o Empate)."""
        if pred.prediction == "HOME":
            return pred.home_team
        if pred.prediction == "AWAY":
            return pred.away_team
        return "Empate"

    # ------------------------------------------------------------------ #
    # Selector de partido por numero
    # ------------------------------------------------------------------ #

    def prompt_match_selection(self, total: int) -> Optional[int]:
        """
        Solicita al usuario el numero de un partido para ver su detalle.

        Args:
            total: Cantidad total de partidos listados (indices 1..total).

        Returns:
            Entero 1-based con el partido elegido, o ``None`` si el
            usuario presiona Enter sin escribir nada (volver al menu).
        """
        if total == 0:
            return None
        print()
        try:
            raw = input(
                f"  Ver detalle (numero 1-{total}) o [Enter] para volver: "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None

        if not raw:
            return None

        try:
            num = int(raw)
            if 1 <= num <= total:
                return num
            self.print_error(f"Numero fuera de rango. Introduce un valor entre 1 y {total}.")
        except ValueError:
            self.print_error("Entrada no valida. Introduce un numero entero.")

        return None

    # ------------------------------------------------------------------ #
    # Detalle de un partido
    # ------------------------------------------------------------------ #

    def print_match_detail(self, prediction: MatchPrediction) -> None:
        """
        Muestra una vista detallada de un partido con desglose por modelo.

        Args:
            prediction: Prediccion completa del partido.
        """
        w = BOX_WIDTH
        p = prediction

        print()
        print(f"  {self.BOLD}DETALLE DEL PARTIDO{self.RESET}")
        print(f"  {'═' * w}")
        print()
        print(f"  {p.home_team} vs {p.away_team}")

        comp_name, comp_country = COMPETITIONS.get(
            p.competition, (p.competition, ""),
        )
        print(f"  {comp_name} ({comp_country})")
        print(f"  Fecha: {self.format_date(p.match_date)}")
        print()

        # --- 1X2 Combinado ---
        print(f"  {self.BOLD}PROBABILIDADES 1X2 (Combinado){self.RESET}")
        print(f"  {'─' * 40}")
        print(f"  {p.home_team:<20} {self.format_percentage(p.home_win):>7}  [1]")
        print(f"  {'Empate':<20} {self.format_percentage(p.draw):>7}  [X]")
        print(f"  {p.away_team:<20} {self.format_percentage(p.away_win):>7}  [2]")
        print()

        # --- Desglose Poisson vs ELO ---
        print(f"  {self.BOLD}DESGLOSE POR MODELO{self.RESET}")
        print(f"  {'─' * 50}")
        print(f"  {'':20} {'Poisson':>10} {'ELO':>10} {'Combinado':>10}")
        print(f"  {'─' * 50}")
        print(
            f"  {p.home_team[:20]:<20} "
            f"{self.format_percentage(p.poisson_home_win):>10} "
            f"{self.format_percentage(p.elo_home_win):>10} "
            f"{self.format_percentage(p.home_win):>10}",
        )
        print(
            f"  {'Empate':<20} "
            f"{self.format_percentage(p.poisson_draw):>10} "
            f"{self.format_percentage(p.elo_draw):>10} "
            f"{self.format_percentage(p.draw):>10}",
        )
        print(
            f"  {p.away_team[:20]:<20} "
            f"{self.format_percentage(p.poisson_away_win):>10} "
            f"{self.format_percentage(p.elo_away_win):>10} "
            f"{self.format_percentage(p.away_win):>10}",
        )
        print()

        # --- ELO Ratings ---
        print(f"  {self.BOLD}RATINGS ELO{self.RESET}")
        print(f"  {'─' * 30}")
        print(f"  {p.home_team:<20} {p.home_elo:>7.0f}")
        print(f"  {p.away_team:<20} {p.away_elo:>7.0f}")
        print(f"  {'Diferencia':<20} {abs(p.home_elo - p.away_elo):>7.0f}")
        print()

        # --- Goles esperados ---
        print(f"  {self.BOLD}GOLES ESPERADOS (Poisson){self.RESET}")
        print(f"  {'─' * 30}")
        print(f"  {p.home_team:<20} {p.expected_home_goals:>5.2f}")
        print(f"  {p.away_team:<20} {p.expected_away_goals:>5.2f}")
        print(f"  {'Total':<20} {p.expected_home_goals + p.expected_away_goals:>5.2f}")
        print()

        # --- Over/Under ---
        print(f"  {self.BOLD}OVER/UNDER 2.5{self.RESET}")
        print(f"  {'─' * 30}")
        print(f"  {'Over 2.5':<20} {self.format_percentage(p.over_25):>7}")
        print(f"  {'Under 2.5':<20} {self.format_percentage(p.under_25):>7}")
        print()

        # --- BTTS ---
        print(f"  {self.BOLD}AMBOS MARCAN (BTTS){self.RESET}")
        print(f"  {'─' * 30}")
        print(f"  {'Si':<20} {self.format_percentage(p.btts_yes):>7}")
        print(f"  {'No':<20} {self.format_percentage(p.btts_no):>7}")
        print()

        # --- Marcadores mas probables ---
        if p.top_scores:
            print(f"  {self.BOLD}TOP MARCADORES EXACTOS{self.RESET}")
            print(f"  {'─' * 30}")
            for rank, (h, a, prob) in enumerate(p.top_scores[:10], start=1):
                bar_len = int(prob * 200)  # Escala visual
                bar = "█" * min(bar_len, 20)
                print(f"  {rank:>2}. {h}-{a}  {self.format_percentage(prob):>7}  {bar}")
            print()

        # --- Pronostico y Confianza ---
        pred_label = self._prediction_label(p)
        print(f"  {self.BOLD}PRONOSTICO: {pred_label}{self.RESET}")
        print(f"  CONFIANZA: {p.confidence:.0f}%")

        if p.insufficient_data:
            print()
            print(
                f"  {self._color('AVISO: Datos insuficientes. La prediccion puede ser poco fiable.', self.RED)}"
            )

        print()
        print(f"  {'═' * w}")
        print()

    # ------------------------------------------------------------------ #
    # Mensajes de estado
    # ------------------------------------------------------------------ #

    def print_updating(self) -> None:
        """Muestra un mensaje de actualizacion en progreso."""
        print()
        print(f"  {self.CYAN}Actualizando datos desde la API...{self.RESET}", end="", flush=True)

    def print_updating_progress(self, current: int, total: int) -> None:
        """
        Muestra progreso de actualizacion.

        Args:
            current: Numero de competicion actual.
            total: Total de competiciones a procesar.
        """
        dots = "." * (current % 4)
        print(f"\r  Actualizando datos desde la API{dots:<4} [{current}/{total}]", end="", flush=True)

    def print_update_complete(self, new_count: int, total_count: int) -> None:
        """
        Muestra mensaje de actualizacion completada.

        Args:
            new_count: Cantidad de partidos nuevos encontrados.
            total_count: Total de partidos en el repositorio.
        """
        print()
        print(
            f"  {self.GREEN}Datos actualizados.{self.RESET} "
            f"{new_count} nuevos partidos. Total: {total_count}",
        )
        print()

    def print_cache_cleared(self) -> None:
        """Muestra confirmacion de cache limpiado."""
        print()
        print(f"  {self.GREEN}Cache limpiado correctamente.{self.RESET}")
        print()

    def print_error(self, message: str) -> None:
        """
        Muestra un mensaje de error formateado.

        Args:
            message: Texto del error.
        """
        print(f"  {self.RED}[ERROR]{self.RESET} {message}")

    def print_no_data(self) -> None:
        """Muestra mensaje cuando no hay datos disponibles."""
        print()
        print(f"  {self.YELLOW}No hay datos disponibles.{self.RESET}")
        print("  Usa la opcion [3] para descargar datos de la API.")
        print()

    def print_no_data_matches(self) -> None:
        """Muestra mensaje cuando no hay partidos pendientes."""
        print()
        print(f"  {self.YELLOW}No hay partidos pendientes.{self.RESET}")
        print()

    def print_goodbye(self) -> None:
        """Muestra mensaje de despedida."""
        print()
        print(f"  {self.CYAN}Hasta luego!{self.RESET}")
        print()

    # ------------------------------------------------------------------ #
    # Prompt de pausa
    # ------------------------------------------------------------------ #

    def wait_for_key(self) -> None:
        """Espera a que el usuario presione Enter para continuar."""
        try:
            input("  Presiona Enter para continuar...")
        except (EOFError, KeyboardInterrupt):
            pass

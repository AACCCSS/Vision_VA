"""Registro de detecciones en CSV y libro Excel."""

import csv
import threading
import time
from datetime import datetime

from openpyxl import Workbook, load_workbook

import config


HEADERS = (
    "timestamp",
    "source",
    "persons_detected",
    "helmets_detected",
    "persons_with_helmet",
    "persons_without_helmet",
)


class LogControl:
    """Registra muestras live por intervalo y fotos una sola vez por llamada."""

    def __init__(
        self,
        docs_dir=None,
        interval_seconds=None,
    ):
        self.docs_dir = docs_dir or config.DOCS_DIR
        self.interval_seconds = (
            config.LOG_INTERVAL_SECONDS
            if interval_seconds is None else max(0.0, interval_seconds)
        )
        self.csv_path = self.docs_dir / "helmet_detection_log.csv"
        self.xlsx_path = self.docs_dir / "helmet_detection_log.xlsx"
        self._lock = threading.Lock()
        self._last_live_log = {}
        self._ensure_files()

    def _ensure_files(self):
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        if not self.csv_path.exists() or self.csv_path.stat().st_size == 0:
            with self.csv_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
                csv.writer(csv_file).writerow(HEADERS)

        if not self.xlsx_path.exists():
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Detecciones"
            sheet.append(HEADERS)
            workbook.save(self.xlsx_path)
            workbook.close()

    def record(self, source, result, live=False):
        """Guarda un agregado sin identidad; retorna aviso si Excel está bloqueado."""
        if result.people_with_helmet is None:
            return "Registro omitido: los pesos deben incluir clases persona y casco."

        now_monotonic = time.monotonic()
        with self._lock:
            if live:
                last = self._last_live_log.get(source, 0.0)
                if now_monotonic - last < self.interval_seconds:
                    return None
                self._last_live_log[source] = now_monotonic

            row = (
                datetime.now().astimezone().isoformat(timespec="seconds"),
                source,
                result.person_count,
                result.helmet_count,
                result.people_with_helmet,
                result.people_without_helmet,
            )

            with self.csv_path.open("a", newline="", encoding="utf-8") as csv_file:
                csv.writer(csv_file).writerow(row)

            try:
                workbook = load_workbook(self.xlsx_path)
                sheet = workbook["Detecciones"]
                sheet.append(row)
                workbook.save(self.xlsx_path)
                workbook.close()
            except (PermissionError, OSError) as error:
                return "CSV actualizado; Excel no se pudo guardar: {}".format(error)
            except Exception as error:
                return "CSV actualizado; error al actualizar Excel: {}".format(error)

        return None
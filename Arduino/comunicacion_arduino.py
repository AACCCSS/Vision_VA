"""Comunicación serial con Arduino, independiente de la interfaz gráfica."""

import os
import queue
import threading
from typing import Dict, Optional, Tuple

import serial


ArduinoStatus = Tuple[str, str]
COUNT_KEYS = ("P", "C", "L", "H", "U")


class ArduinoCommunicator:
    """Envía el último conjunto de conteos en un hilo serial propio."""

    def __init__(
        self,
        port: Optional[str] = None,
        baudrate: int = 9600,
        interval: float = 1.0,
        timeout: float = 1.0,
    ):
        self.port = port or os.getenv("ARDUINO_PORT", "COM9")
        self.baudrate = baudrate
        self.interval = max(0.05, interval)
        self.timeout = timeout

        self._counts = {key: 0 for key in COUNT_KEYS}
        self._counts_lock = threading.Lock()
        self._statuses = queue.Queue()
        self._stop_event = threading.Event()
        self._thread = None

    @staticmethod
    def encode_counts(counts: Dict[str, int]) -> str:
        """Codifica QPxCxLxHxUxQ; P es bandera 0/1 de persona sin casco."""
        values = [max(0, int(counts.get(key, 0))) for key in COUNT_KEYS]
        return "Q{}x{}x{}x{}x{}xQ".format(*values)

    def start(self) -> None:
        """Inicia la conexión y el envío en segundo plano."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._publish_status(("connecting", "Conectando a {}...".format(self.port)))
        self._thread = threading.Thread(
            target=self._run,
            name="arduino-serial",
            daemon=True,
        )
        self._thread.start()

    def update_counts(self, counts: Dict[str, int]) -> None:
        """Guarda los conteos recientes para el siguiente envío."""
        normalized = {
            key: max(0, int(counts.get(key, 0)))
            for key in COUNT_KEYS
        }
        with self._counts_lock:
            self._counts = normalized

    def get_latest_status(self) -> Optional[ArduinoStatus]:
        """Entrega el estado más reciente o None sin bloquear."""
        status = None
        while True:
            try:
                status = self._statuses.get_nowait()
            except queue.Empty:
                return status

    def stop(self, join_timeout: float = 2.0) -> None:
        """Solicita detener el envío y cerrar el puerto."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=join_timeout)
        self._publish_status(("stopped", "Comunicación serial detenida."))

    def _publish_status(self, status: ArduinoStatus) -> None:
        self._statuses.put(status)

    def _run(self) -> None:
        connection = None
        try:
            connection = serial.Serial(
                self.port,
                self.baudrate,
                timeout=self.timeout,
                write_timeout=self.timeout,
            )
            self._publish_status(("connected", "Arduino conectado en {}.".format(self.port)))

            while not self._stop_event.is_set():
                with self._counts_lock:
                    counts = dict(self._counts)
                message = self.encode_counts(counts)
                connection.write(message.encode("utf-8"))
                self._stop_event.wait(self.interval)

        except serial.SerialException as error:
            if not self._stop_event.is_set():
                self._publish_status(("error", "Error serial en {}: {}".format(self.port, error)))
        except Exception as error:
            if not self._stop_event.is_set():
                self._publish_status(("error", "Fallo de comunicación: {}".format(error)))
        finally:
            if connection is not None and connection.is_open:
                connection.close()
            if not self._stop_event.is_set():
                self._publish_status(("stopped", "Comunicación serial cerrada."))

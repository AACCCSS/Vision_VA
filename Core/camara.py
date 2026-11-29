"""Control independiente de captura de cámara con OpenCV."""

import os
import queue
import threading
import time
from typing import Optional, Tuple

import cv2


CameraStatus = Tuple[str, str]


class CameraController:
    """Captura en segundo plano y expone frames/estados mediante colas."""

    def __init__(
        self,
        device_index: int = 0,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
        backend: Optional[int] = None,
        max_retries: int = 10,
        retry_delay: float = 0.5,
    ):
        self.device_index = device_index
        self.width = width
        self.height = height
        self.fps = fps
        self.backend = cv2.CAP_DSHOW if backend is None and os.name == "nt" else backend
        self.max_retries = max(1, max_retries)
        self.retry_delay = max(0.0, retry_delay)

        self._frames = queue.Queue(maxsize=1)
        self._statuses = queue.Queue()
        self._stop_event = threading.Event()
        self._ready_event = threading.Event()
        self._thread = None

    @property
    def is_ready(self) -> bool:
        return self._ready_event.is_set()

    def start(self) -> None:
        """Inicia el hilo de captura; es seguro llamar varias veces."""
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._ready_event.clear()
        self._publish_status(("starting", "Iniciando cámara..."))
        self._thread = threading.Thread(
            target=self._capture_loop,
            name="camera-capture",
            daemon=True,
        )
        self._thread.start()

    def get_latest_frame(self):
        """Entrega el frame más reciente o None sin bloquear."""
        frame = None
        while True:
            try:
                frame = self._frames.get_nowait()
            except queue.Empty:
                return frame

    def get_latest_status(self) -> Optional[CameraStatus]:
        """Entrega el estado más reciente o None sin bloquear."""
        status = None
        while True:
            try:
                status = self._statuses.get_nowait()
            except queue.Empty:
                return status

    def stop(self, join_timeout: float = 2.0) -> None:
        """Detiene la captura y libera el dispositivo."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=join_timeout)
        self._ready_event.clear()
        self._publish_status(("stopped", "Cámara detenida."))

    def _create_capture(self):
        if self.backend is None:
            return cv2.VideoCapture(self.device_index)
        return cv2.VideoCapture(self.device_index, self.backend)

    def _publish_status(self, status: CameraStatus) -> None:
        self._statuses.put(status)

    def _publish_frame(self, frame) -> None:
        try:
            self._frames.put_nowait(frame)
        except queue.Full:
            try:
                self._frames.get_nowait()
            except queue.Empty:
                pass
            self._frames.put_nowait(frame)

    def _capture_loop(self) -> None:
        last_error = "No se pudo abrir la cámara."

        for attempt in range(self.max_retries):
            if self._stop_event.is_set():
                break

            capture = None
            try:
                capture = self._create_capture()
                if not capture.isOpened():
                    last_error = "La cámara no se pudo abrir."
                else:
                    capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                    capture.set(cv2.CAP_PROP_FPS, self.fps)
                    failed_reads = 0

                    while not self._stop_event.is_set():
                        ok, frame = capture.read()
                        if not ok or frame is None:
                            failed_reads += 1
                            if failed_reads >= 5:
                                last_error = "La cámara dejó de entregar frames."
                                break
                            continue

                        failed_reads = 0
                        if not self._ready_event.is_set():
                            self._ready_event.set()
                            self._publish_status(("ready", "Cámara lista"))
                        self._publish_frame(frame)

            except Exception as error:
                last_error = "Error de cámara: {}".format(error)
            finally:
                if capture is not None:
                    capture.release()
                self._ready_event.clear()

            if self._stop_event.is_set():
                break

            if attempt + 1 < self.max_retries:
                self._publish_status((
                    "retrying",
                    "{} Reintentando ({}/{}).".format(
                        last_error,
                        attempt + 2,
                        self.max_retries,
                    ),
                ))
                self._stop_event.wait(self.retry_delay)

        if not self._stop_event.is_set():
            self._publish_status(("error", last_error))


def main() -> None:
    """Prueba de cámara opcional sin GUI ni YOLO."""
    camera = CameraController()
    camera.start()

    try:
        while True:
            status = camera.get_latest_status()
            if status:
                print(status[1])
                if status[0] == "error":
                    break

            frame = camera.get_latest_frame()
            if frame is not None:
                cv2.imshow("Prueba de cámara", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
            time.sleep(0.01)
    finally:
        camera.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
"""Lector de archivos de video independiente de la interfaz."""

from pathlib import Path

import cv2


class VideoFileSource:
    def __init__(self):
        self._capture = None

    @property
    def is_open(self):
        return self._capture is not None and self._capture.isOpened()

    def open(self, path):
        self.close()
        capture = cv2.VideoCapture(str(Path(path)))
        if not capture.isOpened():
            capture.release()
            raise OSError("No se pudo abrir el archivo de video.")
        self._capture = capture

    def read(self):
        if not self.is_open:
            return False, None
        return self._capture.read()

    def close(self):
        if self._capture is not None:
            self._capture.release()
            self._capture = None
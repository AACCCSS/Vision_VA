"""Interfaz 2: selección y evaluación de fotografías."""

import os
import tkinter as tk
from tkinter import filedialog

import cv2

from Interfaces.base_interface import DetectionWindow
from Interfaces.arduino_status import ArduinoStatus


class PhotoInterface(DetectionWindow):
    def __init__(self, title="V.A — Fotos de galería", source="foto"):
        super().__init__(title, ergonomics_enabled=source != "foto_aprendizaje")
        self.arduino = ArduinoStatus(self.arduino_controls, self.root)
        self.source = source
        self.image_path = None
        self.image_frame = None
        self._selection_logged = False

        tk.Button(
            self.controls,
            text="Seleccionar foto",
            command=self.select_photo,
        ).pack(fill=tk.X, pady=4)
        tk.Button(
            self.controls,
            text="Reconocer",
            command=self.recognize,
        ).pack(fill=tk.X, pady=4)

    def select_photo(self):
        path = filedialog.askopenfilename(
            title="Selecciona una imagen",
            filetypes=[
                ("Imágenes", "*.jpg *.jpeg *.png *.bmp *.webp"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not path:
            return

        frame = cv2.imread(path)
        if frame is None:
            self.set_status("No se pudo abrir la imagen seleccionada.", "#ff5555")
            return

        self.image_path = path
        self.image_frame = frame
        self._protocol_captured = False
        self._pose_cache = []
        self._box_cache = None
        self._last_aux_time = 0.0
        self.set_source(os.path.basename(path))
        self._selection_logged = False
        self.last_result = None
        self.show_frame(frame)
        self.set_status("Foto cargada. Presiona Reconocer.", "#55dd77")

    def recognize(self):
        if self.image_frame is None:
            self.set_status("Selecciona una foto primero.", "#ffb347")
            return

        result = self.process_frame(
            self.image_frame.copy(),
            self.source,
            live=False,
            write_log=not self._selection_logged,
        )
        if result is not None:
            self._selection_logged = True
            self.after_recognition(result)

    def after_recognition(self, result):
        """Punto de extensión para retroalimentación manual."""

        self.arduino.update_result(result)

    def close(self):
        if not self.running:
            return
        self.running = False
        self.arduino.close()
        self.shutdown_services()
        self.root.destroy()


def run():
    PhotoInterface().run()

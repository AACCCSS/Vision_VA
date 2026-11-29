"""Interfaz 1: cámara en vivo, detección y envío de conteos al Arduino."""

import tkinter as tk

from Core.camara import CameraController
import config
from Interfaces.base_interface import DetectionWindow
from Interfaces.arduino_status import ArduinoStatus


class CameraInterface(DetectionWindow):
    def __init__(self):
        super().__init__("V.A — Cámara en vivo")
        self.add_live_overlay_controls()
        self.add_live_activity_log()
        self.camera = CameraController(
            device_index=config.CAMERA_INDEX,
            width=config.CAMERA_WIDTH,
            height=config.CAMERA_HEIGHT,
        )
        self.arduino = ArduinoStatus(self.arduino_controls, self.root)

        self.camera_label = tk.Label(
            self.controls,
            text="Cámara: iniciando",
            bg="#1a1a2e",
            fg="#aaaaaa",
        )
        self.camera_label.pack(fill=tk.X, pady=4)
        self.set_source("Cámara en vivo — {}".format(config.CAMERA_INDEX))
        self.camera.start()
        self.root.after(50, self._update)

    def _update(self):
        if not self.running:
            return

        status = self.camera.get_latest_status()
        if status:
            state, message = status
            color = "#55dd77" if state == "ready" else "#ff5555" if state == "error" else "#aaaaaa"
            self.camera_label.config(text=message, fg=color)

        if self.detector_error:
            self.model_ready()

        if self.camera.is_ready and self.detector is not None:
            frame = self.camera.get_latest_frame()
            if frame is not None:
                result = self.process_frame(
                    frame, "camara", live=True, activity_logging=True
                )
                if result is not None and result.people_with_helmet is not None:
                    self.arduino.update_result(result)

        self.root.after(30, self._update)

    def close(self):
        if not self.running:
            return
        self.running = False
        self.camera.stop()
        self.arduino.close()
        self.shutdown_services()
        self.root.destroy()


def run():
    CameraInterface().run()

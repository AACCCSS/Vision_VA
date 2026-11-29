"""Interfaz 3: reproducción y detección de videos de galería."""

import os
import tkinter as tk
from tkinter import filedialog

from Core.video_source import VideoFileSource
from Interfaces.base_interface import DetectionWindow
from Interfaces.arduino_status import ArduinoStatus


class VideoInterface(DetectionWindow):
    def __init__(self):
        super().__init__("V.A — Videos de galería")
        self.add_live_overlay_controls()
        self.add_live_activity_log()
        self.arduino = ArduinoStatus(self.arduino_controls, self.root)
        self.video = VideoFileSource()
        self.video_path = None
        self.playing = False

        tk.Button(
            self.controls,
            text="Seleccionar video",
            command=self.select_video,
        ).pack(fill=tk.X, pady=4)
        self.play_button = tk.Button(
            self.controls,
            text="Reproducir",
            command=self.toggle_play,
            state=tk.DISABLED,
        )
        self.play_button.pack(fill=tk.X, pady=4)
        tk.Button(
            self.controls,
            text="Detener",
            command=self.stop_video,
        ).pack(fill=tk.X, pady=4)

    def select_video(self):
        path = filedialog.askopenfilename(
            title="Selecciona un video",
            filetypes=[
                ("Videos", "*.mp4 *.avi *.mov *.mkv *.wmv"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not path:
            return
        try:
            self.video.open(path)
        except OSError as error:
            self.set_status(str(error), "#ff5555")
            return
        self.video_path = path
        self.playing = False
        self._protocol_captured = False
        self._pose_cache = []
        self._box_cache = None
        self._last_aux_time = 0.0
        self.set_source(os.path.basename(path))
        self.play_button.config(text="Reproducir", state=tk.NORMAL)
        self.set_status("Video listo: {}".format(os.path.basename(path)), "#55dd77")

    def toggle_play(self):
        if not self.video.is_open:
            self.set_status("Selecciona un video primero.", "#ffb347")
            return
        self.playing = not self.playing
        self.play_button.config(text="Pausar" if self.playing else "Reproducir")
        if self.playing:
            self.root.after(1, self._update_video)

    def _update_video(self):
        if not self.running or not self.playing:
            return
        if not self.model_ready():
            self.root.after(100, self._update_video)
            return

        ok, frame = self.video.read()
        if not ok:
            self.playing = False
            self.play_button.config(text="Reproducir")
            self.set_status("Fin del video.", "#55dd77")
            return

        result = self.process_frame(
            frame, "video", live=True, activity_logging=True
        )
        self.arduino.update_result(result)
        self.root.after(30, self._update_video)

    def stop_video(self):
        self.playing = False
        self.play_button.config(text="Reproducir")
        self.video.close()
        self.video_path = None
        self.set_status("Video detenido.", "#aaaaaa")

    def close(self):
        if not self.running:
            return
        self.running = False
        self.video.close()
        self.arduino.close()
        self.shutdown_services()
        self.root.destroy()


def run():
    VideoInterface().run()

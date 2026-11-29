"""Conexión Arduino reutilizable desde las interfaces gráficas."""

import tkinter as tk

from Arduino.comunicacion_arduino import ArduinoCommunicator
import config


class ArduinoStatus:
    """Muestra el estado serial y publica los últimos conteos YOLO."""

    def __init__(self, controls, root):
        self.root = root
        self.closed = False
        self.communicator = ArduinoCommunicator(
            port=config.ARDUINO_PORT,
            baudrate=config.ARDUINO_BAUDRATE,
        )
        self.port_var = tk.StringVar(master=root, value=config.ARDUINO_PORT)
        self.port_entry = tk.Entry(controls, textvariable=self.port_var)
        self.port_entry.pack(fill=tk.X, pady=(0, 6))
        tk.Button(
            controls,
            text="Conectar puerto",
            command=self.connect_port,
        ).pack(fill=tk.X, pady=(0, 8))
        self.label = tk.Label(
            controls,
            text="Arduino: desconectado",
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=250,
            bg="#1f2937",
            fg="#aaaaaa",
        )
        self.label.pack(fill=tk.X)
        self.communicator.start()
        self.root.after(100, self._poll_status)

    def connect_port(self):
        """Reinicia el enlace serial usando el puerto escrito en el dashboard."""
        port = self.port_var.get().strip()
        if not port:
            self.label.config(text="Escribe un puerto serial, por ejemplo COM3.", fg="#ffb347")
            return
        self.communicator.stop()
        config.ARDUINO_PORT = port
        self.communicator = ArduinoCommunicator(
            port=port,
            baudrate=config.ARDUINO_BAUDRATE,
        )
        self.communicator.start()

    def update_result(self, result):
        """Publica P=1 si hay alguien sin casco y H como total de cascos."""
        if result is None or result.people_with_helmet is None:
            return False
        self.communicator.update_counts({
            "P": int(result.people_without_helmet > 0),
            "H": result.helmet_count,
        })
        return True

    def _poll_status(self):
        if self.closed:
            return
        status = self.communicator.get_latest_status()
        if status:
            state, message = status
            color = (
                "#55dd77" if state == "connected"
                else "#ff5555" if state == "error"
                else "#aaaaaa"
            )
            self.label.config(text=message, fg=color)
        self.root.after(250, self._poll_status)

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.communicator.stop()

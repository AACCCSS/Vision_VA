"""Widgets visuales reutilizables para conteos PPE en el dashboard."""

import tkinter as tk


COLOR_SLOTS = (
    ("rojo", "#ef4444"),
    ("amarillo", "#eab308"),
    ("blanco", "#f8fafc"),
    ("azul", "#3b82f6"),
    ("verde", "#22c55e"),
)


class ColorCountWidget(tk.LabelFrame):
    """Total y conteo por color en tarjetas pequeñas como el diseño proporcionado."""

    def __init__(self, parent, title):
        super().__init__(parent, text=title, bg="#1f2937", fg="#d1d5db", padx=5, pady=4)
        self.total = tk.Label(self, text="0", bg="#1f2937", fg="white",
                              font=("Arial", 14, "bold"), width=4)
        self.total.grid(row=0, column=1, sticky="e", padx=(2, 0), pady=2)
        self.cells = {}
        for index, (color, swatch) in enumerate(COLOR_SLOTS):
            row, column = 1 + index // 2, index % 2
            background = swatch if color != "blanco" else "#f8fafc"
            foreground = "#111827" if color in ("blanco", "amarillo", "verde") else "white"
            label = tk.Label(
                self, text="{}: 0".format(color.capitalize()),
                bg=background, fg=foreground, relief=tk.SOLID,
                bd=1, padx=3, pady=2, anchor=tk.CENTER,
            )
            label.grid(row=row, column=column, sticky="ew", padx=2, pady=2)
            self.cells[color] = label
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

    def update_counts(self, detections, available=True):
        if not available:
            self.total.config(text="N/D")
            counts = {}
        else:
            self.total.config(text=str(len(detections)))
            counts = {color: 0 for color, _ in COLOR_SLOTS}
            for detection in detections:
                color = detection.color
                if color in counts:
                    counts[color] += 1
        for color, label in self.cells.items():
            label.config(text="{}: {}".format(color.capitalize(), counts.get(color, "N/D")))

"""Clasificación aproximada del color dominante en cajas detectadas (OpenCV HSV)."""

from typing import Tuple

import cv2


def dominant_color(frame, box: Tuple[int, int, int, int]) -> Tuple[str, float]:
    """Devuelve (color, confianza relativa) en el interior de una caja.

    Es una heurística de color, no un clasificador semántico. Conviene usarla con
    cajas ajustadas a cascos/chalecos y luz neutra; el fondo puede afectar el resultado.
    """
    frame_height, frame_width = frame.shape[:2]
    x1, y1, x2, y2 = (int(value) for value in box)
    x1, x2 = max(0, x1), min(frame_width, x2)
    y1, y2 = max(0, y1), min(frame_height, y2)
    if x2 <= x1 or y2 <= y1:
        return "indeterminado", 0.0

    # Ignorar unos píxeles del borde de detección para reducir el fondo incluido.
    margin_x = int((x2 - x1) * 0.08)
    margin_y = int((y2 - y1) * 0.08)
    crop = frame[y1 + margin_y:y2 - margin_y or y2,
                 x1 + margin_x:x2 - margin_x or x2]
    if crop.size == 0:
        crop = frame[y1:y2, x1:x2]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    hue, saturation, value = cv2.split(hsv)

    low_saturation = saturation < 55
    masks = {
        "blanco": low_saturation & (value >= 175),
        "gris": low_saturation & (value >= 55) & (value < 175),
        "negro": low_saturation & (value < 55),
        "rojo": ((hue <= 10) | (hue >= 170)) & (saturation >= 55),
        "naranja": (hue > 10) & (hue <= 22) & (saturation >= 55),
        "amarillo": (hue > 22) & (hue <= 35) & (saturation >= 45),
        "verde": (hue > 35) & (hue <= 85) & (saturation >= 45),
        "azul": (hue > 85) & (hue <= 135) & (saturation >= 45),
        "morado": (hue > 135) & (hue < 160) & (saturation >= 45),
        "rosa": (hue >= 160) & (hue < 170) & (saturation >= 45),
    }
    counts = {name: int(mask.sum()) for name, mask in masks.items()}
    color, pixels = max(counts.items(), key=lambda item: item[1])
    total = max(1, int(hue.size))
    confidence = pixels / total
    if confidence < 0.12:
        return "indeterminado", confidence
    return color, confidence

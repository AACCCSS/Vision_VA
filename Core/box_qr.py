"""Reconoce la caja por el contenido QR específico entregado para V.A."""

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2

import config


@dataclass(frozen=True)
class BoxDetection:
    payload: str
    box: Tuple[int, int, int, int]


class BoxQrRecognizer:
    def __init__(self, expected_payload=None):
        self.expected_payload = expected_payload or config.BOX_QR_PAYLOAD
        self.detector = cv2.QRCodeDetector()

    def detect(self, frame) -> Optional[BoxDetection]:
        decoded, points = self.detector.detectAndDecode(frame)
        if not decoded or decoded.strip() != self.expected_payload:
            return None
        if points is None:
            return None
        points = points.reshape(-1, 2)
        height, width = frame.shape[:2]
        x1 = max(0, int(points[:, 0].min()))
        y1 = max(0, int(points[:, 1].min()))
        x2 = min(width - 1, int(points[:, 0].max()))
        y2 = min(height - 1, int(points[:, 1].max()))
        return BoxDetection(decoded.strip(), (x1, y1, x2, y2))

    @staticmethod
    def annotate(frame, detection):
        if detection is None:
            return frame
        x1, y1, x2, y2 = detection.box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 180, 0), 2)
        cv2.putText(frame, "Caja QR validado", (x1, max(18, y1 - 7)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 180, 0), 1, cv2.LINE_AA)
        return frame

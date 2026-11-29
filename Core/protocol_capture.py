"""Guarda capturas del protocolo ergonómico con una copia anotada."""

from datetime import datetime
from pathlib import Path

import cv2

import config


class ProtocolCapture:
    def __init__(self, output_dir=None):
        self.output_dir = Path(output_dir or config.BAD_POSITION_DIR)

    def save(self, frame, assessments, log_lines, source, box_detection,
             person_index=None):
        self.output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        image_path = self.output_dir / "postura_{}.jpg".format(stamp)
        info_path = self.output_dir / "postura_{}.txt".format(stamp)

        copy = frame.copy()
        # El protocolo solicita resaltar la columna en rojo en la copia guardada.
        for assessment in assessments:
            x1, y1, x2, y2 = assessment.spine_box
            cv2.rectangle(copy, (x1, y1), (x2, y2), (0, 0, 255), 3)
            cv2.putText(copy, "Columna / espalda", (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2, cv2.LINE_AA)
        if box_detection:
            x1, y1, x2, y2 = box_detection.box
            cv2.rectangle(copy, (x1, y1), (x2, y2), (255, 180, 0), 2)
            cv2.putText(copy, "Caja QR", (x1, max(18, y1 - 7)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 180, 0), 1, cv2.LINE_AA)
        if not cv2.imwrite(str(image_path), copy):
            raise OSError("No se pudo guardar la captura del protocolo.")

        posture_lines = [
            "Persona {}: {}, ángulo de tronco {:.1f} grados, confianza {:.2f}, rodillas evaluables: {}, flexionadas: {}".format(
                (person_index + 1) if person_index is not None else index + 1,
                assessment.posture, assessment.back_angle,
                assessment.confidence,
                "sí" if assessment.knees_available else "no",
                "sí" if assessment.knees_bent else "no",
            )
            for index, assessment in enumerate(assessments)
        ]
        with info_path.open("w", encoding="utf-8") as info:
            info.write("Fecha y hora: {}\n".format(datetime.now().astimezone().isoformat(timespec="seconds")))
            info.write("Origen: {}\n".format(source))
            info.write("QR de caja detectado: {}\n".format("sí" if box_detection else "no"))
            if box_detection:
                info.write("Contenido QR: {}\n".format(box_detection.payload))
            info.write("\nEvaluación de postura:\n")
            info.write("\n".join(posture_lines) if posture_lines else "Sin pose evaluable.")
            info.write("\n\nRegistro:\n")
            info.write("\n".join(log_lines) if log_lines else "Sin personas detectadas.")
            info.write("\n")
        return image_path, info_path

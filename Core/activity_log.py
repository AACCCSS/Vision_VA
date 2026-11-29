"""Registro textual histórico de observaciones de cámara y video."""

from datetime import datetime
from pathlib import Path
from typing import List

import config


class ActivityLog:
    def __init__(self, path=None):
        self.path = Path(path or (config.DOCS_DIR / "activity_log.txt"))
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def format_lines(result, poses, box_person_index=None, timestamp=None):
        timestamp = timestamp or datetime.now().strftime("%H:%M:%S")
        lines = []
        for index, _person in enumerate(result.persons):
            helmet = (
                int(result.person_has_helmet[index])
                if result.helmet_class_available and index < len(result.person_has_helmet)
                else "N/D"
            )
            vest = (
                int(result.person_has_vest[index])
                if result.vest_class_available and index < len(result.person_has_vest)
                else "N/D"
            )
            pose = poses[index] if index < len(poses) else None
            if index == box_person_index and pose:
                action = pose.action
            elif pose and pose.back_bent:
                action = "Trabajando, espalda encorvada"
            else:
                action = "Trabajando"
            helmet_status = " OK" if helmet == 1 and vest == 1 else ""
            lines.append(
                "{} - Persona {} Casco {}, chaleco {}{}. Acción: {}".format(
                    timestamp, index + 1, helmet, vest, helmet_status, action
                )
            )
        return lines

    def append(self, lines: List[str], source: str):
        if not lines:
            return
        try:
            with self.path.open("a", encoding="utf-8") as log_file:
                for line in lines:
                    log_file.write("{} | {}\n".format(source, line))
        except OSError:
            # El fallo de disco no debe detener el ciclo de cámara o la GUI.
            return False
        return True

    def read_all(self):
        if not self.path.exists():
            return []
        return self.path.read_text(encoding="utf-8").splitlines()

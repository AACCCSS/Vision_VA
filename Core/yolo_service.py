"""Servicio común de detección PPE, asociaciones, color y anotación."""

import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import cv2
from ultralytics import YOLO

import config
from Core.color_classifier import dominant_color


PERSON_NAMES = {"person", "persona", "human"}
HELMET_NAMES = {"helmet", "hardhat", "hard hat", "safety helmet", "safety_helmet", "casco"}
VEST_NAMES = {
    "vest", "safety vest", "safety_vest", "reflective vest",
    "high visibility vest", "hi vis vest", "chaleco", "chaleco reflectante",
}
PERSON_COLOR = (60, 220, 80)
HELMET_COLOR = PERSON_COLOR
VEST_COLOR = (0, 190, 255)
UNHELMETED_HEAD_COLOR = (40, 40, 255)


def normalize_class_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value).lower())
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return " ".join(normalized.replace("_", " ").split())


NORMALIZED_VEST_NAMES = {normalize_class_name(name) for name in VEST_NAMES}


@dataclass(frozen=True)
class ObjectDetection:
    kind: str
    confidence: float
    box: Tuple[int, int, int, int]
    color: str = "indeterminado"
    color_confidence: float = 0.0


@dataclass
class DetectionResult:
    persons: List[ObjectDetection]
    helmets: List[ObjectDetection]
    person_has_helmet: List[bool]
    vests: List[ObjectDetection]
    person_has_vest: List[bool]
    person_class_available: bool = True
    helmet_class_available: bool = True
    vest_class_available: bool = True

    @property
    def people_with_helmet(self) -> Optional[int]:
        if not self.person_class_available or not self.helmet_class_available:
            return None
        return sum(self.person_has_helmet)

    @property
    def people_without_helmet(self) -> Optional[int]:
        if not self.person_class_available or not self.helmet_class_available:
            return None
        return len(self.persons) - self.people_with_helmet

    @property
    def person_count(self) -> int:
        return len(self.persons)

    @property
    def helmet_count(self) -> int:
        return len(self.helmets)

    @property
    def vest_count(self) -> int:
        return len(self.vests)


class YoloService:
    """Carga YOLO y expone detecciones PPE relevantes para V.A."""

    def __init__(self, model_path=None, confidence=None):
        self.model_path = str(model_path or config.MODEL_PATH)
        self.confidence = (
            config.YOLO_CONFIDENCE if confidence is None else confidence
        )
        self.model = YOLO(self.model_path)
        self.class_ids: Dict[int, str] = {}
        names = self.model.names
        name_items = names.items() if isinstance(names, dict) else enumerate(names)
        for class_id, raw_name in name_items:
            normalized = normalize_class_name(raw_name)
            if normalized in PERSON_NAMES:
                self.class_ids[int(class_id)] = "person"
            elif normalized in HELMET_NAMES:
                self.class_ids[int(class_id)] = "helmet"
            elif normalized in NORMALIZED_VEST_NAMES:
                self.class_ids[int(class_id)] = "vest"

        self.has_person_class = "person" in self.class_ids.values()
        self.has_helmet_class = "helmet" in self.class_ids.values()
        self.has_vest_class = "vest" in self.class_ids.values()
        missing = []
        if not self.has_person_class:
            missing.append("persona")
        if not self.has_helmet_class:
            missing.append("casco")
        if not self.has_vest_class:
            missing.append("chaleco")
        self.model_warning = (
            "El modelo no incluye clase: {}. Configura YOLO_MODEL con pesos "
            "entrenados para esas clases.".format(" y ".join(missing))
            if missing else ""
        )

    def detect(self, frame) -> DetectionResult:
        if self.class_ids:
            predictions = self.model(
                frame,
                verbose=False,
                conf=self.confidence,
                classes=list(self.class_ids),
            )
        else:
            predictions = []
        persons, helmets, vests = [], [], []

        for prediction in predictions:
            for box in prediction.boxes:
                class_id = int(box.cls[0])
                kind = self.class_ids.get(class_id)
                if kind is None:
                    continue
                coordinates = tuple(int(value) for value in box.xyxy[0])
                color, color_confidence = (
                    dominant_color(frame, coordinates)
                    if kind in ("helmet", "vest")
                    else ("indeterminado", 0.0)
                )
                detection = ObjectDetection(
                    kind=kind,
                    confidence=float(box.conf[0]),
                    box=coordinates,
                    color=color,
                    color_confidence=color_confidence,
                )
                if kind == "person":
                    persons.append(detection)
                elif kind == "helmet":
                    helmets.append(detection)
                else:
                    vests.append(detection)

        matches = self._associate_helmets(persons, helmets)
        vest_matches = self._associate_vests(persons, vests)
        return DetectionResult(
            persons=persons,
            helmets=helmets,
            person_has_helmet=matches,
            vests=vests,
            person_has_vest=vest_matches,
            person_class_available=self.has_person_class,
            helmet_class_available=self.has_helmet_class,
            vest_class_available=self.has_vest_class,
        )

    @staticmethod
    def _associate_vests(persons, vests):
        """Asocia cada chaleco a una persona si cae sobre su zona de torso."""
        assigned, matches = set(), []
        for person in persons:
            x1, y1, x2, y2 = person.box
            width, height = max(1, x2 - x1), max(1, y2 - y1)
            torso_top, torso_bottom = y1 + height * 0.20, y1 + height * 0.78
            candidates = []
            for vest_index, vest in enumerate(vests):
                if vest_index in assigned:
                    continue
                vx1, vy1, vx2, vy2 = vest.box
                center_x, center_y = (vx1 + vx2) / 2, (vy1 + vy2) / 2
                if (x1 - width * 0.12 <= center_x <= x2 + width * 0.12
                        and torso_top <= center_y <= torso_bottom):
                    distance = abs(center_x - (x1 + x2) / 2) / width
                    candidates.append((distance, vest_index))
            if candidates:
                _, selected = min(candidates)
                assigned.add(selected)
                matches.append(True)
            else:
                matches.append(False)
        return matches

    @staticmethod
    def _associate_helmets(
        persons: List[ObjectDetection],
        helmets: List[ObjectDetection],
    ) -> List[bool]:
        """Asigna cada casco a una sola persona si cae en su zona de cabeza."""
        assigned_helmets = set()
        matches = []

        for person in persons:
            x1, y1, x2, y2 = person.box
            width = max(1, x2 - x1)
            height = max(1, y2 - y1)
            target_x = (x1 + x2) / 2
            target_y = y1 + height * 0.18
            candidates = []

            for helmet_index, helmet in enumerate(helmets):
                if helmet_index in assigned_helmets:
                    continue
                hx1, hy1, hx2, hy2 = helmet.box
                center_x = (hx1 + hx2) / 2
                center_y = (hy1 + hy2) / 2
                inside_head_zone = (
                    x1 - width * 0.1 <= center_x <= x2 + width * 0.1
                    and y1 - height * 0.12 <= center_y <= y1 + height * 0.38
                )
                if inside_head_zone:
                    distance = abs(center_x - target_x) / width + abs(center_y - target_y) / height
                    candidates.append((distance, helmet_index))

            if candidates:
                _, selected_index = min(candidates)
                assigned_helmets.add(selected_index)
                matches.append(True)
            else:
                matches.append(False)

        return matches

    @staticmethod
    def annotate(frame, result: DetectionResult, alpha=None,
                 fill_enabled=True, outline_enabled=True):
        """Dibuja relleno translúcido y borde del mismo color."""
        fill_alpha = config.BOX_FILL_ALPHA if alpha is None else alpha
        fill_alpha = max(0.0, min(1.0, fill_alpha))
        annotated = frame.copy()

        for index, person in enumerate(result.persons):
            if not result.person_class_available or not result.helmet_class_available:
                label = "Persona: casco no evaluable"
            else:
                label = "Persona: {}".format(
                    "casco" if result.person_has_helmet[index] else "sin casco"
                )
            annotated = YoloService._draw_box(
                annotated,
                person,
                PERSON_COLOR,
                label,
                fill_alpha,
                fill_enabled,
                outline_enabled,
            )
            if (
                result.person_class_available
                and result.helmet_class_available
                and not result.person_has_helmet[index]
            ):
                head = YoloService._head_box(person, frame.shape)
                head_detection = ObjectDetection(
                    kind="unhelmeted_head",
                    confidence=person.confidence,
                    box=head,
                )
                annotated = YoloService._draw_box(
                    annotated,
                    head_detection,
                    UNHELMETED_HEAD_COLOR,
                    "Cabeza sin casco",
                    fill_alpha,
                    fill_enabled,
                    outline_enabled,
                )

        for helmet in result.helmets:
            annotated = YoloService._draw_box(
                annotated,
                helmet,
                HELMET_COLOR,
                "Casco: {}".format(helmet.color),
                fill_alpha,
                fill_enabled,
                outline_enabled,
            )

        for vest in result.vests:
            annotated = YoloService._draw_box(
                annotated,
                vest,
                VEST_COLOR,
                "Chaleco: {}".format(vest.color),
                fill_alpha,
                fill_enabled,
                outline_enabled,
            )

        return annotated

    @staticmethod
    def _head_box(person: ObjectDetection, frame_shape) -> Tuple[int, int, int, int]:
        """Estima la zona de cabeza en el cuarto superior de la caja de persona."""
        x1, y1, x2, y2 = person.box
        frame_height, frame_width = frame_shape[:2]
        person_width = max(1, x2 - x1)
        person_height = max(1, y2 - y1)
        head_width = max(1, int(person_width * 0.58))
        center_x = (x1 + x2) // 2
        head_top = max(0, y1 - int(person_height * 0.04))
        head_bottom = min(frame_height - 1, y1 + int(person_height * 0.26))
        head_left = max(0, center_x - head_width // 2)
        head_right = min(frame_width - 1, head_left + head_width)
        return head_left, head_top, head_right, max(head_top + 1, head_bottom)

    @staticmethod
    def _draw_box(frame, detection, color, label, alpha,
                  fill_enabled=True, outline_enabled=True):
        x1, y1, x2, y2 = detection.box
        if fill_enabled:
            overlay = frame.copy()
            cv2.rectangle(overlay, (x1, y1), (x2, y2), color, thickness=-1)
            cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, dst=frame)
        if outline_enabled:
            cv2.rectangle(frame, (x1, y1), (x2, y2), color,
                          thickness=max(1, config.BOX_LINE_THICKNESS))
            cv2.putText(
                frame,
                "{} {:.0f}%".format(label, detection.confidence * 100),
                (x1, max(18, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2,
            )
        return frame

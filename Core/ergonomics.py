"""Estimación de postura mediante MediaPipe Pose Landmarker.

La flexión de espalda se estima a partir de hombros y caderas. Una cámara lateral
mejora la observación del movimiento hacia delante; esto no es un diagnóstico médico.
"""

import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2

import config


@dataclass(frozen=True)
class PoseAssessment:
    person_box: Tuple[int, int, int, int]
    spine_box: Tuple[int, int, int, int]
    back_angle: float
    knees_bent: bool
    back_bent: bool
    posture: str
    confidence: float
    knees_available: bool
    wrist_points: Tuple[Optional[Tuple[int, int]], Optional[Tuple[int, int]]]
    ankle_y: Optional[int]

    @property
    def action(self) -> str:
        if self.posture == "espalda encorvada":
            return "Levantando caja, espalda encorvada"
        if self.posture == "postura correcta":
            return "Levantando caja, postura correcta"
        if self.posture == "flexionar piernas":
            return "Levantando caja, flexionar piernas"
        if self.posture == "postura no evaluable":
            return "Levantando caja, rodillas no visibles"
        if self.back_bent:
            return "Trabajando, espalda encorvada"
        return "Trabajando"


class ErgonomicsService:
    """Calcula postura de varias personas desde frames BGR."""

    def __init__(self, model_path=None):
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision

        self.model_path = Path(model_path or config.POSE_MODEL_PATH)
        if not self.model_path.is_file():
            raise FileNotFoundError(
                "No se encontró el modelo de postura: {}. Consulta README.md."
                .format(self.model_path)
            )
        options = vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(self.model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=config.POSE_MAX_PEOPLE,
            min_pose_detection_confidence=config.POSE_DETECTION_CONFIDENCE,
            min_pose_presence_confidence=config.POSE_PRESENCE_CONFIDENCE,
            min_tracking_confidence=config.POSE_TRACKING_CONFIDENCE,
        )
        self._landmarker = vision.PoseLandmarker.create_from_options(options)
        self._last_timestamp_ms = 0

    def detect(self, frame) -> List[PoseAssessment]:
        import mediapipe as mp

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = max(int(time.monotonic() * 1000), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        height, width = frame.shape[:2]
        assessments = []

        for pose_index, landmarks in enumerate(result.pose_landmarks or []):
            world = None
            if result.pose_world_landmarks and pose_index < len(result.pose_world_landmarks):
                world = result.pose_world_landmarks[pose_index]
            assessment = self._assess(landmarks, world, width, height)
            if assessment is not None:
                assessments.append(assessment)
        return assessments

    @staticmethod
    def _assess(landmarks, world, width, height) -> Optional[PoseAssessment]:
        # MediaPipe Pose indices: shoulders 11/12, hips 23/24, knees 25/26, ankles 27/28.
        required = (11, 12, 23, 24)
        visible = [float(landmarks[index].visibility) for index in required]
        confidence = min(visible)
        if confidence < config.POSE_MIN_VISIBILITY:
            return None

        shoulder = ErgonomicsService._midpoint(landmarks[11], landmarks[12])
        hip = ErgonomicsService._midpoint(landmarks[23], landmarks[24])
        if world:
            shoulder_3d = ErgonomicsService._midpoint3(world[11], world[12])
            hip_3d = ErgonomicsService._midpoint3(world[23], world[24])
            dx = shoulder_3d[0] - hip_3d[0]
            dz = shoulder_3d[2] - hip_3d[2]
            dy = hip_3d[1] - shoulder_3d[1]
            trunk_angle = math.degrees(math.atan2(math.hypot(dx, dz), max(1e-6, abs(dy))))
        else:
            trunk_angle = math.degrees(math.atan2(abs(shoulder[0] - hip[0]),
                                                   max(1e-6, abs(hip[1] - shoulder[1]))))

        knees_bent = False
        knees_available = False
        if world and all(float(world[index].visibility) >= config.POSE_MIN_VISIBILITY
                         for index in (23, 25, 27, 24, 26, 28)):
            knee_angles = [
                ErgonomicsService._joint_angle(world[hip_index], world[knee_index], world[ankle_index])
                for hip_index, knee_index, ankle_index in ((23, 25, 27), (24, 26, 28))
            ]
            knees_bent = max(knee_angles) < config.KNEE_BEND_ANGLE_DEGREES
            knees_available = True

        back_bent = trunk_angle >= config.BACK_BEND_ANGLE_DEGREES
        posture = "espalda encorvada" if back_bent else "postura neutral"
        if not back_bent and knees_bent:
            posture = "postura correcta"
        elif not back_bent and knees_available:
            posture = "flexionar piernas"
        elif not back_bent:
            posture = "postura no evaluable"

        shoulder_px = (int(shoulder[0] * width), int(shoulder[1] * height))
        hip_px = (int(hip[0] * width), int(hip[1] * height))
        span = max(12, int(width * 0.025))
        spine_box = (
            max(0, min(shoulder_px[0], hip_px[0]) - span),
            max(0, min(shoulder_px[1], hip_px[1]) - span),
            min(width - 1, max(shoulder_px[0], hip_px[0]) + span),
            min(height - 1, max(shoulder_px[1], hip_px[1]) + span),
        )
        points = [landmarks[index] for index in (11, 12, 23, 24, 25, 26, 27, 28)]
        x_values = [int(point.x * width) for point in points]
        y_values = [int(point.y * height) for point in points]
        person_box = (max(0, min(x_values)), max(0, min(y_values)),
                      min(width - 1, max(x_values)), min(height - 1, max(y_values)))
        wrists = tuple(
            (int(landmarks[index].x * width), int(landmarks[index].y * height))
            if float(landmarks[index].visibility) >= config.POSE_MIN_VISIBILITY else None
            for index in (15, 16)
        )
        ankle_y = (
            int((landmarks[27].y + landmarks[28].y) * height / 2)
            if min(float(landmarks[27].visibility), float(landmarks[28].visibility))
            >= config.POSE_MIN_VISIBILITY else None
        )
        return PoseAssessment(person_box, spine_box, trunk_angle, knees_bent,
                              back_bent, posture, confidence, knees_available,
                              wrists, ankle_y)

    @staticmethod
    def _midpoint(first, second):
        return (float(first.x + second.x) / 2, float(first.y + second.y) / 2)

    @staticmethod
    def _midpoint3(first, second):
        return tuple((float(getattr(first, axis)) + float(getattr(second, axis))) / 2
                     for axis in ("x", "y", "z"))

    @staticmethod
    def _joint_angle(first, joint, last):
        a = tuple(getattr(first, axis) - getattr(joint, axis) for axis in ("x", "y", "z"))
        b = tuple(getattr(last, axis) - getattr(joint, axis) for axis in ("x", "y", "z"))
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(x * x for x in b))
        if not mag_a or not mag_b:
            return 180.0
        cosine = max(-1.0, min(1.0, dot / (mag_a * mag_b)))
        return math.degrees(math.acos(cosine))

    @staticmethod
    def annotate(frame, assessments):
        for index, assessment in enumerate(assessments, start=1):
            x1, y1, x2, y2 = assessment.spine_box
            color = (0, 0, 255) if assessment.back_bent else (0, 210, 80)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            title = "Persona {}: {} {:.0f}deg".format(
                index, assessment.posture, assessment.back_angle
            )
            cv2.putText(frame, title, (x1, max(18, y1 - 7)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)
        return frame

    def close(self):
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None

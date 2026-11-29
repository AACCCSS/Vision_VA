"""Configuración central editable desde el backend."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "buildvision-hazards-v0.3.pt"
MODEL_PATH = Path(os.getenv("YOLO_MODEL", str(DEFAULT_MODEL_PATH)))
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
CAMERA_WIDTH = int(os.getenv("CAMERA_WIDTH", "640"))
CAMERA_HEIGHT = int(os.getenv("CAMERA_HEIGHT", "480"))
LOG_INTERVAL_SECONDS = float(os.getenv("LOG_INTERVAL_SECONDS", "2"))
ARDUINO_PORT = os.getenv("ARDUINO_PORT", "COM9")
ARDUINO_BAUDRATE = int(os.getenv("ARDUINO_BAUDRATE", "9600"))
YOLO_CONFIDENCE = float(os.getenv("YOLO_CONFIDENCE", "0.4"))
BOX_FILL_ALPHA = float(os.getenv("BOX_FILL_ALPHA", "0.15"))
BOX_LINE_THICKNESS = int(os.getenv("BOX_LINE_THICKNESS", "1"))
POSE_MODEL_PATH = Path(os.getenv(
    "POSE_MODEL", str(PROJECT_ROOT / "models" / "pose_landmarker_full.task")
))
POSE_MAX_PEOPLE = int(os.getenv("POSE_MAX_PEOPLE", "10"))
POSE_DETECTION_CONFIDENCE = float(os.getenv("POSE_DETECTION_CONFIDENCE", "0.5"))
POSE_PRESENCE_CONFIDENCE = float(os.getenv("POSE_PRESENCE_CONFIDENCE", "0.5"))
POSE_TRACKING_CONFIDENCE = float(os.getenv("POSE_TRACKING_CONFIDENCE", "0.5"))
POSE_MIN_VISIBILITY = float(os.getenv("POSE_MIN_VISIBILITY", "0.45"))
POSE_PROCESS_INTERVAL_SECONDS = float(os.getenv("POSE_PROCESS_INTERVAL_SECONDS", "0.10"))
BACK_BEND_ANGLE_DEGREES = float(os.getenv("BACK_BEND_ANGLE_DEGREES", "30"))
KNEE_BEND_ANGLE_DEGREES = float(os.getenv("KNEE_BEND_ANGLE_DEGREES", "150"))
BOX_QR_PAYLOAD = os.getenv("BOX_QR_PAYLOAD", "https://scanned.page/BpK918")
ACTIVITY_LOG_INTERVAL_SECONDS = float(os.getenv("ACTIVITY_LOG_INTERVAL_SECONDS", "2"))
BAD_POSITION_DIR = PROJECT_ROOT / "Bad position"
DOCS_DIR = PROJECT_ROOT / "docs"
MEMORY_DIR = PROJECT_ROOT / "Memoria"

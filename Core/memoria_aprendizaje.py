"""Persistencia de correcciones manuales sin identificar personas."""

import json
import re
from datetime import datetime
from pathlib import Path

from PIL import Image

import config


class LearningMemory:
    """Guarda una imagen de ejemplo normalizada y su corrección de conteos."""

    def __init__(self, memory_dir=None):
        self.memory_dir = Path(memory_dir or config.MEMORY_DIR)
        self.images_dir = self.memory_dir / "imagenes_criterio"
        self.records_path = self.memory_dir / "retroalimentacion.jsonl"
        self.images_dir.mkdir(parents=True, exist_ok=True)

    def save_feedback(
        self,
        image_path,
        result,
        corrected_person_count,
        corrected_helmet_count,
        correction_field=None,
        was_correct=False,
    ):
        timestamp = datetime.now().astimezone()
        sample_id = timestamp.strftime("%Y%m%dT%H%M%S%f")
        safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(image_path).stem)[:32]
        image_name = "{}_{}.jpg".format(sample_id, safe_stem or "foto")
        saved_image = self.images_dir / image_name

        with Image.open(image_path) as source_image:
            source_image.convert("RGB").save(saved_image, format="JPEG", quality=95)

        record = {
            "timestamp": timestamp.isoformat(timespec="seconds"),
            "sample_image": str(Path("imagenes_criterio") / image_name),
            "was_correct": bool(was_correct),
            "correction_field": correction_field,
            "predicted": {
                "persons": result.person_count,
                "helmets": result.helmet_count,
                "persons_with_helmet": result.people_with_helmet,
                "persons_without_helmet": result.people_without_helmet,
            },
            "corrected": {
                "persons": int(corrected_person_count),
                "helmets": int(corrected_helmet_count),
            },
            "person_identity_saved": False,
        }

        with self.records_path.open("a", encoding="utf-8") as record_file:
            record_file.write(json.dumps(record, ensure_ascii=False) + "\n")

        return record
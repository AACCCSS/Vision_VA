"""Interfaz 4: correcciones manuales de detección sobre fotos."""

import tkinter as tk
from tkinter import messagebox, simpledialog

from Core.memoria_aprendizaje import LearningMemory
from Interfaces.photo_interface import PhotoInterface


class LearningInterface(PhotoInterface):
    def __init__(self):
        super().__init__(
            title="V.A — Aprendizaje manual",
            source="foto_aprendizaje",
        )
        self.memory = LearningMemory()
        tk.Button(
            self.controls,
            text="Retroalimentar",
            command=self.collect_feedback,
        ).pack(fill=tk.X, pady=4)
        tk.Button(
            self.controls,
            text="Información",
            command=self.show_information,
        ).pack(fill=tk.X, pady=4)

    def after_recognition(self, result):
        self.collect_feedback()

    def collect_feedback(self):
        if self.image_path is None or self.last_result is None:
            messagebox.showinfo(
                "Retroalimentación",
                "Selecciona una foto y presiona Reconocer antes de dar retroalimentación.",
                parent=self.root,
            )
            return

        was_correct = messagebox.askyesno(
            "Revisar detección",
            "¿Fue correcta la detección de personas y cascos?",
            parent=self.root,
        )
        result = self.last_result
        if result.people_with_helmet is None and was_correct:
            messagebox.showwarning(
                "Clase casco no disponible",
                "El modelo no incluye la clase casco, así que no se puede confirmar "
                "esta detección como correcta. Usa pesos con persona y casco, o "
                "responde No para guardar el conteo corregido.",
                parent=self.root,
            )
            return

        corrected_persons = result.person_count
        corrected_helmets = result.helmet_count
        correction_field = None

        if not was_correct:
            selected = simpledialog.askstring(
                "Qué corregir",
                "¿Qué número falló? Escribe PERSONA o CASCO:",
                parent=self.root,
            )
            if not selected:
                return
            selected = selected.strip().lower()
            if selected in ("persona", "personas", "p"):
                correction_field = "persons"
                prompt = "Número correcto de personas:"
            elif selected in ("casco", "cascos", "helmet", "h"):
                correction_field = "helmets"
                prompt = "Número correcto de cascos:"
            else:
                messagebox.showwarning(
                    "Dato inválido",
                    "Escribe PERSONA o CASCO.",
                    parent=self.root,
                )
                return

            corrected_value = simpledialog.askinteger(
                "Conteo correcto",
                prompt,
                minvalue=0,
                parent=self.root,
            )
            if corrected_value is None:
                return
            if correction_field == "persons":
                corrected_persons = corrected_value
            else:
                corrected_helmets = corrected_value

        try:
            record = self.memory.save_feedback(
                self.image_path,
                result,
                corrected_persons,
                corrected_helmets,
                correction_field=correction_field,
                was_correct=was_correct,
            )
        except Exception as error:
            messagebox.showerror(
                "No se pudo guardar",
                "No se guardó la retroalimentación: {}".format(error),
                parent=self.root,
            )
            return

        messagebox.showinfo(
            "Aprendizaje guardado",
            "Corrección guardada en Memoria sin registrar identidades.\n"
            "Ejemplo: {}".format(record["sample_image"]),
            parent=self.root,
        )

    def show_information(self):
        messagebox.showinfo(
            "Información",
            "La interfaz no reconoce ni registra identidades. Guarda la foto "
            "seleccionada y los conteos corregidos en Memoria como ejemplo de "
            "aprendizaje. Estos ejemplos no modifican automáticamente los pesos "
            "YOLO; pueden usarse después para revisar o entrenar el modelo.",
            parent=self.root,
        )


def run():
    LearningInterface().run()

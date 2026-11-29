"""Ventana maximizada, dashboard lateral y visor adaptable compartidos."""

import threading
import tkinter as tk
import time

import cv2
from PIL import Image, ImageTk

import config
from Core.logControl import LogControl
from Core.yolo_service import YoloService
from Core.activity_log import ActivityLog
from Core.box_qr import BoxQrRecognizer
from Core.ergonomics import ErgonomicsService
from Core.gui_resultados import ColorCountWidget
from Core.protocol_capture import ProtocolCapture


class DetectionWindow:
    """Base visual para cámara, foto y video."""

    def __init__(self, title, ergonomics_enabled=True):
        self.root = tk.Tk()
        self.root.title(title)
        self.root.configure(bg="#111827")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.running = True
        self.dashboard_visible = True
        self.detector = None
        self.detector_error = None
        self.pose_service = None
        self.pose_error = None
        self.ergonomics_enabled = ergonomics_enabled
        self.protocol_enabled = False
        self._protocol_captured = False
        self.fill_enabled = True
        self.outline_enabled = True
        self.activity_log = ActivityLog()
        self.protocol_capture = ProtocolCapture()
        self.box_recognizer = BoxQrRecognizer()
        self.last_pose_assessments = []
        self.last_box_detection = None
        self._pose_cache = []
        self._box_cache = None
        self._last_aux_time = 0.0
        self._last_activity_time = 0.0
        self._activity_log_widget = None
        self.last_result = None
        self.log_control = LogControl()
        self._photo = None
        self._current_frame = None

        self.toolbar = tk.Frame(self.root, bg="#111827", height=54)
        self.toolbar.pack(side=tk.TOP, fill=tk.X, padx=12, pady=(8, 4))
        self._add_toolbar_button("Dashboard", self.toggle_dashboard)
        self._add_toolbar_button("Escalar ventana", self.scale_window)
        if ergonomics_enabled:
            self.protocol_button = self._add_toolbar_button(
                "Protocolo: OFF", self.toggle_protocol
            )
        self._add_toolbar_button("Salir al menú", self.close, side=tk.RIGHT)

        self.workspace = tk.Frame(self.root, bg="#080808")
        self.workspace.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 12))

        self.dashboard = tk.Frame(
            self.workspace,
            bg="#1f2937",
            width=310,
            padx=14,
            pady=12,
        )
        self.dashboard.pack(side=tk.RIGHT, fill=tk.Y)
        self.dashboard.pack_propagate(False)
        tk.Label(
            self.dashboard,
            text="DASHBOARD",
            bg="#1f2937",
            fg="#f9fafb",
            font=("Arial", 15, "bold"),
        ).pack(anchor=tk.W, pady=(0, 12))

        tk.Label(
            self.dashboard,
            text="Conteos",
            bg="#1f2937",
            fg="#9ca3af",
            font=("Arial", 10, "bold"),
        ).pack(anchor=tk.W)
        self.result_label = tk.Label(
            self.dashboard,
            text="Personas: N/D | Con casco: N/D | Sin casco: N/D\nCon chaleco: N/D\nCaja QR: no | Postura: N/D",
            justify=tk.LEFT,
            anchor=tk.W,
            bg="#1f2937",
            fg="#f9fafb",
            font=("Arial", 10, "bold"),
        )
        self.result_label.pack(fill=tk.X, anchor=tk.W, pady=(4, 8))

        self.dashboard_scroll = tk.Frame(self.dashboard, bg="#1f2937")
        self.dashboard_scroll.pack(fill=tk.BOTH, expand=True, pady=(2, 8))
        self.dashboard_scrollbar = tk.Scrollbar(
            self.dashboard_scroll, orient=tk.VERTICAL
        )
        self.dashboard_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.dashboard_scroll_canvas = tk.Canvas(
            self.dashboard_scroll,
            bg="#1f2937",
            highlightthickness=0,
            yscrollcommand=self.dashboard_scrollbar.set,
        )
        self.dashboard_scrollbar.config(command=self.dashboard_scroll_canvas.yview)
        self.dashboard_scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.dashboard_scroll_content = tk.Frame(
            self.dashboard_scroll_canvas, bg="#1f2937"
        )
        self._dashboard_scroll_window = self.dashboard_scroll_canvas.create_window(
            (0, 0), window=self.dashboard_scroll_content, anchor=tk.NW
        )
        self.dashboard_scroll_content.bind(
            "<Configure>", self._update_dashboard_scroll_region
        )
        self.dashboard_scroll_canvas.bind(
            "<Configure>", self._resize_dashboard_scroll_content
        )
        self.root.bind_all("<MouseWheel>", self._on_dashboard_mousewheel)
        self.root.bind_all("<Button-4>", self._scroll_dashboard_up)
        self.root.bind_all("<Button-5>", self._scroll_dashboard_down)

        self.helmet_widget = ColorCountWidget(self.dashboard_scroll_content, "CASCOS")
        self.helmet_widget.pack(fill=tk.X, pady=3)
        self.vest_widget = ColorCountWidget(self.dashboard_scroll_content, "CHALECOS")
        self.vest_widget.pack(fill=tk.X, pady=3)

        tk.Label(
            self.dashboard,
            text="Fuente",
            bg="#1f2937",
            fg="#9ca3af",
            font=("Arial", 10, "bold"),
        ).pack(anchor=tk.W, pady=(0, 4))
        self.source_label = tk.Label(
            self.dashboard,
            text="Sin fuente seleccionada",
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=275,
            bg="#1f2937",
            fg="#d1d5db",
            font=("Arial", 9),
        )
        self.source_label.pack(fill=tk.X, anchor=tk.W, pady=(0, 12))

        self.source_controls = tk.Frame(self.dashboard, bg="#1f2937")
        self.source_controls.pack(fill=tk.X, pady=(0, 14))
        self.controls = self.source_controls

        self.arduino_controls = tk.LabelFrame(
            self.dashboard,
            text="Puerto serial",
            bg="#1f2937",
            fg="#d1d5db",
            padx=8,
            pady=8,
        )
        self.arduino_controls.pack(fill=tk.X)

        self.status_label = tk.Label(
            self.dashboard,
            text="Cargando modelo YOLO...",
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=275,
            bg="#1f2937",
            fg="#d1d5db",
            font=("Arial", 9),
        )
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X, pady=(12, 0))

        self.canvas = tk.Canvas(
            self.workspace,
            bg="#080808",
            highlightthickness=0,
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        self.root.update_idletasks()
        self._maximize_window()
        self.root.resizable(False, False)
        self.root.after_idle(self._render_current_frame)

        threading.Thread(
            target=self._load_detector,
            name="yolo-model-loader",
            daemon=True,
        ).start()

    def _add_toolbar_button(self, label, command, side=tk.LEFT):
        button = tk.Button(
            self.toolbar,
            text=label,
            command=command,
            padx=12,
            pady=6,
        )
        button.pack(side=side, padx=4)
        return button

    def add_live_overlay_controls(self):
        """Añade los dos interruptores visuales solicitados para cámara/video."""
        self.fill_button = self._add_toolbar_button(
            "Relleno: ON", self.toggle_fill
        )
        self.outline_button = self._add_toolbar_button(
            "Encuadre: ON", self.toggle_outline
        )

    def add_live_activity_log(self):
        panel = tk.LabelFrame(
            self.dashboard_scroll_content, text="Registro reciente (máx. 7)",
            bg="#1f2937", fg="#d1d5db", padx=4, pady=3,
        )
        panel.pack(fill=tk.X, pady=(4, 8))
        self._activity_log_widget = tk.Text(
            panel, height=7, wrap=tk.WORD, state=tk.DISABLED,
            bg="#111827", fg="#f9fafb", insertbackground="white",
            font=("Consolas", 8), relief=tk.FLAT,
        )
        self._activity_log_widget.pack(fill=tk.X)
        tk.Button(panel, text="Log — historial completo",
                  command=self.show_full_activity_log).pack(fill=tk.X, pady=(3, 0))

    def _update_dashboard_scroll_region(self, _event=None):
        self.dashboard_scroll_canvas.configure(
            scrollregion=self.dashboard_scroll_canvas.bbox("all")
        )

    def _resize_dashboard_scroll_content(self, event):
        self.dashboard_scroll_canvas.itemconfigure(
            self._dashboard_scroll_window, width=event.width
        )

    def _on_dashboard_mousewheel(self, event):
        if not self._pointer_inside_dashboard_scroll(event):
            return None
        if event.delta:
            units = max(1, abs(event.delta) // 120)
            self.dashboard_scroll_canvas.yview_scroll(
                -units if event.delta > 0 else units, "units"
            )
        return "break"

    def _scroll_dashboard_up(self, _event=None):
        if _event is not None and not self._pointer_inside_dashboard_scroll(_event):
            return None
        self.dashboard_scroll_canvas.yview_scroll(-1, "units")
        return "break"

    def _scroll_dashboard_down(self, _event=None):
        if _event is not None and not self._pointer_inside_dashboard_scroll(_event):
            return None
        self.dashboard_scroll_canvas.yview_scroll(1, "units")
        return "break"

    def _pointer_inside_dashboard_scroll(self, event):
        left = self.dashboard_scroll.winfo_rootx()
        top = self.dashboard_scroll.winfo_rooty()
        return (
            left <= event.x_root < left + self.dashboard_scroll.winfo_width()
            and top <= event.y_root < top + self.dashboard_scroll.winfo_height()
        )

    def _maximize_window(self):
        try:
            self.root.state("zoomed")
        except tk.TclError:
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            self.root.geometry("{}x{}+0+0".format(screen_width, screen_height))

    def scale_window(self):
        """Vuelve a maximizar la ventana fija y reajusta el frame visible."""
        self._maximize_window()
        self.root.update_idletasks()
        self.root.after_idle(self._render_current_frame)

    def toggle_dashboard(self):
        if self.dashboard_visible:
            self.dashboard.pack_forget()
        else:
            self.dashboard.pack(side=tk.RIGHT, fill=tk.Y)
        self.dashboard_visible = not self.dashboard_visible
        self.root.after_idle(self._render_current_frame)

    def _on_canvas_resize(self, _event=None):
        self._render_current_frame()

    def _load_detector(self):
        try:
            self.detector = YoloService(config.MODEL_PATH)
        except Exception as error:
            self.detector_error = str(error)
        if self.ergonomics_enabled:
            try:
                self.pose_service = ErgonomicsService(config.POSE_MODEL_PATH)
            except Exception as error:
                self.pose_error = str(error)

    def model_ready(self):
        if self.detector_error:
            self.set_status(
                "Error al cargar YOLO: {}".format(self.detector_error),
                "#ff5555",
            )
            return False
        if self.detector is None:
            self.set_status("Cargando modelo YOLO...", "#d1d5db")
            return False
        return True

    def set_status(self, text, color="#d1d5db"):
        self.status_label.config(text=text, fg=color)

    def set_source(self, text):
        self.source_label.config(text=text)

    def toggle_protocol(self):
        self.protocol_enabled = not self.protocol_enabled
        self._protocol_captured = False
        self.protocol_button.config(
            text="Protocolo: ON" if self.protocol_enabled else "Protocolo: OFF",
            bg="#b91c1c" if self.protocol_enabled else "#f0f0f0",
            fg="white" if self.protocol_enabled else "black",
        )
        self.set_status(
            "Protocolo activo: busca QR, muñecas y tobillos visibles junto a la caja."
            if self.protocol_enabled else "Protocolo desactivado.",
            "#ffb347" if self.protocol_enabled else "#d1d5db",
        )

    def toggle_fill(self):
        self.fill_enabled = not self.fill_enabled
        self.fill_button.config(text="Relleno: ON" if self.fill_enabled else "Relleno: OFF")

    def toggle_outline(self):
        self.outline_enabled = not self.outline_enabled
        self.outline_button.config(
            text="Encuadre: ON" if self.outline_enabled else "Encuadre: OFF"
        )

    def show_full_activity_log(self):
        window = tk.Toplevel(self.root)
        window.title("Historial completo de cámara y video")
        window.geometry("850x500")
        text = tk.Text(window, wrap=tk.NONE, font=("Consolas", 10))
        scrollbar = tk.Scrollbar(window, command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        text.insert("1.0", "\n".join(self.activity_log.read_all()))
        text.config(state=tk.DISABLED)

    def _update_live_log(self, lines, source):
        if not lines:
            return
        if not self.activity_log.append(lines, source):
            self.set_status("No se pudo actualizar docs/activity_log.txt", "#ffb347")
        if self._activity_log_widget is None:
            return
        self._activity_log_widget.config(state=tk.NORMAL)
        existing = self._activity_log_widget.get("1.0", tk.END).splitlines()
        existing.extend(lines)
        recent = existing[-7:]
        self._activity_log_widget.delete("1.0", tk.END)
        self._activity_log_widget.insert("1.0", "\n".join(recent))
        self._activity_log_widget.config(state=tk.DISABLED)

    @staticmethod
    def _match_poses_to_people(persons, assessments):
        matched, available = [], set(range(len(assessments)))
        for person in persons:
            x1, y1, x2, y2 = person.box
            px, py = (x1 + x2) / 2, (y1 + y2) / 2
            candidates = []
            for pose_index in available:
                bx1, by1, bx2, by2 = assessments[pose_index].person_box
                cx, cy = (bx1 + bx2) / 2, (by1 + by2) / 2
                distance = abs(cx - px) / max(1, x2 - x1) + abs(cy - py) / max(1, y2 - y1)
                if x1 <= cx <= x2 and y1 <= cy <= y2:
                    candidates.append((distance, pose_index))
            if candidates:
                _, selected = min(candidates)
                available.remove(selected)
                matched.append(assessments[selected])
            else:
                matched.append(None)
        return matched

    def _update_posture(self, frame, result, force=False):
        now = time.monotonic()
        if force or now - self._last_aux_time >= config.POSE_PROCESS_INTERVAL_SECONDS:
            self._last_aux_time = now
            if self.pose_service is not None:
                try:
                    self._pose_cache = self.pose_service.detect(frame)
                except Exception as error:
                    self.pose_error = str(error)
            try:
                self._box_cache = self.box_recognizer.detect(frame)
            except Exception as error:
                self._box_cache = None
                self.set_status("Error al leer QR de caja: {}".format(error), "#ffb347")
        poses = self._pose_cache if self.pose_service is not None else []
        box_detection = self._box_cache
        person_poses = self._match_poses_to_people(result.persons, poses)
        return poses, person_poses, box_detection

    @staticmethod
    def _box_person_index(person_poses, box_detection):
        if box_detection is None:
            return None
        bx1, by1, bx2, by2 = box_detection.box
        box_center = ((bx1 + bx2) / 2, (by1 + by2) / 2)
        candidates = []
        for person_index, pose in enumerate(person_poses):
            if pose is None:
                continue
            valid_wrists = [point for point in pose.wrist_points if point is not None]
            if not valid_wrists or pose.ankle_y is None:
                continue
            x1, y1, x2, y2 = pose.person_box
            body_height = max(1, y2 - y1)
            if box_center[1] < pose.ankle_y - body_height * 0.45:
                continue
            wrist_distance = min(
                ((wx - box_center[0]) ** 2 + (wy - box_center[1]) ** 2) ** 0.5
                for wx, wy in valid_wrists
            )
            if wrist_distance <= body_height * 0.55:
                candidates.append((wrist_distance, person_index))
        return min(candidates)[1] if candidates else None

    def _capture_protocol_event(self, frame, source, poses, person_poses,
                                result, box_detection, box_person_index):
        if not self.protocol_enabled:
            if box_detection is None:
                self._protocol_captured = False
            return
        if box_detection is None:
            self._protocol_captured = False
            return
        if self._protocol_captured:
            return
        if box_person_index is None:
            self.set_status(
                "QR detectado; encuadra manos y tobillos junto a la caja.",
                "#ffb347",
            )
            return
        lines = ActivityLog.format_lines(result, person_poses, box_person_index)
        try:
            image_path, info_path = self.protocol_capture.save(
                frame, [person_poses[box_person_index]], lines, source,
                box_detection, person_index=box_person_index,
            )
        except Exception as error:
            self.set_status("No se pudo guardar Protocolo: {}".format(error), "#ff5555")
            return
        self._protocol_captured = True
        self.set_status(
            "Captura guardada: {} y {}".format(image_path.name, info_path.name),
            "#55dd77",
        )

    def process_frame(self, frame, source, live=False, write_log=True,
                      activity_logging=False):
        if not self.model_ready():
            return None

        try:
            result = self.detector.detect(frame)
            annotated = self.detector.annotate(
                frame, result, fill_enabled=self.fill_enabled,
                outline_enabled=self.outline_enabled,
            )
        except Exception as error:
            self.set_status("Error de inferencia YOLO: {}".format(error), "#ff5555")
            return None

        poses, person_poses, box_detection = self._update_posture(
            frame, result, force=not live
        )
        box_person_index = self._box_person_index(person_poses, box_detection)
        annotated = ErgonomicsService.annotate(annotated, poses)
        annotated = BoxQrRecognizer.annotate(annotated, box_detection)
        self.last_pose_assessments = poses
        self.last_box_detection = box_detection
        self._capture_protocol_event(frame, source, poses, person_poses,
                                     result, box_detection, box_person_index)

        self.last_result = result
        person_count = result.person_count if result.person_class_available else "N/D"
        with_helmet = "N/D" if result.people_with_helmet is None else result.people_with_helmet
        without_helmet = "N/D" if result.people_without_helmet is None else result.people_without_helmet
        with_vest = (
            sum(result.person_has_vest)
            if result.person_class_available and result.vest_class_available
            else "N/D"
        )
        self.result_label.config(
            text=(
                "Personas: {} | Con casco: {} | Sin casco: {}\n"
                "Con chaleco: {} | Caja QR: {} | Postura: {}"
            ).format(
                person_count, with_helmet, without_helmet, with_vest,
                "sí" if box_detection else "no",
                ", ".join(sorted({pose.posture for pose in poses})) if poses else "N/D",
            )
        )
        self.helmet_widget.update_counts(result.helmets, result.helmet_class_available)
        self.vest_widget.update_counts(result.vests, result.vest_class_available)
        self.show_frame(annotated)

        if write_log:
            warning = self.log_control.record(source, result, live=live)
            if warning:
                self.set_status(warning, "#ffb347")

        warnings = []
        if self.detector.model_warning:
            warnings.append(self.detector.model_warning)
        if self.pose_error:
            warnings.append("MediaPipe no disponible: {}".format(self.pose_error))
        if warnings:
            self.set_status(" | ".join(warnings), "#ffb347")

        if activity_logging:
            now = time.monotonic()
            if now - self._last_activity_time >= config.ACTIVITY_LOG_INTERVAL_SECONDS:
                self._last_activity_time = now
                lines = ActivityLog.format_lines(
                    result, person_poses, box_person_index
                )
                self._update_live_log(lines, source)
        return result

    def show_frame(self, frame):
        self._current_frame = frame.copy()
        self._render_current_frame()

    def _render_current_frame(self):
        if self._current_frame is None or not self.canvas.winfo_exists():
            return
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        if canvas_width <= 1 or canvas_height <= 1:
            return

        height, width = self._current_frame.shape[:2]
        scale = min(canvas_width / width, canvas_height / height)
        resized_width = max(1, int(width * scale))
        resized_height = max(1, int(height * scale))
        interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
        resized = cv2.resize(
            self._current_frame,
            (resized_width, resized_height),
            interpolation=interpolation,
        )
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        self._photo = ImageTk.PhotoImage(image=image)

        x = (canvas_width - resized_width) // 2
        y = (canvas_height - resized_height) // 2
        self.canvas.delete("all")
        self.canvas.create_image(x, y, anchor=tk.NW, image=self._photo)

    def run(self):
        self.root.mainloop()

    def shutdown_services(self):
        if self.pose_service is not None:
            self.pose_service.close()
            self.pose_service = None

    def close(self):
        if not self.running:
            return
        self.running = False
        self.shutdown_services()
        self.root.destroy()

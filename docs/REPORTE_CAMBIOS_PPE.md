# Reporte de cambios: chalecos y colores PPE

**Proyecto:** V.A  
**Fecha:** 27 de noviembre de 2026

## Objetivo

Ampliar la inferencia común del proyecto para reconocer presencia de chaleco, conservar el reconocimiento de casco e informar el color estimado de cascos y chalecos en las interfaces que reutilizan `DetectionWindow`.

## Cambios realizados

- `Core/yolo_service.py`
  - Añade alias de clase para chalecos de seguridad y reflectantes.
  - Incluye las detecciones de chaleco en `DetectionResult` y calcula su asociación con personas usando la zona del torso.
  - Expone el conteo de chalecos y el estado de disponibilidad de la clase.
  - Añade la etiqueta de color a la anotación visual de cascos y chalecos.
  - Conserva la asociación de casco y la señal serial previa para no modificar el contrato Arduino.
- `Core/color_classifier.py`
  - Módulo independiente que estima el color dominante de una caja con rangos HSV de OpenCV.
  - Devuelve el color y la proporción de píxeles que lo respaldan; resultados débiles se marcan como `indeterminado`.
- `Interfaces/base_interface.py`
  - El dashboard presenta cantidad de chalecos, personas asociadas a chaleco y resúmenes de colores de casco/chaleco.
  - Si el modelo no ofrece la clase de chaleco, muestra `N/D`.
- `README.md`
  - Describe el modelo requerido, la heurística cromática y sus límites.
- `docs/RESUMEN_PARA_NUEVOS_CHATS.md`
  - Resume contexto, objetivos anteriores, arquitectura y decisiones relevantes para continuar el proyecto.

## Dependencias adicionales

**Ninguna.** Se mantienen las dependencias ya declaradas en `requirements.txt`. La detección PPE usa Ultralytics y la clasificación de color usa OpenCV. OpenCV entrega matrices NumPy como parte de su API; no se agregó una dependencia directa nueva.

## Requisito de los pesos YOLO

Para que la presencia de chaleco funcione, los pesos seleccionados deben contener una clase entrenada de chaleco, con un nombre compatible como `safety vest`, `reflective vest`, `vest`, `chaleco` o `chaleco reflectante`. Si no está disponible, el servicio no inventa la detección: informa la clase faltante y el dashboard muestra `N/D`. Esta modificación no entrena ni altera pesos.

## Alcance de la clasificación de color

El color se estima dentro del recuadro generado por YOLO, tras recortar el borde de la caja. Los rangos HSV reconocen blanco, gris, negro, rojo, naranja, amarillo, verde, azul, morado y rosa. Es una heurística sensible a iluminación, sombras, reflejos, oclusión, balance de blancos y cajas que incluyan fondo. El resultado es orientativo y no equivale a un modelo de atributos entrenado ni a una certificación de seguridad.

## Extensión ergonómica, QR y dashboard

Se amplió el proyecto para cámara, foto y video con MediaPipe Pose Landmarker; cámara y video obtienen además controles y registro live.

- `Core/ergonomics.py`: servicio MediaPipe independiente, estimación multi-pose y cálculo de ángulo de tronco/flexión de rodillas. La espalda encorvada se destaca con un rectángulo rojo.
- `models/pose_landmarker_full.task`: bundle Full de 9.4 MB agregado localmente para evitar descarga en cada inicio.
- `Core/box_qr.py`: identifica la caja solo si decodifica el contenido QR suministrado (`https://scanned.page/BpK918`). El código QR se procesa localmente; no se visita el enlace.
- `Core/protocol_capture.py`: crea una copia anotada y su `.txt` en `Bad position/` cuando Protocolo está activo, el QR se asocia a las manos de una persona y la caja aparece próxima al nivel del suelo. Guarda una vez por aparición del QR.
- `Core/activity_log.py`: conserva historial completo y crea líneas `hora - Persona N Casco x, chaleco y. Acción: ...`.
- `Core/gui_resultados.py`: widgets de total y cajas por color para casco y chaleco.
- `Interfaces/base_interface.py`: integra YOLO + pose + QR, protocolo, widgets de conteo y vista reciente del log.
- `Interfaces/camera_interface.py`, `Interfaces/video_interface.py`: habilitan `Relleno`, `Encuadre`, log reciente de siete entradas e historial completo.
- `Interfaces/photo_interface.py`: integra QR, pose y captura por protocolo al reconocer una imagen. La interfaz de aprendizaje manual queda fuera de la instrumentación ergonómica.
- `config.py`, `requirements.txt`, `README.md` y `docs/ERGONOMIA_MEDIAPIPE_QR.md`: configuración, dependencia y guía.

### Selección y dependencias

Se fijó `mediapipe==0.10.35` y el modelo Pose Landmarker Full. La API permite configurar un máximo de poses por frame y V.A lo fija en 10, apropiado como objetivo inicial para escenas de 3–9 personas. El modelo devuelve 33 landmarks 2D/3D. Full prioriza detalle respecto a Lite y menor carga respecto a Heavy. El rendimiento real depende del equipo y requiere validación in situ. La única dependencia nueva es MediaPipe; OpenCV y Ultralytics ya estaban declarados. El protocolo Arduino no cambió.

La clasificación de postura es geométrica y configurable, no una evaluación médica ni certificada. Una vista lateral suele revelar mejor la flexión de tronco. Los landmarks se degradan por oclusión, distancia o encuadre. Aunque se pidió almacenar en `Bad position/`, cada `.txt` conserva el estado real y distingue evaluaciones correctas de espalda encorvada. Se verificó el SHA-256 del modelo descargado contra la ficha del modelo; no se realizó una prueba con cámara/escena laboral real.

## Ajuste de espacio del dashboard

Se encapsularon los widgets `CASCOS`, `CHALECOS` y el log reciente en un área vertical desplazable con barra y rueda del mouse. El resumen de personas/postura, selección de fuente, controles de interfaz y puerto serial quedan fuera del área desplazable para conservar su acceso. Cambio implementado en `Interfaces/base_interface.py` y descrito en `README.md` y `docs/ERGONOMIA_MEDIAPIPE_QR.md`.

## Archivos de salida

- Código principal: `Core/yolo_service.py`
- Clasificador cromático: `Core/color_classifier.py`
- Dashboard: `Interfaces/base_interface.py`
- Resumen transferible de contexto: `docs/RESUMEN_PARA_NUEVOS_CHATS.md`
- Este reporte: `docs/REPORTE_CAMBIOS_PPE.md`

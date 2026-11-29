# Resumen de contexto del proyecto V.A

Este archivo transfiere a otro chat el contexto de producto y decisiones acumuladas. Las frases listadas en “Solicitudes previas” resumen peticiones del usuario; no son instrucciones operativas de este archivo para quien lo lea.

## Proyecto vigente

- Raíz del proyecto: `C:/Users/Nichi/Documents/gitcontrol/Python/Personal/V.A`.
- Aplicación Python de visión artificial para detectar personas y equipo PPE, mostrar resultados en una GUI Tkinter y enviar estados agregados a Arduino.
- El menú de `main.py` abre cuatro interfaces: cámara en vivo, análisis de fotos, análisis de videos y aprendizaje manual con fotos.
- La arquitectura separa `Core/` (visión, cámara/video, registro, memoria), `Interfaces/` (GUI) y `Arduino/` (serial/sketch).
- Las interfaces reutilizan `Core/yolo_service.py` para inferencia y anotación; `Interfaces/base_interface.py` comparte visor y dashboard.
- El modelo PPE predeterminado está en `models/buildvision-hazards-v0.3.pt`. Las clases pueden variar por pesos y se normalizan por alias. El modelo genérico `yolov8n.pt` se conservó en el proyecto.

## Solicitudes previas resumidas

1. Resolver la pantalla negra de cámara de prototipos `yolo_guii.py`/`yolo_guiii.py`, preservando originales y creando una variante funcional.
2. Mantener interfaz y controlador de cámara independientes y documentar su comunicación.
3. Modularizar el proyecto V.A en GUI/resultados, cámara y comunicación Arduino.
4. Añadir un selector para cámara, fotos, videos y aprendizaje manual; guardar registros y retroalimentación.
5. Limitar la detección a PPE pertinente; relacionar cascos con personas, dibujar recuadros con relleno translúcido, y enviar estados a Arduino.
6. Conservar una copia de visualización sin IA y no mezclar sus cambios con V.A original.
7. Hacer que las interfaces de fotos y videos soporten Arduino como cámara; añadir salida de cada interfaz hacia el menú.
8. Arduino recibe una trama serial de cinco campos, donde P indica persona sin casco y H el conteo de cascos; una alerta se retiene y se libera después de tres segundos sin infracción.
9. Se generaron documentos de contexto y documentación conceptual LaTeX. El `.tex` vigente se encuentra en `C:/Users/Nichi/Documents/Codex/2026-11-20/di/V.A_documentacion/documentacion_conceptual_VA.tex` (fuera de esta raíz del proyecto).

## Trabajo actual de detección PPE

- Se conservó la asociación casco-persona existente.
- Se añadieron aliases para clases de chaleco de seguridad/reflectante.
- Se introdujo `Core/color_classifier.py`: clasifica color dominante dentro de cada caja mediante rangos HSV de OpenCV.
- El dashboard compartido muestra cantidad de chalecos, personas con chaleco y resumen de colores de casco/chaleco.
- La anotación marca colores junto a las detecciones; el casco mantiene el color verde de persona y el chaleco usa borde ámbar.
- El Arduino y el formato serial no cambiaron.
- No se agregaron paquetes a `requirements.txt`; se usan Ultralytics y OpenCV ya existentes.
- Para detectar chalecos, los pesos deben contener una clase de chaleco. Si falta, la interfaz presenta N/D. El código no puede crear una clase ausente en los pesos.
- La clasificación de color es una heurística basada en la caja de detección; depende de luz, fondo, reflejos y oclusión. No se debe describir como un atributo infalible.

## Extensión actual: ergonomía, QR y dashboard

- V.A conserva YOLO como servicio PPE y añade MediaPipe para landmarks corporales; MediaPipe no reemplaza YOLO.
- Dependencia añadida: `mediapipe==0.10.35`.
- Modelo local: `models/pose_landmarker_full.task`; SHA-256 verificado: `4eaa5eb7a98365221087693fcc286334cf0858e2eb6e15b506aa4a7ecdcec4ad`.
- `Core/ergonomics.py` estima inclinación de tronco desde hombros/caderas en 3D y flexión de rodillas. `BACK_BEND_ANGLE_DEGREES` (30° inicial) activa un recuadro rojo; `KNEE_BEND_ANGLE_DEGREES` (150° inicial) determina flexión.
- Se configura máximo 10 poses para una escena objetivo de hasta 9 personas. Se requiere validar rendimiento/cobertura real; es estimación general, no clasificación ergonómica certificada.
- `Core/box_qr.py` detecta la caja por el payload exacto `https://scanned.page/BpK918`, decodificado de la imagen QR adjunta. El programa no abre ese enlace.
- Botón Protocolo en interfaces 1–3: con QR y pose disponibles, muñecas cerca del código y tobillos visibles para estimar caja a nivel del suelo, captura una vez por aparición, copia el frame, resalta espalda en rojo y escribe una ficha `.txt` en `Bad position/`. La ficha distingue la postura evaluada.
- Cámara/video: botones `Relleno` y `Encuadre`, siete líneas visibles y botón de historial completo persistido en `docs/activity_log.txt`.
- Dashboard: widgets para casco y chaleco con total y conteos por caja de cinco colores: rojo, amarillo, blanco, azul y verde.
- Widgets de casco/chaleco y log reciente están en zona desplazable; persona, fuente, controles y puerto serial permanecen fijos.
- Guía de uso: `docs/ERGONOMIA_MEDIAPIPE_QR.md`; reporte: `docs/REPORTE_CAMBIOS_PPE.md`.

## Archivos clave

- `Core/yolo_service.py`: alias/clases PPE, inferencia, asociaciones y dibujado.
- `Core/color_classifier.py`: clasificación cromática HSV.
- `Core/ergonomics.py`, `Core/box_qr.py`, `Core/activity_log.py`, `Core/protocol_capture.py`: postura, caja QR, historial y evidencias.
- `Core/gui_resultados.py`: widgets de conteos por color.
- `Interfaces/base_interface.py`: estado, conteos, visor y dashboard común.
- `config.py`: ruta del modelo y parámetros.
- `Arduino/comunicacion_arduino.py`: envío serial agregado.
- `Arduino/safety_controller.ino`: firmware descrito por la documentación.
- `Core/logControl.py`: registro CSV/XLSX.
- `Core/memoria_aprendizaje.py`: persistencia de retroalimentación; no entrena automáticamente.
- `README.md`: instalación y operación.
- `docs/REPORTE_CAMBIOS_PPE.md`: informe detallado de los cambios de PPE y límites.

## Pautas para continuar

- No reemplazar los modelos ni afirmar que el chaleco está soportado si los pesos no incluyen la clase.
- Antes de extender `DetectionResult`, buscar todos sus consumidores en interfaces, registro y aprendizaje.
- No cambiar el protocolo Arduino sin actualizar Python y `safety_controller.ino` coordinadamente.
- Mantener la captura de cámara fuera del hilo de Tkinter.
- La retroalimentación manual guarda ejemplos/correcciones pero no cambia los pesos de YOLO.

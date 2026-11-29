# Ergonomía, MediaPipe y reconocimiento QR de caja

## Recomendación

V.A usa `mediapipe==0.10.35` con el bundle **Pose Landmarker Full**, almacenado en `models/pose_landmarker_full.task`. Pose Landmarker devuelve landmarks 2D y 3D de 33 puntos corporales; el nivel Full conserva más detalle que Lite sin elegir el bundle Heavy, que suele implicar más carga. Para una vista de 3 a 9 personas, la configuración permite solicitar hasta 10 poses (`POSE_MAX_PEOPLE=10`). El rendimiento y la recuperación de cada persona deben confirmarse con la cámara, distancia, iluminación y procesador/GPU reales.

Google documenta Pose Landmarker para imágenes, video y cámara y permite configurar el número máximo de poses. El bundle Full contiene coordenadas de cuerpo en imagen y coordenadas de mundo estimadas. El paquete se fija a una versión concreta para que la API Tasks usada por el programa no cambie de forma imprevista.

La recomendación concreta es `mediapipe==0.10.35`: PyPI publica wheel Windows x86-64 y clasifica esta versión para Python 3.9. PyPI también muestra una línea más nueva `1.x`; la mantengo fijada en 0.10.35 hasta adaptar y validar la API antes de actualizar. MediaPipe Solutions/Tasks continúa etiquetado como versión preliminar en la ficha del paquete, así que conviene conservar el pin y probar actualizaciones en una copia.

## Flujo de modelos

1. YOLO procesa el frame y detecta personas, cascos y chalecos con los pesos PPE configurados.
2. MediaPipe Pose Landmarker analiza el frame con `VIDEO` mode y puede producir varias poses. Su intervalo se limita mediante `POSE_PROCESS_INTERVAL_SECONDS` para que el esqueleto no se calcule en cada refresco de cámara.
3. Las poses se asocian a las cajas de persona mediante la posición del torso.
4. El eje entre el centro de hombros y el centro de caderas estima la inclinación del tronco. Con coordenadas 3D se considera la componente horizontal y de profundidad.
5. Si el ángulo supera `BACK_BEND_ANGLE_DEGREES` (30° por defecto), la zona del tronco se dibuja en rojo. En caso contrario se muestra una indicación neutral.
6. Para describir un levantamiento de caja, V.A combina el QR de caja con postura neutral y flexión de rodillas. El umbral de rodilla es `KNEE_BEND_ANGLE_DEGREES` (150°); la extensión completa mide aproximadamente 180°.

## Protocolo y evidencias

El botón **Protocolo** arma la captura. Se requiere el QR válido, una persona asociada por YOLO, muñeca(s) visibles cerca del QR y tobillos visibles para estimar que la caja está próxima al suelo. Entonces se guarda una captura por aparición del QR; al desaparecer y volver a verse, se puede crear otra. La imagen guardada es una copia del frame y resalta en rojo solo la zona de columna/espalda de la persona asociada. Junto a ella se crea un `.txt` con fecha, fuente, contenido QR, clasificación, ángulo, confianza, evaluación de rodillas y líneas de actividad. Sin tobillos o muñecas visibles no se afirma que se trate de un levantamiento desde el suelo.

Las evidencias se almacenan en `Bad position/`, tal como se solicitó. El texto conserva el resultado real (por ejemplo, `postura correcta`, `flexionar piernas` o `espalda encorvada`) para que la carpeta no implique que cada captura sea una infracción.

El QR entregado decodifica exactamente a:

```text
https://scanned.page/BpK918
```

El valor esperado está en `BOX_QR_PAYLOAD`. El reconocimiento es local mediante `cv2.QRCodeDetector`; no abre el enlace ni requiere internet en tiempo de ejecución.
El recuadro detectado representa la posición del QR usado como marcador de la caja; no es una segmentación de la geometría completa de la caja. Para obtener el perímetro real se necesitaría otra clase/modelo de caja o una técnica de segmentación.

## Dashboard, controles y registro

- Los widgets `CASCOS` y `CHALECOS` muestran el total y cajas por color rojo, amarillo, blanco, azul y verde, según el diseño de referencia.
- Los dos widgets y el log reciente viven en un panel vertical desplazable por barra y rueda. El resumen de personas, fuente, controles y conexión serial queda fijo y accesible.
- Cámara y video tienen interruptores independientes `Relleno` y `Encuadre` para las cajas YOLO.
- Cámara y video muestran como máximo siete líneas recientes. Cada fila incluye hora, número local de persona, presencia de casco/chaleco y acción/postura.
- El botón `Log — historial completo` abre `docs/activity_log.txt`, que conserva todas las muestras añadidas a los intervalos configurados.
- Los registros enumeran personas en cada muestra; no mantienen una identidad estable entre frames.

## Dependencia e instalación

`requirements.txt` fija la dependencia nueva:

```text
mediapipe==0.10.35
```

El modelo Full está incluido en `models/pose_landmarker_full.task` (9,398,198 bytes, SHA-256 `4eaa5eb7a98365221087693fcc286334cf0858e2eb6e15b506aa4a7ecdcec4ad`). Para reconstruir el entorno:

```powershell
python -m pip install -r requirements.txt
```

## Umbrales configurables

| Variable | Valor inicial | Función |
| --- | ---: | --- |
| `POSE_MAX_PEOPLE` | 10 | Límite configurado de poses por frame. |
| `POSE_DETECTION_CONFIDENCE` | 0.5 | Confianza de detección de pose. |
| `POSE_PRESENCE_CONFIDENCE` | 0.5 | Confianza de presencia de pose. |
| `POSE_TRACKING_CONFIDENCE` | 0.5 | Confianza de seguimiento. |
| `POSE_MIN_VISIBILITY` | 0.45 | Visibilidad mínima de hombros/caderas/rodillas. |
| `POSE_PROCESS_INTERVAL_SECONDS` | 0.10 | Intervalo entre inferencias de postura. |
| `BACK_BEND_ANGLE_DEGREES` | 30 | Umbral para marcar espalda encorvada. |
| `KNEE_BEND_ANGLE_DEGREES` | 150 | Umbral para considerar rodillas flexionadas. |
| `BOX_QR_PAYLOAD` | `https://scanned.page/BpK918` | Contenido exacto que identifica la caja. |
| `ACTIVITY_LOG_INTERVAL_SECONDS` | 2 | Frecuencia de las filas de actividad live. |

## Límites de interpretación

La estimación requiere que hombros, caderas, rodillas, tobillos y muñecas sean visibles; objetos, otras personas, ropa suelta, encuadre y oclusión alteran los puntos. La vista lateral permite observar mejor la flexión hacia delante. La cámara frontal puede ocultar esa inclinación incluso cuando el modelo predice profundidad. Aunque la API permite configurar varias poses, el bundle Full es un estimador general que no está ajustado específicamente para escenas laborales densas ni para ergonomía o certificación de levantamiento de cargas. Los umbrales son ajustables y deben validarse con especialistas y grabaciones controladas antes de usarse en decisiones de seguridad.

## Fuentes complementarias

- [Google AI Edge: Pose Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker?tab=Python)
- [LiteRT Community: MediaPipe Pose Landmarker Full, modelo y ficha](https://huggingface.co/litert-community/MediaPipe-PoseLandmarker-Full)
- [PyPI: MediaPipe 0.10.35](https://pypi.org/project/mediapipe/0.10.35/)

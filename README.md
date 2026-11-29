# V.A — detección de equipo de protección

La aplicación tiene un menú de backend que elige qué interfaz gráfica abrir:

1. Cámara en vivo.
2. Evaluación de fotos.
3. Evaluación de videos.
4. Aprendizaje manual con fotos.
Arranca con python main.py. Las ventanas abren maximizadas y no se pueden redimensionar arrastrando el borde. El botón **Escalar ventana** vuelve a maximizar y reajusta el visor; **Dashboard** muestra u oculta el panel lateral. Al pulsar **Salir al menú** o cerrar la ventana, la interfaz se cierra y el menú vuelve a aparecer.


# Versiones
## VA_v1
Integración de reconocimiento de objetos por YOLO, desarrollo de primeras pruebas y test, comprensión de la libreria YOLO

## VA_v2 
Especificación de los objetos limites para reconocer - Personas, Cascos. Fallo en identificación de cascos de seguridad. 

## VA_v3 
Integración primera interfaz con dashboard mostrando el conteo de objetos y personas reconocidos.

## VA_v4 
Integración del modelo constructelligence/construction-site-safety-hazards para el reconocimiento de los cascos y chalecos (EPP). Modelo pre-entrenado en internet.
Se implementan 3 interfaces para uso de Cámara, Videos e Imagenes como prueba por ausencia de EPP físico. Se realizarán pruebas usando archivos de galeria

## VA_v5 
Mejora de la interfaz, conteo d ecascos, perosnas, estilizar, corregir errores de apretura de archivos. 

## VA_v6 (WIP) 
Se integrará la libreria MediaPipe para el reconocimiento de articulaciones de las personas tal que podamos "trackear" sus posiciones y movimientos.
Esto para realizar análisis de ergonometria y corregir movimientos perjudiciales para los trabajadores en la actividad especifica de levantamiento de una caja
### Va_V6.5 (futura) Incluye y finaliza la integración de un código QR que identifique como la caja que el operador levantará 

## VA_v7 (futura)
Integración del reconocimiento de pallets, posiciones y orden para el momento de realización de descarga de equipo. 

## VA_v8 (futura) 
Espacio disponible para futuros cambios


## Arquitectura

- main.py: menú backend; importa solo la interfaz seleccionada.
- Core/yolo_service.py: inferencia compartida; filtra persona, casco y chaleco, relaciona equipo con personas y dibuja las detecciones.
- Core/color_classifier.py: estima el color dominante de las cajas de cascos y chalecos con OpenCV HSV.
- Core/ergonomics.py: ejecuta MediaPipe Pose Landmarker y estima alineación del tronco y flexión de rodillas.
- Core/box_qr.py: reconoce la caja por el contenido QR validado.
- Core/activity_log.py: conserva el historial textual completo de cámara y video.
- Core/protocol_capture.py: guarda capturas de evaluación y su ficha `.txt`.
- Core/camara.py: captura en vivo independiente.
- Core/video_source.py: lectura de archivos de video.
- Arduino/comunicacion_arduino.py: comunicación serial existente.
- Interfaces/arduino_status.py: puente reutilizable de estado y conteos desde cada GUI hacia Arduino.
- Interfaces/base_interface.py: dashboard lateral, visor centrado y escalado proporcional.
- Core/logControl.py: registro CSV y libro Excel.
- Core/memoria_aprendizaje.py: guarda ejemplos de foto y conteos corregidos en Memoria.
- Interfaces/: cámara, fotos, videos, aprendizaje manual y componentes comunes.

## Asociación de casco

Un casco se asigna como máximo a una persona. Se considera asociado cuando el centro del recuadro del casco cae en la zona superior del recuadro de esa persona. La GUI muestra personas con casco y sin casco, sin rastrear identidades entre frames.

Los recuadros de casco usan el mismo verde que los de persona. Los chalecos tienen un borde ámbar. Las etiquetas muestran el color estimado. Cuando una persona no tiene casco asociado, se dibuja además un recuadro rojo alrededor de la zona estimada de su cabeza.

El modelo predeterminado es `models/buildvision-hazards-v0.3.pt`, un modelo ajustado para seguridad en construcción. El servicio filtra las predicciones para persona, casco y chaleco. El modelo original `yolov8n.pt` se conserva. Puedes seleccionar otros pesos con la variable `YOLO_MODEL`; se requiere que incluyan las clases PPE que quieras contar.

Los pesos proceden de [Constructelligence — Construction Site Safety Hazards](https://huggingface.co/constructelligence/construction-site-safety-hazards) y se distribuyen bajo licencia AGPL-3.0. El servicio reconoce variantes de nombres como `safety vest`, `reflective vest`, `hardhat` y `helmet`. Si los pesos elegidos no contienen una clase de chaleco, la interfaz muestra `N/D` y el servicio avisa que esa clase no está disponible. Para detectar chalecos se requieren pesos entrenados con esa clase; el cambio de código no crea esa capacidad en un modelo que carezca de ella.

La clasificación cromática es una estimación del color dominante de los píxeles dentro de cada caja detectada. Usa HSV de OpenCV y no incorpora dependencias adicionales. Puede devolver blanco, gris, negro, rojo, naranja, amarillo, verde, azul, morado, rosa o indeterminado. Luz, reflejos, fondos incluidos en la caja, prendas parcialmente ocultas y colores cercanos pueden alterar el resultado; no reemplaza un clasificador de atributos entrenado.

El relleno usa el mismo color del borde con opacidad configurable por BOX_FILL_ALPHA, por defecto 0.15. El contorno es de 1 píxel por defecto y se configura mediante BOX_LINE_THICKNESS. Cámara y video tienen interruptores separados para relleno y encuadre.

## Postura ergonómica y caja con QR

Las interfaces 1, 2 y 3 reutilizan YOLO para PPE y MediaPipe Pose Landmarker como segundo modelo para localizar articulaciones. Se recomienda **MediaPipe 0.10.35 con el modelo Pose Landmarker Full**: ofrece 33 puntos 2D/3D y es una opción intermedia entre velocidad y detalle. V.A solicita hasta 10 personas para abarcar grupos de 3 a 9; el rendimiento real depende de la CPU/GPU, resolución y oclusiones. Para análisis más fiable, coloca la cámara lateral a la persona y ajusta los umbrales con levantamientos reales supervisados.

El ángulo de tronco se estima con hombros y caderas en 3D; un valor de 30 grados o más marca la espalda encorvada y dibuja un recuadro rojo sobre la zona. La postura de levantamiento se muestra como correcta cuando la espalda se mantiene dentro del umbral y las rodillas están flexionadas. Es una heurística de visión 2D/3D, no una evaluación médica ni una medición certificada de riesgo.

El botón **Protocolo** se activa en las interfaces 1–3. Cuando el QR está próximo a las manos y a la altura de los tobillos de una persona con pose visible, guarda una sola imagen por aparición del QR en `Bad position/`, resalta su columna en rojo y crea un `.txt` con hora, origen, contenido QR, ángulos, estado de postura y registro de personas. El QR de esta caja contiene `https://scanned.page/BpK918`; el valor se puede cambiar mediante `BOX_QR_PAYLOAD`.

Cámara y video muestran las últimas siete entradas de actividad; el botón **Log — historial completo** abre el historial persistente `docs/activity_log.txt`. Cada muestra contiene hora, número de persona, presencia de casco/chaleco y acción/postura. Los contadores de cascos y chalecos junto con el log reciente están dentro de una zona desplazable del dashboard; personas, fuente, controles y puerto serial permanecen fijos. Se desplaza con la rueda del mouse o la barra vertical.

## Arduino en las interfaces

Las interfaces de cámara, fotos y videos muestran el estado de la conexión y reutilizan `ArduinoStatus` para enviar el estado con el protocolo serial existente. La interfaz de cámara publica el estado de cada frame procesado; la de fotos actualiza el estado cuando se presiona **Reconocer**; la de videos lo actualiza a medida que se procesan los frames. `ArduinoCommunicator` envía el último conjunto de valores cada segundo por defecto. El puerto se puede seleccionar desde el bloque **Puerto serial** del dashboard; usa **Conectar puerto** para aplicar el cambio.

La posición `P` es una bandera: `1` cuando hay al menos una persona sin casco y `0` cuando no se detectan infracciones. `H` contiene el número de cascos; `C`, `L` y `U` se mantienen en cero. Si el modelo no tiene ambas clases, no se envía una comparación inválida. Al cerrar cada ventana se detiene su comunicación serial.

En el sketch `Arduino/safety_controller.ino`, el LED del pin 13 indica la bandera de persona sin casco y la alerta se mantiene hasta recibir 3 segundos continuos sin infracciones. La lectura serial no se bloquea durante ese intervalo, por lo que se siguen procesando las tramas periódicas.

## Registro

Core/logControl.py mantiene:

- docs/helmet_detection_log.csv
- docs/helmet_detection_log.xlsx

Cada fila guarda hora local, fuente, cantidad de personas y cascos, cuántas personas tienen casco y cuántas no. Cámara y video registran una muestra cada LOG_INTERVAL_SECONDS segundos, por defecto 2. Las fotos se registran una vez por selección e inferencia. Los conteos se agregan por frame y no incluyen nombres ni identificadores de personas. El registro se pausa hasta que el modelo incluya ambas clases, para no anotar personas sin casco cuando el modelo no puede detectar cascos.

## Aprendizaje manual

La interfaz 4 permite seleccionar una foto y presionar Reconocer. Luego pregunta si los resultados fueron correctos. Si no, pide elegir si falló el conteo de personas o de cascos y solicita el conteo correcto.

La retroalimentación se guarda en Memoria/retroalimentacion.jsonl junto con una copia normalizada de la imagen en Memoria/imagenes_criterio. No se guardan identidades ni se hace reconocimiento facial. Los ejemplos quedan disponibles para revisión o entrenamiento posterior; guardar una corrección no modifica automáticamente los pesos YOLO.

## Configuración

Desde PowerShell:

    $env:YOLO_MODEL = "ruta\al\modelo_persona_casco.pt"  # opcional; por defecto usa el modelo PPE incluido
    $env:ARDUINO_PORT = "COM9"
    $env:LOG_INTERVAL_SECONDS = "2"
    $env:POSE_MAX_PEOPLE = "10"
    $env:BACK_BEND_ANGLE_DEGREES = "30"
    python main.py

También se pueden cambiar en config.py el índice de cámara, resolución, umbral de confianza, opacidad y frecuencia del registro. Para silenciar el Arduino, configura un puerto que no exista; las interfaces de cámara, fotos y videos siguen funcionando y muestran el estado de conexión en su ventana.

El módulo Arduino conserva el formato serial de cinco posiciones existente. Persona y casco ocupan las posiciones P y H; los campos de celular, laptop y paraguas permanecen en cero.

## Instalación

Python 3.9 o posterior:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

Tkinter suele venir incluido con Python para Windows. El archivo del modelo MediaPipe está incluido en `models/pose_landmarker_full.task`.

## Dependencias adicionales

Se añadió `mediapipe==0.10.35` para la estimación de postura. El reconocimiento QR y el color HSV usan OpenCV, ya declarado en `requirements.txt`. Consulta `docs/ERGONOMIA_MEDIAPIPE_QR.md` y `docs/REPORTE_CAMBIOS_PPE.md` para configuración, fuentes y limitaciones.

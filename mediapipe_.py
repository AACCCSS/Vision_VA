import cv2
import mediapipe as mp

VIDEO_PATH = r"C:\Users\Nichi\Documents\gitcontrol\Python\Personal\IA-Vision\Sandbox\Video\HelmetSample.mp4"

# Diagnóstico
cap = cv2.VideoCapture(VIDEO_PATH)
print("¿Se abrió el video?", cap.isOpened())
print("FPS:", cap.get(cv2.CAP_PROP_FPS))
print("Frames totales:", cap.get(cv2.CAP_PROP_FRAME_COUNT))
print("Ancho:", cap.get(cv2.CAP_PROP_FRAME_WIDTH))
print("Alto:", cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    enable_segmentation=False,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

frame_count = 0
detections = 0

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        print("🔄 Reiniciando video...")
        continue

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(rgb_frame)

    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            frame,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style()
        )
        detections += 1

    cv2.imshow("Pose Tracker", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    frame_count += 1

pose.close()
cap.release()
cv2.destroyAllWindows()

print(f"✅ Frames procesados: {frame_count}")
print(f"✅ Detecciones de pose: {detections}")

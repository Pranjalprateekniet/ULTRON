"""
ULTRON Face Detection Module
==============================
Detects faces using MediaPipe Face Detection.
Can be used for user presence detection and identity awareness.
"""

import cv2
import mediapipe as mp

mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils


def detect_faces_live(callback=None) -> None:
    """
    Start a live webcam face detection loop.

    Args:
        callback: Optional function called with (num_faces: int) each frame.
    """
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[FACE] ERROR: Cannot open webcam.")
        return

    print("[FACE] Scanning for human presence...")
    print("[FACE] Press 'q' to stop.")

    with mp_face_detection.FaceDetection(
        model_selection=0,
        min_detection_confidence=0.6,
    ) as face_det:

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_det.process(rgb)

            num_faces = 0
            if results.detections:
                num_faces = len(results.detections)
                for detection in results.detections:
                    mp_drawing.draw_detection(frame, detection)

            if callback:
                callback(num_faces)

            label = f"Faces: {num_faces}"
            cv2.putText(
                frame, label, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 100, 0), 2,
            )

            cv2.imshow("ULTRON - Face Detection", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("[FACE] Face detection stopped.")


def check_face_present() -> bool:
    """
    One-shot check: is a face visible in the current webcam frame?

    Returns:
        True if at least one face detected, False otherwise.
    """
    cap = cv2.VideoCapture(0)
    found = False

    if not cap.isOpened():
        return False

    with mp_face_detection.FaceDetection(
        model_selection=0,
        min_detection_confidence=0.6,
    ) as face_det:
        ret, frame = cap.read()
        if ret:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_det.process(rgb)
            found = results.detections is not None and len(results.detections) > 0

    cap.release()
    return found


if __name__ == "__main__":
    if check_face_present():
        print("[FACE] A human has been detected. How... predictable.")
    else:
        print("[FACE] No humans detected. Finally, some peace.")
    detect_faces_live()

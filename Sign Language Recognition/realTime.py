import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import torch
import pandas as pd
import numpy as np
from CNNModel import CNNModel
import math

# -----------------------------
# Model loading
# -----------------------------
model = CNNModel()
model.load_state_dict(torch.load("CNN_model_alphabet_SIBI.pth", map_location="cpu"))
# model.load_state_dict(torch.load("CNN_model_number_SIBI.pth", map_location="cpu"))
model.eval()

# -----------------------------
# Video capture
# -----------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Unable to open camera")

# Estimate FPS; if unavailable, default to 30
fps = cap.get(cv2.CAP_PROP_FPS)
if not fps or math.isnan(fps) or fps <= 1:
    fps = 30.0
frame_idx = 0

# -----------------------------
# MediaPipe Hand Landmarker (VIDEO mode)
# Ensure hand_landmarker.task is present in the working directory
# -----------------------------
base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2,
    min_hand_detection_confidence=0.2,
    running_mode=vision.RunningMode.VIDEO  # critical for detect_for_video
)
handDetector = vision.HandLandmarker.create_from_options(options)

# -----------------------------
# Classes
# -----------------------------
classes = {
    'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7,
    'I': 8, 'J': 9, 'K': 10, 'L': 11, 'M': 12, 'N': 13, 'O': 14,
    'P': 15, 'Q': 16, 'R': 17, 'S': 18, 'T': 19, 'U': 20, 'V': 21,
    'W': 22, 'X': 23, 'Y': 24, 'Z': 25
}

# Reverse map for display
idx_to_char = {v: k for k, v in classes.items()}

# -----------------------------
# Main loop
# -----------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    height, width, _ = frame.shape

    # Convert BGR->RGB for MediaPipe
    frameRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Convert to MediaPipe Image
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frameRGB)

    # Monotonic timestamp in ms for VIDEO mode
    timestamp_ms = int((frame_idx / fps) * 1000)
    frame_idx += 1

    # Detect hands
    result = handDetector.detect_for_video(mp_image, timestamp_ms)

    coordinates = []
    x_Coordinates, y_Coordinates, z_Coordinates = [], [], []

    # result.hand_landmarks: list of hands; each hand is a list of 21 landmarks
    if result and result.hand_landmarks:
        for handLandmarks in result.hand_landmarks:
            data = {}

            # Collect raw landmark coordinates
            for i, lm in enumerate(handLandmarks):
                x_Coordinates.append(lm.x)
                y_Coordinates.append(lm.y)
                z_Coordinates.append(lm.z)

            # Min-Max normalization (relative to min per axis)
            min_x = min(x_Coordinates) if x_Coordinates else 0.0
            min_y = min(y_Coordinates) if y_Coordinates else 0.0
            min_z = min(z_Coordinates) if z_Coordinates else 0.0

            for i, lm in enumerate(handLandmarks):
                data[f'lm{i}_x'] = lm.x - min_x
                data[f'lm{i}_y'] = lm.y - min_y
                data[f'lm{i}_z'] = lm.z - min_z

            coordinates.append(data)

        # Bounding box (based on normalized coords scaled to image)
        if x_Coordinates and y_Coordinates:
            x1 = max(0, int(min(x_Coordinates) * width) - 10)
            y1 = max(0, int(min(y_Coordinates) * height) - 10)
            x2 = min(width - 1, int(max(x_Coordinates) * width) - 10)
            y2 = min(height - 1, int(max(y_Coordinates) * height) - 10)
        else:
            x1 = y1 = x2 = y2 = 0

        # Prepare input tensor for CNN: (batch, 63, 1) for 21 landmarks * 3 axes
        if coordinates:
            df = pd.DataFrame(coordinates)
            np_coords = np.reshape(df.values, (df.shape[0], 63, 1))
            tensor_coords = torch.from_numpy(np_coords).float()

            # Predict
            with torch.no_grad():
                outputs = model(tensor_coords)
                _, predicted = torch.max(outputs.data, 1)
                predictions = predicted.cpu().numpy()

            # Map to character
            pred_idx = int(predictions[0])
            predicted_character = idx_to_char.get(pred_idx, "?")

            # Draw bounding box and prediction
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 0), 4)
            cv2.putText(frame, predicted_character, (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 0), 3, cv2.LINE_AA)

        # Optional: draw landmark points (simple visualization)
        # Note: the new Tasks API doesn't provide drawing_utils; we draw circles manually.
        for handLandmarks in result.hand_landmarks:
            for lm in handLandmarks:
                cx, cy = int(lm.x * width), int(lm.y * height)
                cv2.circle(frame, (cx, cy), 3, (0, 255, 0), -1)

    # Show the frame
    cv2.imshow('frame', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()

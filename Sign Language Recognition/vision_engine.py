import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import torch
import pandas as pd
import numpy as np
from CNNModel import CNNModel
import math
import threading
import time

class VisionEngine:
    def __init__(self, model_path="CNN_model_alphabet_SIBI.pth", task_path="hand_landmarker.task"):
        self.model = CNNModel()
        self.model.load_state_dict(torch.load(model_path, map_location="cpu"))
        self.model.eval()
        
        self.base_options = python.BaseOptions(model_asset_path=task_path)
        self.options = vision.HandLandmarkerOptions(
            base_options=self.base_options,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            running_mode=vision.RunningMode.VIDEO
        )
        self.handDetector = vision.HandLandmarker.create_from_options(self.options)
        
        self.idx_to_char = {
            0: 'A', 1: 'B', 2: 'C', 3: 'D', 4: 'E', 5: 'F', 6: 'G', 7: 'H',
            8: 'I', 9: 'J', 10: 'K', 11: 'L', 12: 'M', 13: 'N', 14: 'O',
            15: 'P', 16: 'Q', 17: 'R', 18: 'S', 19: 'T', 20: 'U', 21: 'V',
            22: 'W', 23: 'X', 24: 'Y', 25: 'Z'
        }
        
        self.running = False
        self.last_prediction = None
        self.prediction_count = 0
        self.STABILITY_THRESHOLD = 15 # Frames needed for a valid sign
        
    def process_frame(self, frame, timestamp_ms):
        frameRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frameRGB)
        result = self.handDetector.detect_for_video(mp_image, timestamp_ms)
        
        predicted_char = None
        
        if result and result.hand_landmarks:
            for handLandmarks in result.hand_landmarks:
                coordinates = []
                x_coords, y_coords, z_coords = [], [], []
                
                for lm in handLandmarks:
                    x_coords.append(lm.x)
                    y_coords.append(lm.y)
                    z_coords.append(lm.z)
                
                min_x, min_y, min_z = min(x_coords), min(y_coords), min(z_coords)
                data = {}
                for i, lm in enumerate(handLandmarks):
                    data[f'lm{i}_x'] = lm.x - min_x
                    data[f'lm{i}_y'] = lm.y - min_y
                    data[f'lm{i}_z'] = lm.z - min_z
                coordinates.append(data)
                
                df = pd.DataFrame(coordinates)
                np_coords = np.reshape(df.values, (df.shape[0], 63, 1))
                tensor_coords = torch.from_numpy(np_coords).float()
                
                with torch.no_grad():
                    outputs = self.model(tensor_coords)
                    _, predicted = torch.max(outputs.data, 1)
                    idx = int(predicted.cpu().numpy()[0])
                    predicted_char = self.idx_to_char.get(idx)
                    
        return predicted_char, result

    def get_stable_sign(self, current_sign):
        if current_sign is None:
            self.prediction_count = 0
            self.last_prediction = None
            return None
            
        if current_sign == self.last_prediction:
            self.prediction_count += 1
        else:
            self.last_prediction = current_sign
            self.prediction_count = 1
            
        if self.prediction_count >= self.STABILITY_THRESHOLD:
            self.prediction_count = 0 # Reset after detection
            return current_sign
        return None

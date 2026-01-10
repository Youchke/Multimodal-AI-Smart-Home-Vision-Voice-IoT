import sys
import os
import cv2
import time
import threading
from dotenv import load_dotenv

load_dotenv()

# Add directories to path to allow cross-imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'Sign Language Recognition')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'voice_iot_mvp')))

from vision_engine import VisionEngine
from graph import run_agent
from audio import listen
from speech_manager import say

# Mapping Signs to Intentions
SIGN_TO_TEXT = {
    'A': "Allume la lumière",
    'E': "Éteins la lumière",
    'O': "Ouvre la porte",
    'C': "Ferme la porte",
    'T': "Quelle est la température ?"
}

def voice_thread():
    """Background thread to listen for voice commands."""
    print("[Voice] Thread d'écoute vocale démarré.")
    while True:
        try:
            text = listen()
            if text:
                print(f"[Voice] Commande reçue : {text}")
                reply = run_agent(text)
                print(f"[Voice] Agent : {reply}")
                say(reply)
        except Exception as e:
            print(f"[Voice] Erreur thread vocal : {e}")
            time.sleep(1)

def multimodal_loop():
    print("--- Démarrage du Système Multimodal ---")
    print("Signes reconnus : A (Allumer), E (Éteindre), O (Ouvrir), C (Ferme), T (Température)")
    
    # Start the voice thread
    v_thread = threading.Thread(target=voice_thread, daemon=True)
    v_thread.start()
    
    # Paths for model and task
    slr_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'Sign Language Recognition'))
    model_path = os.path.join(slr_dir, "CNN_model_alphabet_SIBI.pth")
    task_path = os.path.join(slr_dir, "hand_landmarker.task")
    
    engine = VisionEngine(model_path=model_path, task_path=task_path)
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Erreur: Impossible d'ouvrir la caméra")
        return

    frame_idx = 0
    fps = 30.0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        timestamp_ms = int((frame_idx / fps) * 1000)
        frame_idx += 1
        
        predicted_char, result = engine.process_frame(frame, timestamp_ms)
        stable_sign = engine.get_stable_sign(predicted_char)
        
        if stable_sign:
            print(f"Signe détecté : {stable_sign}")
            command = SIGN_TO_TEXT.get(stable_sign)
            if command:
                print(f"Action : {command}")
                # Execute action via the agent
                reply = run_agent(command)
                print(f"Agent : {reply}")
                # Confirm via voice (thread-safe)
                say(reply)

        # Visual feedback
        if predicted_char:
            cv2.putText(frame, f"Sign: {predicted_char}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        cv2.imshow('Multimodal Assistant (Press Q to quit)', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    multimodal_loop()

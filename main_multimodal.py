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
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'Audio_Project')))

from vision_engine import VisionEngine
from graph import run_agent
from audio import listen
from speech_manager import say
from speaker_unlock import verify_voice_from_wav_bytes
import io

from dashboard_manager import dashboard_manager
from dashboard_server import start_server, set_current_frame
import asyncio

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
            text, audio_data = listen()
            if text and audio_data:
                print(f"[Voice] Commande reçue : {text}")
                
                # Verify Speaker
                wav_bytes = audio_data.get_wav_data(convert_rate=16000, convert_width=2)
                wav_stream = io.BytesIO(wav_bytes)
                
                is_verified, score = verify_voice_from_wav_bytes(wav_bytes)
                print(f"[Voice] Verification Score: {score:.2f} (Accepted: {is_verified})")
                
                if is_verified:
                    dashboard_manager.update_state("is_verified", True)
                    dashboard_manager.add_log("Vocal", f"Commande : {text}")
                    reply = run_agent(text)
                    print(f"[Voice] Agent : {reply}")
                    say(reply)
                else:
                    dashboard_manager.update_state("is_verified", False)
                    dashboard_manager.add_log("Vocal", "Accès refusé (Locuteur inconnu)")
                    print("[Voice] Accès refusé : Locuteur non reconnu.")
                    say("Voix non reconnue, qui êtes vous ?")
            elif text:
                # Text detected but no audio data? Unlikely with current listen() but fallback
                pass
                
        except Exception as e:
            print(f"[Voice] Erreur thread vocal : {e}")
            time.sleep(1)

def run_server_thread():
    """Run the FastAPI server in a separate thread."""
    print("[Dashboard] Démarrage du serveur sur http://localhost:8000/dashboard")
    asyncio.run(start_server())

def multimodal_loop():
    print("--- Démarrage du Système Multimodal ---")
    print("Signes reconnus : A (Allumer), E (Éteindre), O (Ouvrir), C (Ferme), T (Température)")
    
    # Start the voice thread
    v_thread = threading.Thread(target=voice_thread, daemon=True)
    v_thread.start()
    
    # Start the dashboard server thread
    d_thread = threading.Thread(target=run_server_thread, daemon=True)
    d_thread.start()
    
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
        
        # Update MJPEG stream
        set_current_frame(frame)
        
        predicted_char, result = engine.process_frame(frame, timestamp_ms)
        stable_sign = engine.get_stable_sign(predicted_char)
        
        if stable_sign:
            print(f"Signe détecté : {stable_sign}")
            dashboard_manager.update_state("last_sign", stable_sign)
            command = SIGN_TO_TEXT.get(stable_sign)
            if command:
                print(f"Action : {command}")
                dashboard_manager.add_log("Vision", f"Signe {stable_sign} -> {command}")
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

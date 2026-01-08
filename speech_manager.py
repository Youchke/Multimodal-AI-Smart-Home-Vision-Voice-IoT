import queue
import threading
from audio import speak as audio_speak

_speech_queue = queue.Queue()

def _speech_worker():
    while True:
        text = _speech_queue.get()
        if text is None:
            break
        try:
            audio_speak(text)
        except Exception as e:
            print(f"[SpeechWorker] Erreur : {e}")
        _speech_queue.task_done()

# Start the worker thread
_worker_thread = threading.Thread(target=_speech_worker, daemon=True)
_worker_thread.start()

def say(text):
    """Add text to the speech queue (thread-safe)."""
    _speech_queue.put(text)

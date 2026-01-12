import speech_recognition as sr
import pyttsx3

recognizer = sr.Recognizer()
engine = pyttsx3.init()


def _set_french_voice():
    """Select a French TTS voice if available."""
    for voice in engine.getProperty("voices"):
        name = voice.name.lower()
        lang = "".join(voice.languages).lower() if voice.languages else ""
        if "fr" in name or "fr" in lang:
            engine.setProperty("voice", voice.id)
            break


_set_french_voice()


def listen():
    """Capture voice input and transcribe to text (French).
    Returns:
        (text, audio_data): text is the transcribed string, audio_data is the raw AudioData object.
    """
    with sr.Microphone() as source:
        print("[Audio] Ecoute...")
        audio = recognizer.listen(source)
    try:
        text = recognizer.recognize_google(audio, language="fr-FR")
        print(f"[Audio] Utilisateur : {text}")
        return text, audio
    except Exception as exc:
        print(f"[Audio] Erreur de reconnaissance : {exc}")
        return "", None


def speak(text: str):
    """Say text aloud and echo to console."""
    global engine
    print(f"[Assistant] {text}")
    try:
        engine.say(str(text))
        engine.runAndWait()
    except Exception as exc:
        # Re-initialise the engine once in case of driver glitches.
        print(f"[Audio] Erreur TTS, reinitialisation du moteur ({exc})")
        try:
            engine.stop()
        except Exception:
            pass
        engine = pyttsx3.init()
        _set_french_voice()
        try:
            engine.say(str(text))
            engine.runAndWait()
        except Exception as exc2:
            print(f"[Audio] Echec TTS apres reinit: {exc2}")

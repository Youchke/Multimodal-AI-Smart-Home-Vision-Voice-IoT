import os
import torch
import soundfile as sf
import numpy as np
import tempfile
from speechbrain.inference import SpeakerRecognition

# ✅ BASE DIR (OBLIGATOIRE)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

VOICE_FILES = [
    os.path.join(BASE_DIR, "voice1.wav"),
    os.path.join(BASE_DIR, "voice2.wav"),
    os.path.join(BASE_DIR, "voice3.wav"),
]

verification = SpeakerRecognition.from_hparams(
    source="speechbrain/spkrec-ecapa-voxceleb",
    savedir=os.path.join(BASE_DIR, "pretrained_model")
)

def load_audio(file, target_sr=16000):
    audio, sr = sf.read(file)
    waveform = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)
    if sr != target_sr:
        import torchaudio
        waveform = torchaudio.functional.resample(waveform, sr, target_sr)
    return waveform

def get_embedding(file):
    waveform = load_audio(file, 16000)
    with torch.inference_mode():
        emb = verification.encode_batch(waveform)
    emb = emb.squeeze().numpy()
    return emb / np.linalg.norm(emb)

# 🔐 Enrollment
your_embs = [get_embedding(f) for f in VOICE_FILES]
your_emb = np.mean(your_embs, axis=0)
your_emb /= np.linalg.norm(your_emb)

# ✅ FONCTION PROPRE
def verify_voice_from_wav_bytes(wav_bytes, threshold=0.50):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(wav_bytes)
        temp_path = f.name

    test_emb = get_embedding(temp_path)
    sim = np.dot(your_emb, test_emb)

    return sim > threshold, sim

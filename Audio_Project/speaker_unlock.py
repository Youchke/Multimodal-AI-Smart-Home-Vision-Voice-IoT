import torch
import torchaudio
import sounddevice as sd
import soundfile as sf
import numpy as np
import tempfile

# Load a pretrained speaker embedding model (Wav2Vec2-based)
bundle = torchaudio.pipelines.WAV2VEC2_BASE
model = bundle.get_model()

# Helper: load audio with soundfile instead of torchaudio.load
def load_audio(file, target_sr=16000):
    audio, sr = sf.read(file)
    waveform = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)
    if sr != target_sr:
        waveform = torchaudio.functional.resample(waveform, sr, target_sr)
    return waveform, target_sr

# Extract embedding
def get_embedding(file):
    waveform, sr = load_audio(file, bundle.sample_rate)
    with torch.inference_mode():
        output = model(waveform)
        # Wav2Vec2 returns a tuple: (features, lengths)
        features = output[0]   # take the features tensor
    return features.mean(dim=1).squeeze().numpy()

# Enrollment embedding
your_voice_file = "your_voice.wav"
your_emb = get_embedding(your_voice_file)

def listen_and_verify(duration=3, samplerate=16000, threshold=0.75):
    print("Listening...")
    audio = sd.rec(int(duration * samplerate), samplerate=samplerate,
                   channels=1, dtype='float32')
    sd.wait()
    tmpfile = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    sf.write(tmpfile.name, audio, samplerate)

    test_emb = get_embedding(tmpfile.name)

    # Cosine similarity
    sim = np.dot(your_emb, test_emb) / (
        np.linalg.norm(your_emb) * np.linalg.norm(test_emb)
    )

    if sim > threshold:
        print("opened")
    else:
        print("closed")

# Continuous loop
while True:
    listen_and_verify()

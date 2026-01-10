import sounddevice as sd
import soundfile as sf

def record_wav(filename="your_voice.wav", duration=3, samplerate=16000):
    print("Recording... Speak your passphrase!")
    audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32')
    sd.wait()
    sf.write(filename, audio, samplerate)
    print(f"Saved enrollment file: {filename}")

# Run once to create your enrollment file
record_wav()

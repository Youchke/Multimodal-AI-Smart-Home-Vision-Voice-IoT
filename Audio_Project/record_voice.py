
import sounddevice as sd
import soundfile as sf

import os

def record_wav(filename="voice1.wav", duration=3, samplerate=16000):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(script_dir, filename)
    
    print("Recording... Speak your passphrase!")
    audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32')
    sd.wait()
    
    # Save as standard PCM_16 WAV to ensure compatibility
    sf.write(output_path, audio, samplerate, format='WAV', subtype='PCM_16')
    print(f"Saved enrollment file: {output_path}")

# Run once to create your enrollment file
if __name__ == "__main__":
    record_wav()

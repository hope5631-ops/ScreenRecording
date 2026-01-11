import sounddevice as sd
import soundfile as sf
import time
import numpy as np

print("Testing Stereo Mix audio capture...")
print(f"Device 14: {sd.query_devices(14)}")

filename = "test_stereo_mix.wav"
duration = 3  # seconds

print(f"\nRecording {duration} seconds of audio from Stereo Mix...")
print("PLAY SOME AUDIO NOW (e.g., YouTube video)")

# Record
recording = sd.rec(int(duration * 48000), samplerate=48000, channels=2, device=14)
sd.wait()

print(f"Recording complete. Max amplitude: {np.max(np.abs(recording))}")

# Save
sf.write(filename, recording, 48000)
print(f"Saved to {filename}")

# Check file
print(f"\nFile info:")
with sf.SoundFile(filename) as f:
    print(f"  Samplerate: {f.samplerate}")
    print(f"  Channels: {f.channels}")
    print(f"  Frames: {f.frames}")
    print(f"  Duration: {f.frames / f.samplerate:.2f}s")

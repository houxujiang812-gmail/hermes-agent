"""Play 440 Hz into CABLE Input until killed. argv: steady|pulsed"""
import sys, time
import numpy as np, sounddevice as sd
out = next(i for i, d in enumerate(sd.query_devices()) if d["max_output_channels"] and d["name"].startswith("CABLE Input") and sd.query_hostapis(d["hostapi"])["name"] == "MME")
t = np.arange(44100 * 7) / 44100
x = 0.3 * np.sin(2 * np.pi * 440 * t)
if sys.argv[1] == "pulsed":
    x[(t < 2.0) | (t > 4.5)] = 0
x = (x * 32767).astype("int16").reshape(-1, 1)
n = 0
with sd.OutputStream(device=out, samplerate=44100, channels=1, dtype="int16") as s:
    while True:
        s.write(x)

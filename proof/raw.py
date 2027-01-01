import subprocess, sys, time
from pathlib import Path
import numpy as np, sounddevice as sd
sys.stdout.reconfigure(encoding="utf-8")
NAME = sys.argv[1]
print("sounddevice", sd.__version__, sd.get_portaudio_version(), "default", list(sd.default.device), "default hostapi", sd.default.hostapi)
for i, d in enumerate(sd.query_devices()):
    print(f"DEVICE [{i}] {sd.query_hostapis(d['hostapi'])['name']} | {d['name']!r} | in {d['max_input_channels']} out {d['max_output_channels']} | {d['default_samplerate']}")
short = NAME.split(" (")[0]
for q in [NAME, NAME.lower(), short, NAME[:31], f"{NAME}, MME", f"{NAME}, Windows DirectSound", f"{NAME}, Windows WASAPI", f"{short} MME", f"{short} DirectSound", f"{short} WASAPI", f"Default - {NAME}", f"Communications - {NAME}", f"{NAME} (0d8c:0014)", "No Such Mic"]:
    for what, f in (("query_devices", lambda: sd.query_devices(q, "input")), ("InputStream", lambda: sd.InputStream(device=q, samplerate=16000, channels=1, dtype="int16"))):
        try:
            r = f(); r = f"[{r['index']}] {r['name']}" if isinstance(r, dict) else (r.close() or "opened")
        except Exception as e:
            r = f"{type(e).__name__}: {e}"
        print(f"NAME {q!r} {what}: {r!r}")
out = next((d["name"] for d in sd.query_devices() if d["max_output_channels"] and "CABLE" in d["name"] and len(d["name"]) > 31), None)
if out:
    try: print("OUTPUT", repr(out), sd.query_devices(out, "output")["index"])
    except Exception as e: print("OUTPUT", type(e).__name__, e)
tone = subprocess.Popen([sys.executable, str(Path(__file__).with_name("tone.py")), "steady"])
time.sleep(3)
def rec(i, rate, ch, extra, mode):
    sd.check_input_settings(device=i, samplerate=rate, channels=ch, dtype="int16", extra_settings=extra)
    n = int(rate * 1.5)
    if mode == "blocking":
        with sd.InputStream(device=i, samplerate=rate, channels=ch, dtype="int16", blocksize=int(rate * .03), extra_settings=extra) as s:
            x = np.concatenate([s.read(int(rate * .03))[0] for _ in range(50)])
    else:
        got = []
        with sd.InputStream(device=i, samplerate=rate, channels=ch, dtype="int16", extra_settings=extra, callback=lambda d, *_: got.append(d.copy())):
            time.sleep(1.5)
        x = np.concatenate(got)
    y = x[:, 0].astype(float)[len(x) // 3:]
    f = np.argmax(np.abs(np.fft.rfft(y * np.hanning(len(y))))) * rate / len(y)
    p = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2; hz = np.fft.rfftfreq(len(y), 1 / rate)
    return f"{len(x)} frames in-tune {p[(hz > 430) & (hz < 450)].sum() / max(p.sum(), 1):.0%} rms {np.sqrt((y ** 2).mean()):.0f} peak {f:.0f} Hz"
try:
    for i, d in enumerate(sd.query_devices()):
        api = sd.query_hostapis(d["hostapi"])["name"]
        if not d["max_input_channels"] or ("Cable" not in d["name"] and "CABLE" not in d["name"] and not d["name"].startswith(short)): continue
        native = round(d["default_samplerate"])
        for rate in dict.fromkeys((16000, native)):
            for extra in ([None, sd.WasapiSettings(auto_convert=True)] if "WASAPI" in api else [None]):
                for mode, ch in (("blocking", 1), ("callback", 1), ("blocking", 2)):
                    t = time.time()
                    try: r = rec(i, rate, ch, extra, mode)
                    except Exception as e: r = f"FAIL {type(e).__name__}: {str(e)[:160]}"
                    print(f"RECORD [{i}] {api} rate {rate}{' native' if rate == native else ''}{' auto_convert' if extra else ''} {mode} ch{ch}: {r} ({time.time()-t:.1f}s)", flush=True)
finally:
    tone.kill()

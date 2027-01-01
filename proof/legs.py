"""argv: name tree... ; child: --leg path name"""
import os, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
if sys.argv[1] != "--leg":
    tone = subprocess.Popen([sys.executable, str(HERE / "tone.py"), "pulsed"]); time.sleep(3)
    name = sys.argv[1]; short = name.split(" (")[0]
    try:
        for tree in sys.argv[2:]:
            tree = str(Path(tree).resolve())
            for sel in (name, short, f"{short} MME", f"{short} WASAPI", None, "No Such Mic"):
                for path in ("status", "recorder", "barge_in", "full_duplex", "wake", "output"):
                    if path not in ("status", "recorder", "wake") and sel != name: continue
                    if path != "status" and sel == "No Such Mic" and path != "recorder": continue
                    home = tempfile.mkdtemp()
                    import json
                    osel = "CABLE Input (VB-Audio Virtual Cable)" if sel == name else None
                    Path(home, "config.yaml").write_text(json.dumps({"voice": {"input_device": sel, "output_device": osel}, "wake_word": {"input_device": sel}}), encoding="utf-8")
                    r = subprocess.run([sys.executable, __file__, "--leg", path, str(sel)], env={**os.environ, "PYTHONPATH": tree, "HERMES_HOME": home, "PYTHONIOENCODING": "utf-8"}, cwd=tree, capture_output=True, text=True, encoding="utf-8", timeout=120)
                    lines = [l for l in r.stdout.splitlines() if l.startswith("  >")] or ["  > CRASH " + (r.stderr.strip().splitlines() or ["?"])[-1]]
                    print(f"HERMES {Path(tree).name} sel={sel!r} {path}"); print("\n".join(lines), flush=True)
    finally:
        tone.kill()
    sys.exit()
import numpy as np, wave
path = sys.argv[2]
def say(*a): print("  >", *a)
def wav(p):
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "int16").astype(float); r = w.getframerate()
    x = x[abs(x) > 0] if 0 else x; q = np.abs(np.fft.rfft(x)) ** 2; hz = np.fft.rfftfreq(len(x), 1 / r); f = hz[np.argmax(q)]
    say(f"in-tune {q[(hz > 430) & (hz < 450)].sum() / q.sum():.0%} recorded {len(x)/r:.1f}s rate {r} max {abs(x).max():.0f} peak {f:.0f} Hz")
import speech.voice.mode as vm
import speech.wake_word.listener as ww
assert Path(vm.__file__).is_relative_to(os.environ["PYTHONPATH"]), vm.__file__
import sounddevice as sd
real = sd.InputStream
def spy(**k):
    s = real(**k); d = sd.query_devices(s.device); say("opened", repr(k["device"]), "->", s.device, sd.query_hostapis(d["hostapi"])["name"], "at", k["samplerate"]); return s
sd.InputStream = spy
try:
    if path == "status":
        for l in vm._describe_audio_devices()[:2]: say(l.replace("\n", " / ")[:260])
        say(str(ww.get_input_device_status())[:400])
    elif path == "recorder":
        r = vm.AudioRecorder(); r.start(); time.sleep(7); p = r.stop(); say("no wav") if not p else wav(p); r.shutdown()
    elif path in ("barge_in", "full_duplex"):
        end = time.time() + 20; stop = lambda: time.time() > end
        p = vm.listen_for_speech(stop, capture=True) if path == "barge_in" else vm.full_duplex_listen(stop, is_playing=lambda: False)
        wav(p) if p else say("no speech captured")
    elif path == "output":
        import logging; logging.basicConfig(level=logging.DEBUG)
        vm._sd_play_blocking(sd, (np.sin(np.arange(12000) * .1) * 8000).astype("int16"), 24000, timeout=3); say("played")
    else:
        peaks = []; frames = []
        class E:
            frame_length = 1280
            def process(self, f): frames.append(np.array(f)); peaks.append((len(f), int(abs(f).max()))); return False
            def reset(self): pass
            def close(self): pass
        d = ww.WakeWordDetector(E(), lambda: None, input_device=ww._input_device(ww.load_wake_word_config())); d.start(); time.sleep(7); det = d.input_device_details; d.stop()
        x = np.concatenate(frames[:2000]).astype(float); q = np.abs(np.fft.rfft(x)) ** 2; hz = np.fft.rfftfreq(len(x), 1 / 16000)
        say(f"in-tune {q[(hz > 430) & (hz < 450)].sum() / max(q.sum(), 1):.0%} wake frames {len(peaks)} of {set(n for n, _ in peaks)} max {max((p for _, p in peaks), default=None)} hostapi {det.get('hostapi')}")
except Exception as e:
    say(type(e).__name__, str(e).replace("\n", " / ")[:300])

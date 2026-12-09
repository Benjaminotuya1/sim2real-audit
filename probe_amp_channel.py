"""Can a stimulation-amplitude ladder be recovered from nm000446?

Reads one BrainVision float32 file in windows and reports, per 10 s window:
the value of the undocumented release channel 'Ch1' (candidate amplitude
trace), the RMS of the left STN channel, and beta (13-30 Hz) and broadband
(1-45 Hz) power. If Ch1 is the amplitude trace it should show flat steps.
"""

import json
import numpy as np

PATH = "probe_nm000446/left.eeg"
FS = 2048.0
NCH = 18
WIN = int(10 * FS)          # 10 s windows
CH = {"Fz": 0, "Le02": 8, "R02": 9, "AcX": 10, "Ch1": 16}


def band_power(x, fs, lo, hi):
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean()
    if x.std() == 0:
        return 0.0
    w = np.hanning(x.size)
    spec = np.abs(np.fft.rfft(x * w)) ** 2
    freqs = np.fft.rfftfreq(x.size, 1.0 / fs)
    m = (freqs >= lo) & (freqs < hi)
    return float(spec[m].sum() / x.size)


rows = []
with open(PATH, "rb") as f:
    buf = np.frombuffer(f.read(WIN * NCH * 4), dtype=np.float32)
    t = 0.0
    while buf.size == WIN * NCH:
        m = buf.reshape(WIN, NCH)
        row = {"t": round(t, 1)}
        for name, idx in CH.items():
            v = m[:, idx].astype(np.float64)
            row[f"{name}_med"] = float(np.median(v))
            row[f"{name}_sd"] = float(v.std())
        le = m[:, CH["Le02"]].astype(np.float64)
        row["beta"] = band_power(le, FS, 13, 30)
        row["bb"] = band_power(le, FS, 1, 45)
        rows.append(row)
        t += 10
        buf = np.frombuffer(f.read(WIN * NCH * 4), dtype=np.float32)

print(f"windows: {len(rows)}  duration: {rows[-1]['t'] if rows else 0} s")
with open("results_amp_probe.json", "w") as f:
    json.dump(rows, f)

print("\n t(s)   Ch1med  Ch1sd   Le02rms  beta     bb")
for r in rows[::6]:
    print(f"{r['t']:7.0f} {r['Ch1_med']:8.3f} {r['Ch1_sd']:6.2f} {r['Le02_sd']:9.2f} {r['beta']:8.2f} {r['bb']:8.2f}")

ch1 = np.array([r["Ch1_med"] for r in rows])
print("\nCh1 distinct medians (rounded to 2dp):", len(np.unique(np.round(ch1, 2)))
      if len(ch1) else 0)
print("Ch1 range:", ch1.min() if len(ch1) else None, ch1.max() if len(ch1) else None)

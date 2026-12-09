"""Pilot: is beta power recoverable from the stimulation-on segments of
nm000446? Compare mean spectra (1-100 Hz, 5 Hz bins) between the on and off
states of the same recording, STN channel."""

import numpy as np

PATH = "probe_nm000446/left.eeg"
FS = 2048.0
NCH = 18
STN = 8
SEG = int(2 * FS)
rep = np.fromfile(PATH, dtype=np.float32, count=SEG * 12 * NCH)
print("first block samples:", rep.size)

import os
_N = os.path.getsize(PATH) // (4 * NCH)
data = np.memmap(PATH, dtype=np.float32, mode="r", shape=(_N, NCH))
n = data.shape[0]
print("total samples", n, "duration", n / FS, "s")

# coarse on/off label from Ch1
ch1 = np.asarray(data[:, 16])
step = int(5 * FS)
lab = np.array([np.median(ch1[i:i + step]) > 0.5 for i in range(0, n - step, step)])

def spectrum(seg):
    seg = seg - seg.mean()
    w = np.hanning(seg.size)
    sp = np.abs(np.fft.rfft(seg * w)) ** 2
    fr = np.fft.rfftfreq(seg.size, 1.0 / FS)
    return fr, sp

on_specs, off_specs = [], []
for i in range(0, n - SEG, step):
    v = np.asarray(data[i:i + SEG, STN], dtype=np.float64)
    if not np.isfinite(v).all() or v.std() == 0:
        continue
    fr, sp = spectrum(v)
    idx = i // step
    if idx >= lab.size:
        break
    (on_specs if lab[idx] else off_specs).append(sp)

on = np.mean(on_specs, axis=0)
off = np.mean(off_specs, axis=0)
print(f"\nsegments: on={len(on_specs)} off={len(off_specs)}")
print("\nf(Hz)   on        off      ratio")
for lo in range(2, 100, 5):
    m = (fr >= lo) & (fr < lo + 5)
    a, b = on[m].mean(), off[m].mean()
    print(f"{lo:5d} {a:10.1f} {b:10.1f} {a / b if b else float('nan'):8.2f}")

for name, (lo, hi) in {"beta13-30": (13, 30), "bb1-45": (1, 45), "gamma45-80": (45, 80)}.items():
    m = (fr >= lo) & (fr < hi)
    print(f"\n{name}: on={on[m].sum():.2f} off={off[m].sum():.2f} ratio={on[m].sum()/off[m].sum():.3f}")

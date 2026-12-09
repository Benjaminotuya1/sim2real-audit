"""Coherent template subtraction for the 130 Hz DBS artifact (nm000446).

The stimulus is periodic, so its waveform repeats every fundamental cycle and
can be estimated by phase-binning the recording, taking the median per phase
bin, and subtracting that template.  Anything not phase-locked to the
stimulus (i.e. the LFP) survives.

Reports, per 4 s window: residual 130 Hz line power, beta and broadband power,
and the stim-on / stim-off contrast before and after subtraction.
"""

import json
import os

import numpy as np
from scipy.signal import butter, filtfilt, hilbert, welch

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "human", "G10_medoff_left.eeg")
FS = 2048.0
NCH = 18
STN = 8
CH1 = 16
WIN = int(4 * FS)
NB = 64


def band(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return float(p[m].sum())


def detrend(x):
    return x - np.linspace(x[0], x[-1], x.size)


def template_subtract(raw):
    """Remove the stimulus-locked waveform. Returns (clean, reduction_db)."""
    b, a = butter(2, [120, 140], btype="band", fs=FS)
    ph = np.angle(hilbert(filtfilt(b, a, detrend(raw))))
    bins = np.clip(((ph + np.pi) / (2 * np.pi) * NB).astype(int), 0, NB - 1)
    tpl = np.array([np.median(raw[bins == k]) if np.any(bins == k) else 0.0
                    for k in range(NB)])
    # smooth the template across one bin on each side to avoid bin-edge steps
    tpl = np.convolve(np.r_[tpl[-2:], tpl, tpl[:2]], np.ones(5) / 5, "same")[2:-2]
    clean = raw - tpl[bins]
    return clean, ph


def line_power(f, p, f0=130.0):
    m = np.abs(f - f0) < 1.2
    return float(p[m].sum())


def main():
    n = os.path.getsize(PATH) // (4 * NCH)
    data = np.memmap(PATH, dtype=np.float32, mode="r", shape=(n, NCH))
    rows = []

    for start in range(0, n - WIN, WIN):
        blk = np.asarray(data[start:start + WIN, :], dtype=np.float32)
        on = float(np.median(blk[:, CH1])) > 0.5
        if not on:
            rows.append(dict(t=start / FS, on=False))
            continue
        raw = detrend(blk[:, STN].astype(np.float64))
        clean, _ = template_subtract(raw)

        f, p_raw = welch(raw, fs=FS, nperseg=4096)
        f, p_cln = welch(clean, fs=FS, nperseg=4096)
        rows.append(dict(
            t=start / FS, on=True,
            line_raw=line_power(f, p_raw), line_clean=line_power(f, p_cln),
            beta_raw=band(f, p_raw, 13, 30), beta_clean=band(f, p_cln, 13, 30),
            bb_raw=band(f, p_raw, 2, 45), bb_clean=band(f, p_cln, 2, 45),
            sd_clean=float(np.std(clean)),
        ))

    on = [r for r in rows if r["on"]]
    off = [r for r in rows if not r["on"]]

    red = 10 * np.log10(np.median([r["line_raw"] for r in on])
                        / max(1e-20, np.median([r["line_clean"] for r in on])))
    print(f"windows {len(rows)} (on {len(on)}, off {len(off)})")
    print(f"130 Hz line attenuation: {red:.1f} dB")
    for key in ("beta", "bb"):
        clean = np.median([r[f"{key}_clean"] for r in on])
        rawv = np.median([r[f"{key}_raw"] for r in on])
        print(f"{key}: raw(on) {rawv:.3g}  clean(on) {clean:.3g}")
    print(f"sd clean(on) {np.median([r['sd_clean'] for r in on]):.4g}")

    json.dump(rows, open(os.path.join(HERE, "results",
                                      "human_probe_G10_template.json"), "w"), indent=1)
    print("wrote results/human_probe_G10_template.json")


if __name__ == "__main__":
    main()

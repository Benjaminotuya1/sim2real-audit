"""Coherent template subtraction, block-wise (nm000446).

The template must be estimated from many cycles: with 64 phase bins over a
4 s window there are only ~8 samples per bin, so the "template" is itself noise
and subtraction adds power.  Here each 60 s block (≈7800 stimulus cycles,
≈61 samples per bin at 128 bins) estimates its own template by phase binning,
which is then subtracted from the same block.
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
BLK = int(60 * FS)
NB = 128


def band(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return float(p[m].sum())


def detrend(x):
    return x - np.linspace(x[0], x[-1], x.size)


def build_template(raw):
    b, a = butter(2, [120, 140], btype="band", fs=FS)
    edge = int(0.5 * FS)
    ph = np.full(raw.size, np.nan)
    ph[edge:-edge] = np.angle(hilbert(filtfilt(b, a, detrend(raw)))[edge:-edge])
    good = ~np.isnan(ph)
    bins = np.clip(((ph[good] + np.pi) / (2 * np.pi) * NB).astype(int), 0, NB - 1)
    tpl = np.zeros(NB)
    for k in range(NB):
        sel = bins == k
        tpl[k] = np.median(raw[good][sel]) if np.any(sel) else 0.0
    tpl = np.convolve(np.r_[tpl[-2:], tpl, tpl[:2]], np.ones(5) / 5, "same")[2:-2]
    return tpl, bins, good


def main():
    n = os.path.getsize(PATH) // (4 * NCH)
    data = np.memmap(PATH, dtype=np.float32, mode="r", shape=(n, NCH))
    rows = []

    for start in range(0, n - BLK, BLK):
        blk = np.asarray(data[start:start + BLK, :], dtype=np.float32)
        on = float(np.median(blk[:, CH1])) > 0.5
        raw = detrend(blk[:, STN].astype(np.float64))
        f, p_raw = welch(raw, fs=FS, nperseg=8192)
        rec = dict(t=start / FS, on=on,
                   beta_raw=band(f, p_raw, 13, 30),
                   bb_raw=band(f, p_raw, 2, 45))
        if on:
            tpl, bins, good = build_template(raw)
            clean = raw.copy()
            clean[good] -= tpl[bins]
            f2, p_cln = welch(clean, fs=FS, nperseg=8192)
            rec.update(beta_clean=band(f2, p_cln, 13, 30),
                       bb_clean=band(f2, p_cln, 2, 45),
                       sd_clean=float(np.std(clean[good]),
                                      ),
                       sd_raw=float(np.std(raw[good]),
                                    ))
        rows.append(rec)

    on = [r for r in rows if r["on"] and "beta_clean" in r]
    off = [r for r in rows if not r["on"]]
    print(f"blocks {len(rows)}: on-analysed {len(on)}, off {len(off)}")

    print("\nblock-wise (median):")
    for key in ("beta", "bb", "sd"):
        r_ = np.median([r[f"{key}_raw"] for r in on])
        c_ = np.median([r[f"{key}_clean"] for r in on])
        print(f"  {key}: raw {r_:.4g} -> clean {c_:.4g}  ({r_/c_:.2f}x)")

    if off:
        print("\nstim-on vs stim-off (clean on only):")
        for key in ("beta", "bb"):
            c_ = np.median([r[f"{key}_clean"] for r in on])
            o_ = np.median([r[f"{key}_raw"] for r in off])
            print(f"  {key}: on {c_:.4g}  off {o_:.4g}  ratio {c_/o_:.2f}")

    json.dump(rows, open(os.path.join(HERE, "results",
                                      "human_G10_blocks.json"), "w"), indent=1)
    print("\nwrote results/human_G10_blocks.json")


if __name__ == "__main__":
    main()

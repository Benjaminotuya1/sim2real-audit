"""Human validation probe on nm000446 (Wiest 2023, externalised STN leads).

Two questions:
  1. does the stimulation artifact amplitude step through discrete levels
     (0.5 mA steps reported in the original study) -> a recoverable dose ladder?
  2. after blanking the pulses, does beta survive well enough to compare
     stimulation-on against stimulation-off?
"""

import json
import os

import numpy as np
from scipy.signal import welch, find_peaks

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "human", "G10_medoff_left.eeg")
FS = 2048.0
NCH = 18
STN = 8          # Le02
CH1 = 16         # stim on/off marker
WIN = int(4 * FS)


def band(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return float(p[m].sum())


def main():
    n = os.path.getsize(PATH) // (4 * NCH)
    data = np.memmap(PATH, dtype=np.float32, mode="r", shape=(n, NCH))
    print(f"{n} samples, {n / FS:.0f} s")

    rows = []
    for start in range(0, n - WIN, WIN):
        blk = np.asarray(data[start:start + WIN, :], dtype=np.float32)
        on = float(np.median(blk[:, CH1])) > 0.5
        raw = blk[:, STN].astype(np.float64)

        # pulse peaks: |x| above a robust threshold
        sigma = np.median(np.abs(raw - np.median(raw))) * 1.4826 + 1e-12
        peaks, _ = find_peaks(np.abs(raw), height=8 * sigma,
                              distance=int(0.004 * FS))
        amp = float(np.median(np.abs(raw[peaks]))) if peaks.size else 0.0

        # blank +-2 samples around each pulse, linear interpolation
        clean = raw.copy()
        if peaks.size:
            idx = peaks[(peaks > 3) & (peaks < raw.size - 4)]
            mask = np.zeros(raw.size, dtype=bool)
            for i in idx:
                mask[i - 2:i + 3] = True
            clean[mask] = np.nan
            good = ~np.isnan(clean)
            clean = np.interp(np.arange(raw.size), np.flatnonzero(good), clean[good])

        f, p = welch(clean, fs=FS, nperseg=4096)
        rows.append(dict(t=start / FS, on=on, npeaks=int(peaks.size),
                         amp=amp, beta=band(f, p, 13, 30),
                         bb=band(f, p, 2, 45),
                         blanked=float(min(1.0, 5 * peaks.size / raw.size))))

    print(f"\nwindows {len(rows)}  on {sum(r['on'] for r in rows)}  "
          f"off {sum(not r['on'] for r in rows)}")

    on_amp = [r["amp"] for r in rows if r["on"]]
    print("\nartifact amplitude while ON (median of pulse peaks):")
    print("  min %.1f  max %.1f  distinct(2dp) %d" %
          (min(on_amp), max(on_amp), len({round(a, 0) for a in on_amp})))
    seq = [round(a) for a in on_amp]
    print("  first 40 values:", seq[:40])
    print("  last 40 values:", seq[-40:])

    for key in ("beta", "bb"):
        onv = np.array([r[key] for r in rows if r["on"]])
        offv = np.array([r[key] for r in rows if not r["on"]])
        if offv.size and onv.size:
            print(f"\n{key}: ON median {np.median(onv):.3g}  OFF median "
                  f"{np.median(offv):.3g}  ratio {np.median(onv)/np.median(offv):.3f}")

    json.dump(rows, open(os.path.join(HERE, "results", "human_probe_G10.json"), "w"),
              indent=1)
    print("\nwrote results/human_probe_G10.json")


if __name__ == "__main__":
    main()

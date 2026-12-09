"""Decisive test: does the watchdog's lateness come from estimator variance?

Sweep the measurement window (1.5, 3, 6 s) with the same 30 patients and the
floor-threshold detector. If latency tracks the band estimate's standard
deviation, the limit is the estimator, not the detector logic.
"""

import json
import os
import time

import numpy as np

import dynamic_closed_loop as d
from floor_threshold_lock import run_floor_lock

WINDOWS = [1.5, 3.0, 6.0]
N = 30
OUT = os.path.join(d.OUT, "window_sweep.json")


def main():
    res = []
    t0 = time.time()
    for W in WINDOWS:
        d.T_SEG = W
        d.BURN = 0.25 * W
        rng = np.random.default_rng(2026)
        pats = []
        for i in range(N):
            p = d.Patient(i, rng)
            p.build_ramp()
            pats.append(p)

        lat, over, deep, fired, sds = [], [], [], [], []
        for p in pats:
            # noise at a command just above the floor
            probe = [p.measure(p.floor_dose + 0.03, t)[0] for t in range(8)]
            sds.append(float(np.std(probe)))
            r = run_floor_lock(p, 0.01)
            over.append(r["final_dose"] - p.floor_dose)
            deep.append(r["health_end"] < 0.25)
            fired.append(r["frozen"])
            if r["frozen"]:
                lat.append(r["fire_dose"] - p.floor_dose)

        res.append(dict(window=W, n=N,
                        latency=float(np.mean(lat)) if lat else float("nan"),
                        over=float(np.mean(over)),
                        deep=float(np.mean(deep)),
                        fired=float(np.mean(fired)),
                        beta_sd=float(np.mean(sds)) if sds else float("nan"),
                        floor=float(np.mean([p.floor_dose for p in pats]))))
        print(f"window {W:4.1f}s  sd {res[-1]['beta_sd']:.4f}  latency "
              f"{res[-1]['latency']:+.3f}  over {res[-1]['over']:+.3f}  "
              f"deep {res[-1]['deep']:.0%}  fired {res[-1]['fired']:.0%}  "
              f"[{time.time() - t0:.0f}s]", flush=True)

    json.dump(res, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()

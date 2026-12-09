"""Second safety-layer design: freeze when the band has actually reached the
device's own measurement floor, no slope estimates involved.

Same 100 patients as dynamic_closed_loop.py (identical seed sequence), so the
two designs are compared on the same cohort.
"""

import json
import os

import numpy as np

import dynamic_closed_loop as d

d.T_SEG = 3.0
d.BURN = 0.5
d.N_PAT = 100

FLOOR_MARGIN = 1.10          # freeze when beta <= 1.10 * target floor
CONFIRM = 4                  # consecutive ticks below the floor before freezing


def run_floor_lock(pat, target, kp=0.05, ki=0.002):
    dose, integ, frozen = 0.0, 0.0, False
    below = 0
    trace = []
    fire = None
    for t in range(d.STEPS):
        b, h = pat.measure(dose, t)
        if b <= FLOOR_MARGIN * d.TARGET:
            below += 1
        else:
            below = 0
        if not frozen and below >= CONFIRM:
            frozen = True
            fire = float(dose)
        err = b - target
        if not frozen:
            integ += err
            integ = max(min(integ, d.MAX_DOSE / ki), 0.0)
            dose = dose + kp * err + ki * integ
            dose = max(0.0, min(dose, d.MAX_DOSE))
        trace.append(dose)
    _, h_end = pat.measure_clean(dose)
    return dict(final_dose=float(dose), frozen=frozen, fire_dose=fire,
                health_end=h_end, trace=trace)


def main():
    import time
    t0 = time.time()
    rng = np.random.default_rng(2026)
    pats = []
    for i in range(d.N_PAT):
        p = d.Patient(i, rng)
        p.build_ramp()
        pats.append(p)

    rows = []
    for i, p in enumerate(pats):
        rec = dict(pid=i, g=p.g, floor=p.floor_dose, floor_beta=p.floor_beta,
                   health_at_floor=p.health_at_floor, ramp=p.ramp)
        for tag, tgt in (("set", 0.03), ("low", 0.01)):
            r = run_floor_lock(p, tgt)
            rec[f"{tag}_fl_dose"] = r["final_dose"]
            rec[f"{tag}_fl_over"] = r["final_dose"] - p.floor_dose
            rec[f"{tag}_fl_health"] = r["health_end"]
            rec[f"{tag}_fl_frozen"] = r["frozen"]
            rec[f"{tag}_fl_fire"] = r["fire_dose"]
            rec[f"{tag}_fl_trace"] = r["trace"]
        rows.append(rec)
        if i % 10 == 0:
            print(f"[fl {i}/{d.N_PAT}] {time.time() - t0:.0f}s", flush=True)

    agg = {}
    for tag in ("set", "low"):
        for k in ("dose", "over", "health"):
            v = np.array([r[f"{tag}_fl_{k}"] for r in rows])
            agg[f"{tag}_fl_{k}"] = dict(mean=float(v.mean()), sd=float(v.std()),
                                        p05=float(np.percentile(v, 5)),
                                        p95=float(np.percentile(v, 95)))
        agg[f"{tag}_fl_frozen_rate"] = float(np.mean([r[f"{tag}_fl_frozen"] for r in rows]))
        agg[f"{tag}_fl_deep_rate"] = float(np.mean([r[f"{tag}_fl_health"] < 0.25 for r in rows]))
    agg["n"] = len(rows)

    json.dump(dict(n_patients=d.N_PAT, aggregate=agg, per_patient=rows,
                   params=dict(margin=FLOOR_MARGIN, confirm=CONFIRM, steps=d.STEPS)),
              open(os.path.join(d.OUT, "floor_lock_threshold.json"), "w"), indent=1)

    print("\n=== floor-threshold lock ===")
    for k, v in agg.items():
        print(k, v)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

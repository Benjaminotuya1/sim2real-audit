"""Collapse the closed-loop and model-class results into one table file.

The paper reports the aggressive setpoint (target 0.01, below the floor) as the
main case and the achievable setpoint (0.03, at the floor) as a secondary one,
because the difference between them is itself informative.
"""

import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
_p1 = None
for _c in (os.path.join(HERE, "results"),
           os.path.join(HERE, "..", "01_Bounded_Biomarker", "results")):
    if os.path.exists(os.path.join(_c, "variants.json")):
        _p1 = _c
        break
P1 = _p1

dyn = json.load(open(os.path.join(RES, "dynamic_loop.json")))
flk = json.load(open(os.path.join(RES, "floor_lock_threshold.json")))
ws = json.load(open(os.path.join(RES, "window_sweep.json")))
var = json.load(open(os.path.join(P1, "variants.json")))
var["kuramoto"] = json.load(open(os.path.join(P1, "kuramoto.json")))

pp, fl = dyn["per_patient"], flk["per_patient"]
A, B = dyn["aggregate"], flk["aggregate"]
floor = np.array([p["floor"] for p in pp], dtype=float)


def mean_of(key_arr):
    v = [x for x in key_arr if x is not None]
    return float(np.mean(v)), float(np.std(v, ddof=1)), len(v)


out = {
    "n": dyn["n_patients"],
    "params": dyn["params"],
    "floor": {"mean": float(floor.mean()), "min": float(floor.min()),
              "max": float(floor.max()), "sd": float(floor.std(ddof=1))},
    "pi": {
        "low": {k: float(A["low_pi_" + k]["mean"]) for k in ("dose", "over", "health")},
        "low_deep": float(A["low_pi_deep_rate"]),
        "low_over5": float(A["low_pi_over5_rate"]),
        "set": {k: float(A["set_pi_" + k]["mean"]) for k in ("dose", "over", "health")},
        "set_deep": float(A["set_pi_deep_rate"]),
    },
    "slope": {
        "low": {k: float(A["low_lk_" + k]["mean"]) for k in ("dose", "over", "health")},
        "low_deep": float(A["low_lk_deep_rate"]),
        "low_fired": float(A["low_lk_frozen_rate"]),
        "set": {k: float(A["set_lk_" + k]["mean"]) for k in ("dose", "over", "health")},
        "set_deep": float(A["set_lk_deep_rate"]),
        "set_fired": float(A["set_lk_frozen_rate"]),
    },
    "threshold": {
        "low": {k: float(B["low_fl_" + k]["mean"]) for k in ("dose", "over", "health")},
        "low_deep": float(B["low_fl_deep_rate"]),
        "low_fired": float(B["low_fl_frozen_rate"]),
        "set": {k: float(B["set_fl_" + k]["mean"]) for k in ("dose", "over", "health")},
        "set_deep": float(B["set_fl_deep_rate"]),
        "set_fired": float(B["set_fl_frozen_rate"]),
    },
    "latency": {
        "slope": mean_of([p["low_lk_fire"] - p["floor"] for p in pp
                          if p.get("low_lk_fire") is not None]),
        "threshold": mean_of([p["low_fl_fire"] - p["floor"] for p in fl
                              if p.get("low_fl_fire") is not None]),
    },
    "window_sweep": [
        {"window": w["window"], "n": w["n"], "beta_sd": w["beta_sd"],
         "latency": w["latency"], "over": w["over"], "deep": w["deep"],
         "fired": w["fired"]} for w in ws
    ],
}

audit = {}
for k in ("shunt_rate", "additive", "piecewise", "landau", "kuramoto"):
    g = var[k]["grid"]
    a = np.array([r["a"] for r in g], dtype=float)
    beta_n = np.array([r["beta"] for r in g], dtype=float)
    bb_n = np.array([r["bb"] for r in g], dtype=float)
    beta_n, bb_n = beta_n / beta_n[0], bb_n / bb_n[0]
    i = int(np.argmax(beta_n <= 1.2 * beta_n.min()))
    peaks = [r["peak"] for r in g if r.get("peak") is not None]
    audit[k] = {"a_floor": float(a[i]), "beta_min": float(beta_n.min()),
                "bb_at_floor": float(bb_n[i]), "bb_end": float(bb_n[-1]),
                "peak_min": float(min(peaks)) if peaks else None,
                "peak_max": float(max(peaks)) if peaks else None}
out["classes"] = audit

json.dump(out, open(os.path.join(RES, "p2_numbers.json"), "w"), indent=1)
print("floor", {k: round(v, 3) for k, v in out["floor"].items()})
for name in ("pi", "slope", "threshold"):
    d = out[name]
    print(f"{name:10s} low: dose {d['low']['dose']:.3f} over {d['low']['over']:.3f} "
          f"deep {d['low_deep']:.2f}  | set: over {d['set']['over']:.3f} "
          f"deep {d['set_deep']:.2f}")
print("latency slope", out["latency"]["slope"], "threshold", out["latency"]["threshold"])
for k, v in audit.items():
    print(f"{k:12s} a_floor {v['a_floor']:.2f} beta_min {v['beta_min']:.3f} "
          f"bb {v['bb_at_floor']:.3f}->{v['bb_end']:.3f} peak {v['peak_min']}-{v['peak_max']}")
print("wrote results/p2_numbers.json")


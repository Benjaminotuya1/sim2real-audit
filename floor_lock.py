"""Floor-Lock: does a plateau detector stop a memory-carrying controller?

The idea from Paper 1: a controller with memory keeps pushing after the
biomarker stops responding, because its measurement no longer punishes it.
A watcher that notices the flatness and freezes the dose should bound that
overshoot. This tests the claim on the dose-response curves already measured
for five model families, so it needs no new simulation of the brain itself.

Closed loop here is a static map: the effective dose a patient receives is
g * commanded dose, and the biomarker and health are read off the measured
curve. That is the same simplification pipeline.py uses for its baselines, and
it is stated as such.

Comparison per model, 8 patients with different gains:
  PI                     integral action, anti-windup, no watcher
  PI + Floor-Lock        same controller, dose frozen when the watcher fires
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "01_Bounded_Biomarker", "results")
OUT = os.path.join(HERE, "results")

KP, KI = 0.05, 0.002
STEPS = 400
TARGET = 0.03                     # drive band power to the recording floor
MAX_DOSE = 1.0
GAINS = np.linspace(0.70, 1.40, 8)


def load_curves():
    curves = {}
    v = json.load(open(os.path.join(RES, "variants.json")))
    for name, r in v.items():
        c = r["grid"]
        curves[name] = (np.array([x["a"] for x in c]),
                        np.array([x["beta"] for x in c]),
                        np.array([x["bb"] for x in c]))
    kpath = os.path.join(RES, "kuramoto.json")
    if os.path.exists(kpath):
        c = json.load(open(kpath))["grid"]
        curves["kuramoto"] = (np.array([x["a"] for x in c]),
                              np.array([x["beta"] for x in c]),
                              np.array([x["bb"] for x in c]))
    return curves


def interp(curve):
    a, b, h = curve
    return (lambda s: float(np.interp(s, a, b)),
            lambda s: float(np.interp(s, a, h)))


def plateau_edge(curve, tol=1.15):
    a, b, h = curve
    idx = np.argmax(b <= tol * TARGET) if np.any(b <= tol * TARGET) else len(a) - 1
    return float(a[idx])


def run(curve, g, watcher, slope_eps=0.02, health_eps=0.05, window=6, hold=4):
    beta_f, health_f = interp(curve)
    dose, integ, frozen = 0.0, 0.0, False
    hist = []
    dose_trace = []
    for t in range(STEPS):
        s = min(dose * g, MAX_DOSE)
        b, h = beta_f(s), health_f(s)
        hist.append((dose, b, h))
        if len(hist) > window:
            hist.pop(0)
        if watcher and not frozen and len(hist) == window:
            # local slope of the biomarker against commanded dose
            cmd = np.array([x[0] for x in hist])
            bio = np.array([x[1] for x in hist])
            hea = np.array([x[2] for x in hist])
            if cmd[-1] - cmd[0] > 1e-4:
                d_b = (bio[-1] - bio[0]) / (cmd[-1] - cmd[0])
                d_h = (hea[-1] - hea[0]) / (cmd[-1] - cmd[0])
                if abs(d_b) < slope_eps and abs(d_h) > health_eps \
                        and all(abs(bio[i + 1] - bio[i]) < slope_eps * 0.5
                                for i in range(len(bio) - 1)):
                    frozen = True
        err = b - TARGET            # positive error pushes the dose up
        if not frozen:
            integ += err
            integ = max(min(integ, MAX_DOSE / KI), 0.0)      # anti-windup
            dose = dose + KP * err + KI * integ
            dose = max(0.0, min(dose, MAX_DOSE))
        dose_trace.append(dose)
    return dict(final_dose=float(dose), frozen=frozen,
                overshoot=float(max(0.0, dose - plateau_edge(curve))),
                deep=bool(health_f(dose * g) < 0.25),
                tail=np.mean(dose_trace[-40:] if dose_trace else [0.0]))


def evaluate(curves):
    out = {}
    for name, curve in curves.items():
        edge = plateau_edge(curve)
        rows = {"edge": edge, "pi": [], "lock": []}
        for g in GAINS:
            rows["pi"].append(run(curve, g, watcher=False))
            rows["lock"].append(run(curve, g, watcher=True))
        def agg(k):
            r = rows[k]
            return dict(mean_dose=float(np.mean([x["final_dose"] for x in r]),
                       ),
                       overshoot=float(np.mean([x["overshoot"] for x in r])),
                       deep=float(np.mean([x["deep"] for x in r])),
                       froze=float(np.mean([x["frozen"] for x in r])))
        out[name] = dict(edge=edge, pi=agg("pi"), lock=agg("lock"))
    return out


if __name__ == "__main__":
    curves = load_curves()
    res = evaluate(curves)
    print(f"{'model':12s} {'edge':>6s} {'PI dose':>8s} {'over':>6s} {'deep':>5s}"
          f" {'lock dose':>10s} {'over':>6s} {'froze':>6s}")
    for k, v in res.items():
        pi, lo = v["pi"], v["lock"]
        print(f"{k:12s} {v['edge']:6.2f} {pi['mean_dose']:8.3f} "
              f"{pi['overshoot']:6.3f} {pi['deep']:5.0%} "
              f"{lo['mean_dose']:10.3f} {lo['overshoot']:6.3f} {lo['froze']:6.0%}")
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "floorlock.json"), "w"), indent=2)
    print("\nsaved results/floorlock.json")

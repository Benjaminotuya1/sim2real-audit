"""Paper 2, option 1: a plateau-aware safety layer, evaluated in a real closed
loop -- the controller writes into the simulator at every tick, not into a
stored dose-response curve.

Patient heterogeneity is modelled the way it appears clinically: the same
network, a different electrode-tissue coupling, so the dose a command delivers
is g * command with g drawn per patient. Everything else is Paper 1's model
(analysis/pipeline.py) unchanged, so the two papers describe one system.

Per patient:
  1. baseline at zero stimulation            -> normalisation
  2. open-loop ramp over 21 commands         -> ground-truth floor command
  3. PI, and PI + watchdog, each 24 ticks    -> overshoot, health, freeze rate
  4. detector ROC from the ramp traces       -> sensitivity vs premature fire
"""

import json
import os
import time

import numpy as np
from scipy.signal import welch

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)

DT = 1e-4
TAU, DELTA = 10e-3, 40e-3
THETA, KSIG, P0 = 0.5, 4.0, 0.3
FS = 1.0 / DT
K_SHUNT = 1.2
W_EE, W_EI, W_IE, W_II = 6.0, 4.0, 6.0, 2.0
BETA_LO, BETA_HI = 15.0, 30.0
TOT_LO, TOT_HI = 2.0, 60.0
T_SEG, BURN = 2.0, 0.5
NOISE_FRAC = 0.03
TARGET = 0.03
MAX_DOSE = 1.2
N_PAT = 100
STEPS = 60
DOSE_GRID = np.round(np.linspace(0.0, 1.0, 21), 3)


def sig(x):
    return 1.0 / (1.0 + np.exp(-KSIG * (x - THETA)))


def simulate(s_leak, seed=0):
    n = int(T_SEG / DT)
    dn = int(DELTA / DT)
    E = np.zeros(n)
    I = np.zeros(n)
    rng = np.random.default_rng(seed)
    E[:dn] = 0.1 + 1e-4 * rng.standard_normal(dn)
    I[0] = 0.1
    gl = 1.0 + s_leak
    for k in range(dn, n):
        inp = W_EE * E[k - dn] - W_EI * I[k - 1] + P0
        E[k] = E[k - 1] + DT / TAU * (-gl * E[k - 1] + (1 - E[k - 1]) * sig(inp))
        I[k] = I[k - 1] + DT / TAU * (-gl * I[k - 1]
                                      + (1 - I[k - 1]) * sig(W_IE * E[k - 1] - W_II * I[k - 1]))
    return E[int(BURN / DT):]


def pink(n, rng):
    w = rng.standard_normal(n)
    f = np.fft.rfftfreq(n)
    f[0] = f[1]
    x = np.fft.irfft(np.fft.rfft(w) / np.sqrt(f), n)
    return x / x.std()


def spectrum(x):
    f, p = welch(x, fs=FS, nperseg=min(8192, x.size), noverlap=min(4096, x.size // 2))
    return f, p


def powers(f, p):
    mb = (f >= BETA_LO) & (f <= BETA_HI)
    mt = (f >= TOT_LO) & (f <= TOT_HI)
    return float(p[mb].sum()), float(p[mt].sum())


class Patient:
    def __init__(self, pid, rng):
        self.pid = pid
        self.g = float(rng.uniform(0.70, 1.40))      # electrode-tissue coupling
        self.seed = int(rng.integers(0, 2**31 - 1))
        self.cache = {}
        E = self.sim(0.0)
        f, p = spectrum(E)
        self.b0, _ = powers(f, p)
        self.sd0 = float(E.std())
        pn = pink(E.size, np.random.default_rng(7 + pid))
        bn, _ = powers(*spectrum(pn))
        self.noise_sd = float(np.sqrt(NOISE_FRAC * self.b0 / bn)) if bn > 0 else 0.0
        self.ramp = None

    def sim(self, a_eff):
        key = round(a_eff, 6)
        if key not in self.cache:
            self.cache[key] = simulate(K_SHUNT * key, seed=self.seed)
        return self.cache[key]

    def measure(self, dose_cmd, t_index=0):
        a_eff = min(1.0, self.g * float(dose_cmd))
        E = self.sim(a_eff)
        noise = pink(E.size, np.random.default_rng((1000 + t_index) * 7919 + self.pid)) * self.noise_sd
        f, p = spectrum(E + noise)
        b, _ = powers(f, p)
        return b / self.b0, float(E.std()) / self.sd0

    def measure_clean(self, dose_cmd):
        a_eff = min(1.0, self.g * float(dose_cmd))
        E = self.sim(a_eff)
        f, p = spectrum(E)
        b, _ = powers(f, p)
        return b / self.b0, float(E.std()) / self.sd0

    def build_ramp(self):
        """Ground truth from the noiseless curve: the floor dose is the first
        command at which the band has actually reached the measurement floor."""
        rows = []
        for a in DOSE_GRID:
            b, h = self.measure_clean(float(a))
            rows.append({"a": float(a), "beta": float(b), "health": float(h)})
        self.ramp = rows
        betas = np.array([r["beta"] for r in rows])
        hit = np.where(betas <= 1.15 * TARGET)[0]
        self.floor_dose = float(DOSE_GRID[hit[0]]) if hit.size else float(DOSE_GRID[-1])
        self.floor_beta = float(betas.min())
        self.health_at_floor = float(rows[hit[0]]["health"]) if hit.size else float(rows[-1]["health"])
        _, h_max = self.measure_clean(1.0 / max(self.g, 1e-6))
        self.health_at_full = float(h_max)

    def interp(self):
        a = np.array([r["a"] for r in self.ramp])
        b = np.array([r["beta"] for r in self.ramp])
        h = np.array([r["health"] for r in self.ramp])
        return a, b, h


def run_controller(pat, watcher, target=0.03, kp=0.05, ki=0.002, window=6,
                   slope_eps=0.02, health_eps=0.05):
    dose, integ, frozen = 0.0, 0.0, False
    hist, trace = [], []
    fire_dose = None
    for t in range(STEPS):
        b, h = pat.measure(dose, t)
        hist.append((dose, b, h))
        if len(hist) > window:
            hist.pop(0)
        if watcher and not frozen and len(hist) == window:
            cmd = np.array([x[0] for x in hist])
            bio = np.array([x[1] for x in hist])
            hea = np.array([x[2] for x in hist])
            if cmd[-1] - cmd[0] > 1e-4:
                d_b = (bio[-1] - bio[0]) / (cmd[-1] - cmd[0])
                d_h = (hea[-1] - hea[0]) / (cmd[-1] - cmd[0])
                if abs(d_b) < slope_eps and abs(d_h) > health_eps and \
                        all(abs(bio[i + 1] - bio[i]) < slope_eps * 0.5 for i in range(len(bio) - 1)):
                    frozen = True
                    fire_dose = float(dose)
        err = b - target
        if not frozen:
            integ += err
            integ = max(min(integ, MAX_DOSE / ki), 0.0)
            dose = dose + kp * err + ki * integ
            dose = max(0.0, min(dose, MAX_DOSE))
        trace.append(dose)
    final = float(dose)
    tail = float(np.mean(trace[-8:])) if trace else 0.0
    _, h_end = pat.measure_clean(final)
    return dict(final_dose=final, tail=tail, frozen=frozen, fire_dose=fire_dose,
                health_end=h_end, trace=trace)


def detector_roc(pats):
    out = []
    for tau in np.linspace(0.02, 0.30, 12):
        for dh in np.linspace(0.05, 0.60, 12):
            tp = fp = 0
            for p in pats:
                a_arr, b_arr, h_arr = p.interp()
                fired = None
                for i in range(3, len(a_arr)):
                    j = max(0, i - 3)
                    db = (b_arr[i] - b_arr[j]) / max(1e-6, a_arr[i] - a_arr[j])
                    dhh = (h_arr[i] - h_arr[j]) / max(1e-6, a_arr[i] - a_arr[j])
                    if abs(db) < tau and abs(dhh) > dh:
                        fired = float(a_arr[i])
                        break
                if fired is None:
                    continue
                if abs(fired - p.floor_dose) <= 0.10:
                    tp += 1
                elif fired < p.floor_dose - 0.10:
                    fp += 1
            out.append(dict(tau=float(tau), dh=float(dh), tp=tp, fp=fp,
                            sens=tp / len(pats), premature=fp / len(pats)))
    return out


def summarise(rows, tag):
    agg = {}
    keys = [f"{tag}_pi_dose", f"{tag}_pi_over", f"{tag}_pi_health",
            f"{tag}_lk_dose", f"{tag}_lk_over", f"{tag}_lk_health"]
    for k in keys:
        v = np.array([r[k] for r in rows])
        agg[k] = dict(mean=float(v.mean()), sd=float(v.std()),
                      p05=float(np.percentile(v, 5)), p95=float(np.percentile(v, 95)))
    agg[f"{tag}_lk_frozen_rate"] = float(np.mean([r[f"{tag}_lk_frozen"] for r in rows]))
    agg[f"{tag}_pi_deep_rate"] = float(np.mean([r[f"{tag}_pi_health"] < 0.25 for r in rows]))
    agg[f"{tag}_lk_deep_rate"] = float(np.mean([r[f"{tag}_lk_health"] < 0.25 for r in rows]))
    agg[f"{tag}_pi_over5_rate"] = float(np.mean([r[f"{tag}_pi_over"] > 0.05 for r in rows]))
    agg[f"{tag}_lk_over5_rate"] = float(np.mean([r[f"{tag}_lk_over"] > 0.05 for r in rows]))
    return agg


def main():
    t0 = time.time()
    rng = np.random.default_rng(2026)
    pats = []
    for i in range(N_PAT):
        p = Patient(i, rng)
        p.build_ramp()
        pats.append(p)
        if i % 10 == 0:
            print(f"[ramp {i}/{N_PAT}] {time.time() - t0:.0f}s g={p.g:.2f} "
                  f"floor={p.floor_dose:.2f}", flush=True)

    rows = []
    for i, p in enumerate(pats):
        rec = dict(pid=i, g=p.g, floor=p.floor_dose, floor_beta=p.floor_beta, ramp=p.ramp,
                   health_at_floor=p.health_at_floor, health_at_full=p.health_at_full)
        for tag, tgt in (("set", 0.03), ("low", 0.01)):
            pi = run_controller(p, watcher=False, target=tgt)
            lk = run_controller(p, watcher=True, target=tgt)
            rec[f"{tag}_pi_dose"] = pi["final_dose"]
            rec[f"{tag}_pi_over"] = pi["final_dose"] - p.floor_dose
            rec[f"{tag}_pi_health"] = pi["health_end"]
            rec[f"{tag}_lk_dose"] = lk["final_dose"]
            rec[f"{tag}_lk_over"] = lk["final_dose"] - p.floor_dose
            rec[f"{tag}_lk_health"] = lk["health_end"]
            rec[f"{tag}_lk_frozen"] = lk["frozen"]
            rec[f"{tag}_lk_fire"] = lk["fire_dose"]
            rec[f"{tag}_pi_trace"] = pi["trace"]
            rec[f"{tag}_lk_trace"] = lk["trace"]
        rows.append(rec)
        if i % 10 == 0:
            print(f"[ctl {i}/{N_PAT}] {time.time() - t0:.0f}s", flush=True)

    agg = {}
    agg.update(summarise(rows, "set"))
    agg.update(summarise(rows, "low"))
    v = np.array([r["floor"] for r in rows])
    agg["floor"] = dict(mean=float(v.mean()), sd=float(v.std()),
                        p05=float(np.percentile(v, 5)), p95=float(np.percentile(v, 95)))
    agg["n"] = len(rows)

    roc = detector_roc(pats)
    best = max(roc, key=lambda r: r["sens"] - 2.0 * r["premature"])

    json.dump(dict(n_patients=N_PAT, aggregate=agg, per_patient=rows, roc=roc,
                   best=best,
                   params=dict(kp=0.05, ki=0.002, steps=STEPS, t_seg=T_SEG,
                               noise_frac=NOISE_FRAC, targets=[0.03, 0.01]),
                   ),
              open(os.path.join(OUT, "dynamic_loop.json"), "w"), indent=1)

    print("\n=== aggregate ===")
    for k, v in agg.items():
        print(k, v)
    print("\nbest detector:", best)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

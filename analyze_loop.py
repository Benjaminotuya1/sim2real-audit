"""Summarise and plot the closed-loop results (results/dynamic_loop.json)."""

import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

d = json.load(open(os.path.join(RES, "dynamic_loop.json")))
rows = d["per_patient"]
agg = d["aggregate"]
print(f"patients: {d['n_patients']}")

floor = np.array([r["floor"] for r in rows])
for tag, label in (("low", "target 0.01 (unreachable)"), ("set", "target 0.03 (at floor)")):
    pi = np.array([r[f"{tag}_pi_dose"] for r in rows])
    lk = np.array([r[f"{tag}_lk_dose"] for r in rows])
    pih = np.array([r[f"{tag}_pi_health"] for r in rows])
    lkh = np.array([r[f"{tag}_lk_health"] for r in rows])
    fr = np.mean([r[f"{tag}_lk_frozen"] for r in rows])
    print(f"\n--- {label} ---")
    print(f"floor command        mean {floor.mean():.3f}  [{floor.min():.2f}, {floor.max():.2f}]")
    print(f"PI final dose        mean {pi.mean():.3f}   over floor {np.mean(pi - floor):+.3f}")
    print(f"PI+watchdog dose     mean {lk.mean():.3f}   over floor {np.mean(lk - floor):+.3f}")
    print(f"watchdog fired       {fr:.0%}")
    print(f"health at end        PI {pih.mean():.3f}   lock {lkh.mean():.3f}")
    print(f"deep suppression     PI {np.mean(pih < 0.25):.0%}   lock {np.mean(lkh < 0.25):.0%}")

roc = d["roc"]
best = d["best"]
print(f"\ndetector grid: {len(roc)} operating points; best {best}")

fig, axes = plt.subplots(2, 2, figsize=(9, 7))
ax = axes[0, 0]
pi = np.array([r["low_pi_dose"] for r in rows])
lk = np.array([r["low_lk_dose"] for r in rows])
ax.scatter(floor, pi, s=14, alpha=0.7, label="PI")
ax.scatter(floor, lk, s=14, alpha=0.7, label="PI + watchdog")
lim = [0, max(1.2, float(max(pi.max(), lk.max())))]
ax.plot(lim, lim, "k--", lw=1, label="dose = floor")
ax.set_xlabel("ground-truth floor command")
ax.set_ylabel("final command")
ax.set_title("A  target set below the floor")
ax.legend(fontsize=8)

ax = axes[0, 1]
ex = rows[int(np.argmin([abs(r["floor"] - 0.36) for r in rows]))]
ax.plot(ex["low_pi_trace"], label="PI", lw=1.4)
ax.plot(ex["low_lk_trace"], label="PI + watchdog", lw=1.4)
ax.axhline(ex["floor"], color="k", ls="--", lw=1)
ax.set_xlabel("control tick")
ax.set_ylabel("commanded dose")
ax.set_title("B  one patient")
ax.legend(fontsize=8)

ax = axes[1, 0]
pih = np.array([r["low_pi_health"] for r in rows])
lkh = np.array([r["low_lk_health"] for r in rows])
bins = np.linspace(0, 1, 26)
ax.hist(pih, bins=bins, alpha=0.6, label="PI")
ax.hist(lkh, bins=bins, alpha=0.6, label="PI + watchdog")
ax.axvline(0.25, color="r", ls=":", lw=1.2)
ax.set_xlabel("health at end (STD / baseline)")
ax.set_ylabel("patients")
ax.set_title("C  tissue left at the end")
ax.legend(fontsize=8)

ax = axes[1, 1]
sens = np.array([r["sens"] for r in roc])
prem = np.array([r["premature"] for r in roc])
ax.scatter(prem, sens, s=18)
ax.plot([0, 1], [0, 1], "k--", lw=1)
ax.set_xlabel("premature-fire rate (stops a working dose)")
ax.set_ylabel("fires within reach of the floor")
ax.set_title("D  watchdog operating characteristic")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1.02)

plt.tight_layout()
for ext in ("png", "pdf"):
    plt.savefig(os.path.join(FIG, f"Fig1_closed_loop.{ext}"), dpi=300)
print("\nwrote figures/Fig1_closed_loop.png/.pdf")

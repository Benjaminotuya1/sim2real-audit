"""Combine the two safety-layer runs (slope watchdog, floor threshold) with the
plain PI loop and produce the Paper 2 evidence table and figure."""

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

a = json.load(open(os.path.join(RES, "dynamic_loop.json")))
b = json.load(open(os.path.join(RES, "floor_lock_threshold.json")))
rows = a["per_patient"]
brows = b["per_patient"]

floor = np.array([r["floor"] for r in rows])
assert np.allclose(floor, np.array([r["floor"] for r in brows]))

designs = {
    "PI only": ([r["low_pi_dose"] for r in rows], [r["low_pi_health"] for r in rows], None),
    "PI + slope watchdog": ([r["low_lk_dose"] for r in rows], [r["low_lk_health"] for r in rows],
                            [r["low_lk_frozen"] for r in rows]),
    "PI + floor threshold": ([r["low_fl_dose"] for r in brows], [r["low_fl_health"] for r in brows],
                             [r["low_fl_frozen"] for r in brows]),
}

print("target 0.01 (below the floor), 100 patients")
print(f"{'design':24s} {'dose':>7s} {'over':>7s} {'health':>7s} {'deep':>6s} {'fired':>6s}")
table = {}
for name, (dose, health, frozen) in designs.items():
    dose = np.array(dose, dtype=float)
    health = np.array(health, dtype=float)
    over = dose - floor
    fired = float(np.mean(frozen)) if frozen is not None else float("nan")
    row = dict(dose=float(dose.mean()), over=float(over.mean()), over_sd=float(over.std()),
               health=float(health.mean()), deep=float(np.mean(health < 0.25)),
               fired=fired)
    table[name] = row
    print(f"{name:24s} {row['dose']:7.3f} {row['over']:+7.3f} {row['health']:7.3f} "
          f"{row['deep']:6.0%} {fired:6.0%}")

# how far past the floor the loop had already gone when the watchdog fired
lat = []
for r in brows:
    if not r["low_fl_frozen"]:
        continue
    lat.append((r["low_fl_fire"] - r["floor"]))
print(f"\nfloor-threshold fires at floor + {np.mean(lat):.3f} dose on average "
      f"(n={len(lat)})")
lat2 = [(r["low_lk_fire"] - r["floor"]) for r in rows if r["low_lk_frozen"]]
print(f"slope watchdog fires at floor + {np.mean(lat2):.3f} dose on average (n={len(lat2)})")

fig, axes = plt.subplots(2, 2, figsize=(9.2, 7.2))
ax = axes[0, 0]
for i, (name, (dose, health, frozen)) in enumerate(designs.items()):
    ax.scatter(floor + 0.004 * i, np.array(dose, dtype=float), s=12, alpha=0.65, label=name)
ax.plot([0, 0.55], [0, 0.55], "k--", lw=1)
ax.set_xlabel("ground-truth floor command")
ax.set_ylabel("final command")
ax.set_title("A  how far the loop ends up")
ax.legend(fontsize=7)

ax = axes[0, 1]
ex = None
for r in brows:
    if r["low_fl_frozen"] and abs(r["floor"] - 0.30) < 0.02:
        ex = r
        break
if ex is None:
    ex = brows[0]
idx = ex["pid"]
ax.plot(rows[idx]["low_pi_trace"], lw=1.3, label="PI only")
ax.plot(rows[idx]["low_lk_trace"], lw=1.3, label="PI + slope watchdog")
ax.plot(ex["low_fl_trace"], lw=1.3, label="PI + floor threshold")
ax.axhline(ex["floor"], color="k", ls="--", lw=1, label="floor")
ax.set_xlabel("control tick")
ax.set_ylabel("commanded dose")
ax.set_title(f"B  patient {idx}")
ax.legend(fontsize=7)

ax = axes[1, 0]
names = list(designs)
deep = [table[n]["deep"] for n in names]
ax.bar(range(len(names)), deep, color=["#4C78A8", "#F58518", "#54A24B"])
ax.set_xticks(range(len(names)))
ax.set_xticklabels(["PI", "slope\nwatchdog", "floor\nthreshold"], fontsize=8)
ax.set_ylabel("patients with health < 0.25")
ax.set_title("C  deep suppression at the end")
for i, v in enumerate(deep):
    ax.text(i, v + 0.02, f"{v:.0%}", ha="center", fontsize=8)

ax = axes[1, 1]
lat3 = [(r["low_fl_fire"] - r["floor"]) for r in brows if r["low_fl_frozen"]]
lat4 = [(r["low_lk_fire"] - r["floor"]) for r in rows if r["low_lk_frozen"]]
bins = np.linspace(0, 0.6, 16)
ax.hist(lat4, bins=bins, alpha=0.6, label="slope watchdog")
ax.hist(lat3, bins=bins, alpha=0.6, label="floor threshold")
ax.set_xlabel("dose already delivered past the floor when it fired")
ax.set_ylabel("patients")
ax.set_title("D  how late the freeze comes")
ax.legend(fontsize=8)

plt.tight_layout()
for ext in ("png", "pdf"):
    plt.savefig(os.path.join(FIG, f"Fig1_safety_layer.{ext}"), dpi=300)

json.dump(dict(table=table, n=len(rows),
               latency=dict(floor_threshold=float(np.mean(lat3)),
                            slope_watchdog=float(np.mean(lat4))),
               peak_pi_over=float(np.mean(np.array([r["low_pi_dose"] for r in rows]) - floor))),
          open(os.path.join(RES, "paper2_summary.json"), "w"), indent=1)
print("\nwrote figures/Fig1_safety_layer.png/.pdf and results/paper2_summary.json")

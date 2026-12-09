"""Graphical abstract for Paper 2: 1328 x 531 px."""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
OUT = os.path.join(HERE, "figures")

N = json.load(open(os.path.join(RES, "p2_numbers.json")))
var = json.load(open(os.path.join(P1, "variants.json")))
var["kuramoto"] = json.load(open(os.path.join(P1, "kuramoto.json")))

fig = plt.figure(figsize=(6.64, 2.655), dpi=200)
gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 0.85, 0.95], wspace=0.42,
                      left=0.055, right=0.975, top=0.80, bottom=0.15)

# ---- panel A: the signature in the one class that has it
ax = fig.add_subplot(gs[0, 0])
g = var["shunt_rate"]["grid"]
a = [r["a"] for r in g]
beta = [r["beta"] / g[0]["beta"] for r in g]
bb = [r["bb"] / g[0]["bb"] for r in g]
ax.plot(a, beta, color="#111111", lw=2.0)
ax.plot(a, bb, color="#b45309", lw=2.0)
ax.axhline(0.030, color="#999999", lw=0.7, ls=":")
ax.axvline(0.36, color="#999999", lw=0.7, ls="--")
ax.text(0.40, 0.135, "band flat from 0.36", fontsize=6.3, color="#111111")
ax.text(0.60, 0.66, "broadband\nstill falling", fontsize=6.3, color="#b45309")
ax.set_title("a  one class has the signature", fontsize=7.4, loc="left")
ax.set_xlabel("stimulation amplitude", fontsize=6.5)
ax.set_ylabel("power / unstimulated", fontsize=6.5)
ax.tick_params(labelsize=5.8)
ax.spines[["top", "right"]].set_visible(False)

# ---- panel B: all three designs overshoot
ax = fig.add_subplot(gs[0, 1])
names = ["PI", "slope", "threshold"]
overs = [N["pi"]["low"]["over"], N["slope"]["low"]["over"],
         N["threshold"]["low"]["over"]]
cols = ["#2b5c9b", "#e08b2f", "#3f8f4f"]
ax.bar(range(3), overs, color=cols, width=0.6)
ax.axhline(0, color="#111111", lw=1.0)
ax.text(-0.35, 0.02, "floor", fontsize=6.0, color="#111111", ha="left")
for i, v in enumerate(overs):
    ax.text(i, v + 0.012, f"+{v:.2f}", fontsize=6.0, ha="center")
ax.set_xticks(range(3))
ax.set_xticklabels(names, fontsize=6.0)
ax.set_ylim(0, 0.52)
ax.set_ylabel("dose past the floor", fontsize=6.5)
ax.set_title("b  all three designs overshoot", fontsize=7.4, loc="left")
ax.tick_params(labelsize=5.8)
ax.spines[["top", "right"]].set_visible(False)

# ---- panel C: one of five classes
ax = fig.add_subplot(gs[0, 2])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.set_title("c  one of five model classes", fontsize=7.4, loc="left")
rows = [("shunting rate", True), ("additive drive", False),
        ("piecewise", False), ("Stuart-Landau", False), ("Kuramoto pool", False)]
for i, (label, ok) in enumerate(rows):
    y = 0.86 - i * 0.175
    ax.text(0.34, y, label, fontsize=6.4, va="center")
    ax.text(0.06, y, "yes" if ok else "no", fontsize=6.4, va="center",
            color="#2e7d32" if ok else "#a11a1a", fontweight="bold" if ok else "normal")


fig.text(0.055, 0.93, "A single-band dose limit fires late, and only one model "
         "class gives it something to fire on", fontsize=8.2, fontweight="bold")

fig.savefig(os.path.join(OUT, "GA_paper2.png"), dpi=200)
print("saved GA_paper2.png",
      os.path.getsize(os.path.join(OUT, "GA_paper2.png")), "bytes")




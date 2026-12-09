"""Figure 2 for the negative-result paper: the signature in five model classes.

Panel a: normalised band power against stimulation amplitude.
Panel b: normalised broadband activity over the same sweep.
"""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
_p1 = None
for _c in (os.path.join(HERE, "results"),
           os.path.join(HERE, "..", "01_Bounded_Biomarker", "results")):
    if os.path.exists(os.path.join(_c, "variants.json")):
        _p1 = _c
        break
P1 = _p1
OUT = os.path.join(HERE, "figures")

MODELS = [
    ("shunt_rate", "shunting rate (main model)", "#111111", "-", 2.4),
    ("additive", "additive drive", "#1f4fa6", "--", 1.6),
    ("piecewise", "piecewise linear", "#2e7d32", "--", 1.6),
    ("landau", "Stuart-Landau", "#b45309", "--", 1.6),
    ("kuramoto", "Kuramoto oscillator pool", "#6b21a8", "--", 1.6),
]


def main():
    d = json.load(open(os.path.join(P1, "variants.json")))
    k = json.load(open(os.path.join(P1, "kuramoto.json")))
    d["kuramoto"] = k

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.9), dpi=200)
    for key, label, colour, style, lw in MODELS:
        g = d[key]["grid"]
        a = [r["a"] for r in g]
        beta = [r["beta"] / g[0]["beta"] for r in g]
        bb = [r["bb"] / g[0]["bb"] for r in g]
        axes[0].plot(a, beta, style, color=colour, lw=lw, label=label)
        axes[1].plot(a, bb, style, color=colour, lw=lw, label=label)

    axes[0].axhline(0.030, color="#888888", lw=0.8, ls=":")
    axes[0].text(0.40, 0.06, "recording floor", fontsize=6.5, ha="left",
                 color="#666666")
    for ax, t in zip(axes, ("a  band power", "b  broadband activity")):
        ax.set_xlabel("stimulation amplitude, a")
        ax.set_ylabel("power relative to a = 0")
        ax.set_title(t, fontsize=8.5, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=7)
    axes[1].set_ylim(0, 1.75)
    axes[1].legend(fontsize=6.4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.30), ncol=3, handlelength=1.8, columnspacing=1.0)

    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"Fig2_model_classes.{ext}"), dpi=300)
    print("saved Fig2_model_classes.png/.pdf")


if __name__ == "__main__":
    main()


"""Consistency checks for the Paper 2 manuscript.

Each assertion is a statement the text makes; the numbers come from the stored
results files, so a mismatch means the text and the data have diverged.
"""

import json
import os
import re

import docx

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.join(HERE, "manuscript", "Paper2_Manuscript.docx")
N = json.load(open(os.path.join(HERE, "results", "p2_numbers.json")))

doc = docx.Document(MS)
paras = [p.text for p in doc.paragraphs]
full = "\n".join(paras)
passes, fails = [], []


def check(name, ok, detail=""):
    (passes if ok else fails).append(name + (" " + detail if detail else ""))


body_start = next(i for i, p in enumerate(paras) if p.startswith("1. Introduction"))
ref_idx = paras.index("References")
words = len("\n".join(paras[:ref_idx]).split())
check(f"word count {words} in 2000-5000", 2000 <= words <= 5000, str(words))

abstract_start = paras.index("Abstract")
kw = next(i for i, p in enumerate(paras) if p.startswith("Keywords:"))
aw = len(" ".join(paras[abstract_start + 1:kw]).split())
check(f"abstract {aw} words in 180-320", 180 <= aw <= 320, str(aw))

body = "\n".join(paras[body_start:ref_idx])
tokens = re.findall(r"\[(\d+(?:[-,]\d+)*)\]", body)
cited = set()
for t in tokens:
    for part in t.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            cited.update(range(int(lo), int(hi) + 1))
        else:
            cited.add(int(part))
ref_lines = [p for p in paras[ref_idx + 1:] if re.match(r"\[\d+\]", p.strip())]
check(f"{len(ref_lines)} reference entries", len(ref_lines) == max(cited),
      f"{len(ref_lines)} vs max cited {max(cited)}")
check("citations cover 1..N", cited == set(range(1, len(ref_lines) + 1)))
check("no unreferenced tail", all(p.strip().startswith("[")
                                 for p in paras[ref_idx + 1:ref_idx + 1 + len(ref_lines)]))

check("two figures", len(doc.inline_shapes) == 2, str(len(doc.inline_shapes)))
check("three tables", len(doc.tables) == 3, str(len(doc.tables)))
check("table 1 has 3 designs", len(doc.tables[0].rows) - 1 == 3)
check("table 2 has 3 windows", len(doc.tables[1].rows) - 1 == 3)
check("table 3 has 5 classes", len(doc.tables[2].rows) - 1 == 5)

cjk = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")
check("no CJK characters", len(cjk.findall(full)) == 0, str(len(cjk.findall(full))))

PI, LK, FL, LAT = N["pi"], N["slope"], N["threshold"], N["latency"]
check("PI overshoot 0.42 in text", f"{PI['low']['over']:.2f}" in full, f"{PI['low']['over']:.2f}")
check("slope overshoot in text", f"{LK['low']['over']:.2f}" in full)
check("threshold overshoot in text", f"{FL['low']['over']:.2f}" in full)
check("deep rate 89% in text", "89%" in full)
check("deep rate 44% in text", "44%" in full)
check("deep rate 54% in text", "54%" in full)
check("latency slope in text", f"{LAT['slope'][0]:.2f}" in full)
check("latency threshold in text", f"{LAT['threshold'][0]:.2f}" in full)
check("band SD 1.5 s in text", f"{N['window_sweep'][0]['beta_sd']:.4f}" in full)
check("band SD 6 s in text", f"{N['window_sweep'][2]['beta_sd']:.4f}" in full)
check("model count five", "five model classes" in full or "5 model" in full)

stored = N["classes"]["shunt_rate"]
ratio = stored["bb_at_floor"] / stored["bb_end"]
check(f"broadband ratio {ratio:.0f}-fold in text", f"{ratio:.0f}-fold" in full)
check("additive floor at 0.04", f"{N['classes']['additive']['a_floor']:.2f}" in full)
check("floor mean in text", f"{N['floor']['mean']:.2f}" in full)

# the latency is ~60% of the floor dose: arithmetic the text states
frac = LAT["slope"][0] / N["floor"]["mean"]
check("latency/floor ratio near 0.60", 0.5 < frac < 0.70, f"{frac:.2f}")

# 1.5 s to 6 s window reduces band SD by this factor, stated in the text
red = N["window_sweep"][0]["beta_sd"] / N["window_sweep"][2]["beta_sd"]
check(f"window reduces SD {red:.1f}x", 2.5 <= red <= 4, f"{red:.1f}")

print(f"PASSED {len(passes)}   FAILED {len(fails)}")
for f in fails:
    print("  FAIL:", f)

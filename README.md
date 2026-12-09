# Closed-loop dose limiting: code for the two negative results

This directory contains the simulations behind the manuscript
"Dose limiting on a single band-limited biomarker is model-specific and cannot
be timed at the floor: two negative results".

## Reproducing the numbers

```
python make_p2_numbers.py      # collapses the raw runs into results/p2_numbers.json
python make_fig2.py            # Figure 2 (five model classes)
python build_p2.py             # writes manuscript/Paper2_Manuscript.docx
python verify_p2.py            # 27 consistency checks between text and data
python export_p2.py            # docx -> pdf (needs Word)
```

The closed loop itself is produced by `dynamic_closed_loop.py` (proportional-
integral control plus the slope watchdog), `floor_threshold_lock.py` (the
threshold lock), and `window_sweep.py` (the 1.5 / 3 / 6 s sweep). Each writes a
JSON file into `results/`, and nothing in the manuscript is typed by hand.

## What each script does

| script | role |
| --- | --- |
| `dynamic_closed_loop.py` | the patient, the estimator, PI control, slope watchdog; 100 patients |
| `floor_threshold_lock.py` | the threshold lock (margin 1.10, four-tick confirmation) |
| `window_sweep.py` | repeats the threshold lock at 1.5, 3 and 6 s windows |
| `make_p2_numbers.py` | pulls every reported statistic into one file |
| `make_fig2.py` | reads the five model-class sweeps and draws Figure 2 |
| `build_p2.py` | assembles the manuscript from `p2_numbers.json` and Crossref references |
| `verify_p2.py` | checks word count, citation coverage, table shapes, and every quoted number |
| `landscape_openneuro.py`, `nemar_probe.py`, `probe_*.py` | the archive audit reported in Section 3.4 |

## Conventions

Dose is a command bounded at 1.2 (the ground-truth ramp covers 0 to 1.0); effective amplitude is `min(1, g * dose)` where
`g` is the electrode-tissue coupling of the patient, drawn from U(0.70, 1.40).
The ground-truth floor is the first command at which band power, measured with
no noise, comes within 15% of the 0.030 measurement floor. Overshoot and
detection latency are both expressed in dose units, and latency is only defined
for patients whose watchdog fired.

## Caveats

The model is a rate model without spikes, the noise is pink at 3% fractional
error, and the controllers are deliberately simple. The four alternative model
classes in `../results/variants.json` and `../results/kuramoto.json` are
calibrated only at zero stimulation: band power and peak frequency are matched
there, and nothing else is tuned.


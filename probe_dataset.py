"""Probe the NEMAR nm000405 archive: download one BrainVision run and
measure the real spectral floor, so any later noise model is calibrated to
measured data rather than invented.

Writes probe/probe_stats.json.
"""
import io
import json
import os
import urllib.request

import numpy as np
from scipy.signal import welch

BASE = "https://data.nemar.org/nm000405/v1.0.3"
SUB, SES, RUN = "sub-000", "ses-right", "run-0"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe")
os.makedirs(OUT, exist_ok=True)

STEM = f"{SUB}_{SES}_task-force_{RUN}_desc-1kHz_ieeg"
DIR = f"{BASE}/{SUB}/{SES}/ieeg"


def fetch(name, path):
    url = f"{DIR}/{name}"
    if not os.path.exists(path):
        urllib.request.urlretrieve(url, path)
        print("downloaded", name, os.path.getsize(path), "B")
    return path


def parse_vhdr(path):
    txt = open(path, "r", encoding="utf-8", errors="ignore").read()
    meta = {}
    for k, keys in {"n_channels": ["NumberOfChannels"],
                    "fs": ["SamplingInterval"],
                    "binary": ["BinaryFormat"],
                    "orient": ["DataOrientation"]}.items():
        for line in txt.splitlines():
            for kk in keys:
                if line.startswith(kk):
                    v = line.split("=", 1)[1].strip()
                    meta[k] = v
    meta["fs"] = 1e6 / float(meta["fs"].split()[0]) if "fs" in meta else 1000.0
    meta["n_channels"] = int(meta["n_channels"])
    return meta


def load_bv(prefix, meta):
    raw = np.fromfile(prefix + ".eeg", dtype="<i2")
    n, fs = meta["n_channels"], meta["fs"]
    assert raw.size % n == 0, (raw.size, n)
    data = raw.reshape(-1, n).T  # channels x samples, multiplexed
    nchan_fac = float(1.0)
    # BrainVision stores values in microvolts scaled by the resolution in vhdr;
    # for spectral ratios a constant scale cancels, so it is ignored here.
    return data.astype(float) * nchan_fac, fs


def spectra(x, fs):
    f, p = welch(x, fs=fs, nperseg=2048, noverlap=1024, detrend="constant")
    return f, p


def band(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return float(np.trapezoid(p[m], f[m]))


def main():
    vhdr = fetch(STEM + ".vhdr", os.path.join(OUT, STEM + ".vhdr"))
    ch = fetch(f"{SUB}_{SES}_task-force_{RUN}_channels.tsv",
               os.path.join(OUT, "channels.tsv"))
    fetch(STEM + ".eeg", os.path.join(OUT, STEM + ".eeg"))

    meta = parse_vhdr(vhdr)
    data, fs = load_bv(os.path.join(OUT, STEM), meta)
    print(f"loaded {data.shape[0]} ch x {data.shape[1]} samples at {fs:.0f} Hz "
          f"({data.shape[1]/fs:.1f} s)")

    names = []
    with open(ch, encoding="utf-8") as fh:
        header = fh.readline()
        for line in fh:
            names.append(line.split("\t")[0])

    stats = {"subject": SUB, "session": SES, "run": RUN,
             "n_channels": int(data.shape[0]), "fs": fs,
             "duration_s": float(data.shape[1] / fs), "channels": []}

    for i, nm in enumerate(names[:data.shape[0]]):
        f, p = spectra(data[i], fs)
        total = band(f, p, 2, 60)
        beta = band(f, p, 15, 30)
        low = band(f, p, 2, 10)
        line = band(f, p, 49, 51) + band(f, p, 59, 61)
        pk = f[(f >= 10) & (f <= 40)][
            np.argmax(p[(f >= 10) & (f <= 40)])]
        stats["channels"].append({
            "index": i, "name": nm,
            "broadband_2_60": total, "beta_15_30": beta, "low_2_10": low,
            "line_49_51_59_61": line,
            "beta_fraction": beta / total if total else float("nan"),
            "peak_hz_10_40": float(pk),
        })
        print(f"{i:2d} {nm:24s} beta/bb={beta/total:.3f} "
              f"peak@10-40Hz={pk:5.1f} Hz  line/total={line/total:.3f}")

    path = os.path.join(OUT, "probe_stats.json")
    json.dump(stats, open(path, "w", encoding="utf-8"), indent=2)
    print("saved", path)


if __name__ == "__main__":
    main()

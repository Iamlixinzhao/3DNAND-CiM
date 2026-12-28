#!/usr/bin/env python3
"""
Calibration: does the open-source simulator ngspice give the same answers as LTspice?

Background
----------
Xinzhao's original accuracy study was run in LTspice (a free but closed-source,
Windows/macOS circuit simulator). To let anyone reproduce it without LTspice, the
study was replayed in ngspice (open source, runs on Linux/macOS/Windows).

This script rebuilds the same 128-bit / 256-cell circuit from the saved inputs
(reference/ltspice_reference_128bit.npz: the exact word-line voltages, the exact
mismatch positions of every Hamming distance h = 0..128, and the bit-line currents
that LTspice computed) and compares every read:

  * decision: is the bit-line current >= 100 nA ("sensed on") or not?
  * current value: how far is the ngspice current from the LTspice current?

Verified result (Dec 2026, ngspice-44.2): 64,500 reads, 0 decision differences,
median relative current difference about 6.5e-7, largest absolute difference 4.8 nA
(the decision threshold is 100 nA).

Usage
-----
  python3 run_calibration.py           # same as --quick
  python3 run_calibration.py --quick   # replay 50 reads x 9 distances live (seconds),
                                       # then print the stored full 64,500-read result
  python3 run_calibration.py --full    # replay all 500 reads x 129 distances (64,500 reads)
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REF = HERE / "reference"
RESULTS = HERE / "results"
WORK = RESULTS / "_work"
I_SENSE = 100e-9


def write_netlist(path, masks, gates):
    """Same circuit as the original LTspice decks (Level-1 LVT/HVT, V_BL = 0.7 V, 8 V pass gates).
    The LTspice 'V=table(...)' sources are replaced by DC sources whose value is set
    before every read with the ngspice 'alter' command."""
    bits = 128
    L = ["* 128-bit / 256-cell calibration deck rebuilt from the saved LTspice inputs",
         ".model LVT NMOS(Level=1 VTO=-2.369 KP=200u LAMBDA=0.02)",
         ".model HVT NMOS(Level=1 VTO=5.312 KP=200u LAMBDA=0.02)",
         "VREAD_HIGH VREAD_HIGH 0 8.0"]
    for b in range(1, bits + 1):
        L.append(f"VP{b:03d} P{b:03d} 0 DC 0")
    for h in sorted(masks):
        tag = f"H{h:03d}"
        L.append(f"VBL{tag} BL{tag} 0 0.7")
        upper = f"BL{tag}"
        for bit in range(1, bits + 1):
            first, second = ("LVT", "HVT") if masks[h][bit - 1] else ("HVT", "LVT")
            mid = f"N{tag}_{2*bit-1:03d}"
            low = "0" if bit == bits else f"N{tag}_{2*bit:03d}"
            L.append(f"M{tag}_{2*bit-1} {upper} VREAD_HIGH {mid} {mid} {first} W=10u L=1u")
            L.append(f"M{tag}_{2*bit} {mid} P{bit:03d} {low} {low} {second} W=10u L=1u")
            upper = low
    L.append(".control")
    names = " ".join(f"i(vblh{h:03d})" for h in sorted(masks))
    for k in range(len(gates)):
        for b in range(1, bits + 1):
            L.append(f"alter vp{b:03d} = {gates[k, b-1]:.12g}")
        L.append("op")
        L.append("print " + names)
    L.append(".endc")
    L.append(".end")
    path.write_text("\n".join(L) + "\n")


def parse_currents(text, hs):
    names = [f"h{h:03d}" for h in hs]
    rows = []
    for blk in text.split(f"i(vbl{names[0]}) = ")[1:]:
        vals = [float(blk.split("\n")[0])]
        for nm in names[1:]:
            vals.append(float(re.search(rf"i\(vbl{nm}\) = (\S+)", blk).group(1)))
        rows.append(vals)
    return -np.array(rows).reshape(-1, len(hs))


def run_job(job):
    gi, ci, hs, masks, gates = job
    f = WORK / f"g{gi:02d}_c{ci:03d}.cir"
    write_netlist(f, {h: masks[h] for h in hs}, gates)
    p = subprocess.run(["ngspice", "-b", str(f)], capture_output=True, text=True)
    A = parse_currents(p.stdout, hs)
    if A.shape[0] != len(gates):  # rare DC convergence failure: retry with gmin = 1e-11 S
        f.write_text(f.read_text().replace("VREAD_HIGH VREAD_HIGH", ".options gmin=1e-11\nVREAD_HIGH VREAD_HIGH", 1))
        p = subprocess.run(["ngspice", "-b", str(f)], capture_output=True, text=True)
        A = parse_currents(p.stdout, hs)
    if A.shape != (len(gates), len(hs)):
        raise RuntimeError(f"ngspice failed on {f}\n" + p.stdout[-1500:])
    f.unlink()
    return gi, ci, A


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--quick", action="store_true")
    g.add_argument("--full", action="store_true")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    args = ap.parse_args()
    full = args.full
    if shutil.which("ngspice") is None:
        print("ERROR: ngspice not found on PATH", file=sys.stderr)
        return 2
    RESULTS.mkdir(exist_ok=True)
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)

    ref = np.load(REF / "ltspice_reference_128bit.npz")
    gates_all, masks_all, LT = ref["gates"], ref["masks"].astype(bool), ref["ltspice_A"]
    if full:
        hs_run, n_reads = list(range(129)), 500
    else:
        hs_run, n_reads = [0, 16, 32, 48, 64, 80, 96, 112, 128], 50
    masks = {h: masks_all[h] for h in hs_run}
    gates = gates_all[:n_reads]

    groups = [hs_run[i:i + 5] for i in range(0, len(hs_run), 5)]
    jobs = []
    for gi, gh in enumerate(groups):
        for ci, a in enumerate(range(0, n_reads, 10)):
            jobs.append((gi, ci, gh, masks, gates[a:a + 10]))
    t0 = time.time()
    NG = np.zeros((n_reads, len(hs_run)))
    col = {h: i for i, h in enumerate(hs_run)}
    with ThreadPoolExecutor(args.jobs) as pool:
        for gi, ci, A in pool.map(run_job, jobs):
            for k, h in enumerate(groups[gi]):
                NG[ci * 10: ci * 10 + A.shape[0], col[h]] = A[:, k]
    elapsed = time.time() - t0
    shutil.rmtree(WORK, ignore_errors=True)

    L = LT[:n_reads][:, hs_run]
    on_ng, on_lt = NG >= I_SENSE, L >= I_SENSE
    diffs = int(np.count_nonzero(on_ng != on_lt))
    res = dict(mode="full" if full else "quick",
               reads_replayed=int(NG.size),
               distances=hs_run,
               decision_disagreements_vs_ltspice=diffs,
               max_abs_current_diff_nA=float(np.max(np.abs(NG - L)) * 1e9),
               median_rel_current_diff=float(np.median(np.abs(NG - L) / np.abs(L))),
               elapsed_s=round(elapsed, 1))
    with open(RESULTS / f"calibration_{res['mode']}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["h", "reads", "ngspice_count", "ltspice_count", "decision_differences", "max_abs_current_diff_nA"])
        for i, h in enumerate(hs_run):
            w.writerow([h, n_reads, int(on_ng[:, i].sum()), int(on_lt[:, i].sum()),
                        int(np.count_nonzero(on_ng[:, i] != on_lt[:, i])),
                        f"{np.max(np.abs(NG[:, i] - L[:, i])) * 1e9:.4f}"])
    verified = json.load(open(REF / "calibration_summary_verified.json"))
    res["stored_full_verification"] = {k: verified[k] for k in verified if not k.endswith("counts")}
    (RESULTS / f"calibration_{res['mode']}.json").write_text(json.dumps(res, indent=2) + "\n")

    print(f"  live replay ({res['mode']}): {res['reads_replayed']} reads, "
          f"{diffs} decision differences vs LTspice, max |dI| = {res['max_abs_current_diff_nA']:.3f} nA, "
          f"median relative diff = {res['median_rel_current_diff']:.2e} ({elapsed:.1f} s)")
    print(f"  stored full verification: {verified['decisions']} reads, "
          f"{verified['decision_disagreements_vs_ltspice']} decision differences, "
          f"max |dI| = {verified['max_abs_current_diff_A'] * 1e9:.2f} nA, "
          f"median relative diff = {verified['median_rel_current_diff']:.2e}")
    print(f"  wrote results/calibration_{res['mode']}.csv and .json")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Prospective LTspice check of a bias predicted by the analytical model.

Vlow=5.531 V, sigma=0.100 V is the rounded midpoint of the analytical
h=32..96 count-dynamic-range interval; it was absent from the saved pilot.
No model parameters are adjusted using this check.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from stack_model import probability_curve

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "bias_sigma_study"))
from analyze_vread_calibration import read_raw  # noqa: E402
from fast_solver import sensed_on_many  # noqa: E402
from run_study import ISENSE, LTSPICE, currents, make_netlist  # noqa: E402

BITS = 128
HS = tuple(range(0, BITS + 1, 16))
VREAD = 5.531
SIGMA = .100
READS = 200
SEED = 20261019


def wilson_interval(successes: int, trials: int) -> tuple[float, float]:
    z = 1.959963984540054
    p = successes / trials
    den = 1 + z*z/trials
    center = (p + z*z/(2*trials)) / den
    half = z * np.sqrt(p*(1-p)/trials + z*z/(4*trials*trials)) / den
    return float(center-half), float(center+half)


def main() -> None:
    rng = np.random.default_rng(SEED)
    placement = {h: set(map(int, rng.choice(np.arange(1, BITS+1), size=h,
                                          replace=False))) for h in HS}
    path = ROOT / "predicted_v5531_s100_200reads.net"
    make_netlist(path, BITS, placement, VREAD, SIGMA, READS, 12001,
                 save_wl=True)
    raw = path.with_suffix(".raw")
    if not raw.exists():
        result = subprocess.run([str(LTSPICE), "-b", str(path)], cwd=ROOT,
                                capture_output=True, text=True, timeout=600)
        if result.returncode or not raw.exists():
            raise RuntimeError(f"LTspice failed: {result.returncode}: "
                               f"{result.stdout[-1000:]} {result.stderr[-1000:]}")
    names, records = read_raw(raw)
    data = np.asarray(records, dtype=float)
    if len(data) != READS:
        raise RuntimeError(f"Incomplete LTspice output: {len(data)}/{READS}")
    valid, amps = currents(names, data, HS)
    if not valid.all():
        raise RuntimeError(f"Only {int(valid.sum())}/{READS} operating points valid")
    index = {name.lower(): i for i, name in enumerate(names)}
    gates = np.column_stack([data[:, index[f"v(p{bit:02d})"]]
                             for bit in range(1, BITS+1)])
    masks = np.zeros((len(HS), BITS), dtype=bool)
    for i, h in enumerate(HS):
        if h:
            masks[i, np.array(sorted(placement[h])) - 1] = True
    fast = sensed_on_many(gates, masks, ISENSE)
    predicted = probability_curve(BITS, VREAD, SIGMA)
    rows = []
    decision_errors = 0
    for i, h in enumerate(HS):
        actual = amps[h] >= ISENSE
        decision_errors += int(np.count_nonzero(actual != fast[:, i]))
        count = int(actual.sum())
        lo, hi = wilson_interval(count, READS)
        rows.append({
            "h": h, "vread_low_V": VREAD, "sigma_scale_V": SIGMA,
            "reads": READS, "ltspice_on_count": count,
            "ltspice_p_on": count/READS,
            "analytical_p_on": float(predicted[h]),
            "analytical_expected_count": READS * float(predicted[h]),
            "wilson95_low": lo, "wilson95_high": hi,
            "prediction_in_pointwise_wilson95": bool(lo <= predicted[h] <= hi),
            "fast_solver_on_count_same_gates": int(fast[:, i].sum()),
        })
    with (ROOT / "prospective_ltspice_comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    stats = {"vread_low_V": VREAD, "sigma_scale_V": SIGMA,
             "reads": READS, "candidate_h": HS,
             "valid_operating_points": int(valid.sum()),
             "circuit_sense_decisions": READS*len(HS),
             "fast_solver_decision_disagreements": decision_errors,
             "pointwise_CIs_containing_analytical_prediction": sum(
                 r["prediction_in_pointwise_wilson95"] for r in rows)}
    (ROOT / "prospective_ltspice_summary.json").write_text(
        json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.plot(range(BITS+1), READS*predicted, lw=2.4, color="#D58035",
            label="Analytical prediction before LTspice")
    actual_counts = np.array([r["ltspice_on_count"] for r in rows])
    lows = np.array([r["wilson95_low"]*READS for r in rows])
    highs = np.array([r["wilson95_high"]*READS for r in rows])
    ax.errorbar(HS, actual_counts,
                yerr=np.vstack((actual_counts-lows, highs-actual_counts)),
                fmt="o", color="#2B6F9C", ms=5, capsize=3,
                label="LTspice: 200 reads; pointwise 95% Wilson intervals")
    ax.set(xlim=(0, 128), ylim=(0, 210), xlabel="Hamming distance h",
           ylabel="Sensed-on reads out of 200")
    ax.set_xticks(range(0, 129, 16))
    ax.grid(alpha=.2)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("Prospective 128-bit / 256-cell check: Vlow=5.531 V, σ=0.100 V")
    fig.tight_layout()
    fig.savefig(ROOT / "prospective_ltspice_validation.png", dpi=210,
                bbox_inches="tight")
    plt.close(fig)
    print(json.dumps(stats, indent=2), flush=True)
    for row in rows:
        print(f"h={row['h']:3d}: LTspice {row['ltspice_on_count']:3d}/200, "
              f"analytic {row['analytical_expected_count']:.2f}/200", flush=True)


if __name__ == "__main__":
    main()

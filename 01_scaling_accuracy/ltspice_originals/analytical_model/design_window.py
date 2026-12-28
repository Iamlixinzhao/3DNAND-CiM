#!/usr/bin/env python3
"""Predict a Vread/sigma count-dynamic-range window before new SPICE runs.

The illustrative target range h=32..96 is declared here, not inferred from
retrieval data. Target mean counts are 25..475 out of 500. These marginal
count constraints alone do not guarantee pairwise ordering accuracy.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

from stack_model import VTH_H, critical_voltage, probability_curve

ROOT = Path(__file__).resolve().parent
BITS = 128
NEAR_H = 32
FAR_H = 96
READS = 500
MIN_COUNT = 25
SIGMAS = (0.025, 0.040, 0.050, 0.060, 0.075, 0.100, 0.125, 0.150)


def probability(h: int, voltage: float, sigma: float) -> float:
    return float(probability_curve(BITS, voltage, sigma, ds=.0002,
                                   quadrature_points=40, max_h=h)[h])


def voltage_for_probability(h: int, sigma: float, target: float) -> float:
    return float(brentq(lambda v: probability(h, v, sigma) - target,
                        VTH_H - 2 * sigma - .02,
                        VTH_H + 2 * sigma + .5, xtol=.000025))


def main() -> None:
    pmin = MIN_COUNT / READS
    pmax = 1 - pmin
    rows = []
    for sigma in SIGMAS:
        # Monotonicity in voltage makes these lower/upper design inequalities.
        lower = voltage_for_probability(FAR_H, sigma, pmin)
        upper = voltage_for_probability(NEAR_H, sigma, pmax)
        row = {"bits": BITS, "near_h": NEAR_H, "far_h": FAR_H,
               "reads": READS, "minimum_mean_count": MIN_COUNT,
               "maximum_mean_count": READS - MIN_COUNT,
               "sigma_scale_V": sigma,
               "Vread_lower_from_far_p05_V": lower,
               "Vread_upper_from_near_p95_V": upper,
               "nonempty_interval": lower <= upper,
               "signed_interval_width_mV": 1000 * (upper - lower)}
        rows.append(row)
        print(row, flush=True)
    with (ROOT / "predicted_design_window.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    x = np.array([r["sigma_scale_V"] for r in rows])
    lower = np.array([r["Vread_lower_from_far_p05_V"] for r in rows])
    upper = np.array([r["Vread_upper_from_near_p95_V"] for r in rows])
    fig, ax = plt.subplots(figsize=(8.3, 4.8))
    ax.plot(x, lower, "o-", color="#2B6F9C", lw=2,
            label="Lower Vread: h=96 has at least 25/500 mean on-reads")
    ax.plot(x, upper, "s-", color="#D58035", lw=2,
            label="Upper Vread: h=32 has at most 475/500 mean on-reads")
    ax.fill_between(x, lower, upper, where=lower <= upper,
                    interpolate=True, color="#23916B", alpha=.18,
                    label="Predicted count-dynamic-range window")
    ax.set(xlabel="WL noise scale σ (V)", ylabel="Low-read voltage (V)")
    ax.grid(alpha=.2)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title("128-bit analytical design example: target h=32...96")
    fig.tight_layout()
    fig.savefig(ROOT / "predicted_design_window.png", dpi=210, bbox_inches="tight")
    plt.close(fig)

    # The clipped support can only give a necessary transition-window bound.
    support_sigma = (critical_voltage(BITS, FAR_H)
                     - critical_voltage(BITS, NEAR_H)) / 4
    print(f"Necessary +/-2sigma support bound: sigma > {support_sigma:.6f} V",
          flush=True)


if __name__ == "__main__":
    main()

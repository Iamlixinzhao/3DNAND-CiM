#!/usr/bin/env python3
"""
Regenerate the summary figures into results/.

  results/summary_T500_warm_start.png  - cold vs warm word-line energy and latency,
                                         count vs Hamming distance, baseline comparison
                                         (WL-only and with peripheral estimates)
  results/peripheral_sensitivity.png   - energy saving vs assumed bit-line capacitance

Inputs: ../03_energy_latency/reference/*.csv and results/*.csv written by baselines.py.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
TRAN = HERE.parent / "03_energy_latency" / "reference"


def rd(p):
    return list(csv.DictReader(open(p)))


def main():
    RESULTS.mkdir(exist_ok=True)
    sweep = rd(TRAN / "cold_vs_warm_T_sweep.csv")
    T = np.array([int(r["T"]) for r in sweep])
    fig, ax = plt.subplots(2, 2, figsize=(12.5, 8.8))

    a = ax[0, 0]
    a.plot(T, [float(r["cold_WL_energy_nJ"]) for r in sweep], "o-", color="#B23A48", label="Cold-start (WL reset to 0 V each read)")
    a.plot(T, [float(r["warm_WL_energy_nJ"]) for r in sweep], "s-", color="#2B6F9C", label="Warm-start (WL held near mu)")
    for r in sweep:
        a.annotate(f"{float(r['WL_energy_reduction_x']):.1f}x", (int(r["T"]), float(r["cold_WL_energy_nJ"])),
                   textcoords="offset points", xytext=(4, 6), fontsize=8)
    a.set_yscale("log")
    a.set_xlabel("Repeated reads T")
    a.set_ylabel("Noisy-WL driver energy per query (nJ)")
    a.set_title("(a) SPICE transient: 128 noisy WLs, C_WL = 5 pF (estimate)", fontsize=10)
    a.grid(alpha=.25, which="both")
    a.legend(fontsize=8, frameon=False)

    b = ax[0, 1]
    fixed = [float(r["fixed_cycle_latency_us"]) for r in sweep]
    cold = [float(r["cold_ready_latency_us"]) for r in sweep]
    warm = [float(r["warm_ready_latency_us"]) for r in sweep]
    b.plot(T, fixed, "k--", label="Budget: T x 200 ns fixed cycle")
    b.plot(T, cold, "o-", color="#B23A48", label="Cold-start, cumulative WL settling")
    b.plot(T, warm, "s-", color="#2B6F9C", label="Warm-start, cumulative WL settling")
    for t, c, w in zip(T, cold, warm):
        b.annotate(f"{c / w:.1f}x", (t, c), textcoords="offset points", xytext=(4, 6), fontsize=8)
    b.set_yscale("log")
    b.set_xlabel("Repeated reads T")
    b.set_ylabel("Cumulative WL-settling latency over T reads (us)")
    b.set_title("(b) Cumulative WL-settling latency vs T (sensing time not included)", fontsize=10)
    b.grid(alpha=.25, which="both")
    b.legend(fontsize=8, frameon=False)

    c = ax[1, 0]
    cv = rd(TRAN / "count_vs_h.csv")
    h = np.array([int(r["h"]) for r in cv])
    c.plot(h, [float(r["analytical_expected_T500"]) for r in cv], "-", color="#D58035", lw=2, label="Analytical model (ensemble mean)")
    c.plot(h, [int(r["ltspice_dc_count_T500"]) for r in cv], "kx", ms=8, label="LTspice DC")
    c.plot(h, [int(r["cold_count_T500"]) for r in cv], "o", mfc="none", color="#B23A48", ms=11, label="ngspice transient cold-start")
    c.plot(h, [int(r["warm_count_T500"]) for r in cv], "+", color="#2B6F9C", ms=9, label="ngspice transient warm-start")
    c.set_xlabel("Hamming distance h")
    c.set_ylabel("Sensed-on count (T = 500)")
    c.set_title("(c) Count vs h: mu = 5.55 V, sigma = 0.10807 V, 100 nA", fontsize=10)
    c.grid(alpha=.25)
    c.legend(fontsize=8, frameon=False)

    d = ax[1, 1]
    comp = rd(RESULTS / "comparison_main_table.csv")
    Ns = [int(r["N_vectors"]) for r in comp]
    x = np.arange(len(Ns))
    wdt = 0.25
    d.bar(x - wdt, [float(r["baseline_total_low_uJ"]) for r in comp], wdt, color="#888888",
          label="Read-out + host Hamming (DRAM 1.3 nJ / 64-bit)")
    d.bar(x, [float(r["ours_WL_only_warm_uJ"]) for r in comp], wdt, color="#9CC3DC", label="This work, warm-start, WL-only")
    d.bar(x + wdt, [float(r["ours_with_peripheral_high_uJ"]) for r in comp], wdt, color="#2B6F9C",
          label="This work, warm-start, + peripheral estimates (high)")
    for i, r in enumerate(comp):
        lo = float(r["baseline_total_low_uJ"])
        d.annotate(f"{lo / float(r['ours_with_peripheral_high_uJ']):.0f}-\n{lo / float(r['ours_with_peripheral_low_uJ']):.0f}x",
                   (x[i] + wdt, float(r["ours_with_peripheral_high_uJ"])), textcoords="offset points",
                   xytext=(0, 4), ha="center", fontsize=7)
    d.set_yscale("log")
    d.set_xticks(x)
    d.set_xticklabels([f"N = 10^{int(np.log10(n))}" for n in Ns])
    d.set_ylabel("Energy per query (uJ)")
    d.set_xlabel("Database size, 128-bit codes")
    d.set_title("(d) Baseline vs this work, T = 500, P = 16,384 strings\n(labels: saving with peripheral estimates)", fontsize=10)
    d.grid(alpha=.25, which="both", axis="y")
    d.legend(fontsize=7, frameon=False, loc="upper left")
    fig.suptitle("T-read stochastic Hamming readout in 3D NAND: cold-start vs warm-start and external baseline", fontsize=12)
    fig.tight_layout()
    fig.savefig(RESULTS / "summary_T500_warm_start.png", dpi=170)
    plt.close(fig)

    sens = rd(RESULTS / "peripheral_sensitivity.csv")
    fig, a = plt.subplots(figsize=(7.2, 4.8))
    for N, col in zip((10000, 100000, 1000000), ("#2B6F9C", "#D58035", "#5B8C5A")):
        for sa, ls in (("0.05", "-"), ("0.2", "--")):
            rows = [r for r in sens if int(r["N_vectors"]) == N and f"{float(r['SA_counter_pJ']):g}" == sa]
            rows.sort(key=lambda r: float(r["C_BL_pF"]))
            a.plot([float(r["C_BL_pF"]) for r in rows], [float(r["saving_vs_baseline_low_x"]) for r in rows],
                   ls, marker="o", color=col, label=f"N = {N:.0e}, SA+counter {sa} pJ")
    a.axvspan(0.1, 0.3, color="gray", alpha=.15, label="assumed C_BL range 0.1-0.3 pF")
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlabel("Assumed bit-line capacitance C_BL (pF)")
    a.set_ylabel("Energy saving vs read-out baseline (low estimate)")
    a.set_title("Sensitivity to peripheral estimates (warm-start, T = 500, P = 16,384)", fontsize=10)
    a.grid(alpha=.25, which="both")
    a.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(RESULTS / "peripheral_sensitivity.png", dpi=170)
    plt.close(fig)
    print("  wrote results/summary_T500_warm_start.png and results/peripheral_sensitivity.png")


if __name__ == "__main__":
    main()

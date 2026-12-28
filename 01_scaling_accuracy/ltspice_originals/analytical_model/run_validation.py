#!/usr/bin/env python3
"""Check the unfitted analytical stack model against saved circuit results."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from stack_model import (ETA, ISENSE, VTH_H, background_resistance,
                         critical_voltage, probability_curve)

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent


def write_csv(name: str, rows: list[dict]) -> None:
    with (ROOT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def validate_dc() -> list[dict]:
    datasets = ((32, PROJECT / "thirtytwo_bit_sweep/deterministic_switching_voltage.csv"),
                (128, PROJECT / "hundredtwentyeight_bit_sweep/dc_switching_voltage.csv"))
    rows = []
    for bits, path in datasets:
        with path.open(newline="") as f:
            observed = list(csv.DictReader(f))
        voltage_key = "switching_V0_V" if bits == 32 else "switching_voltage_V"
        hs = sorted({int(r["h"]) for r in observed if int(r["h"]) > 0})
        for h in hs:
            actual = np.array([float(r[voltage_key]) for r in observed
                               if int(r["h"]) == h])
            bare = VTH_H + ETA * np.sqrt(h)
            corrected = critical_voltage(bits, h)
            rows.append({
                "bits": bits, "h": h,
                "bare_square_root_V": float(bare),
                "pass_corrected_V": corrected,
                "circuit_mean_switching_V": float(actual.mean()),
                "circuit_min_V": float(actual.min()),
                "circuit_max_V": float(actual.max()),
                "prediction_minus_circuit_mV": float((corrected - actual.mean()) * 1000),
            })
    write_csv("dc_prediction.csv", rows)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    for ax, bits in zip(axes, (32, 128)):
        rr = [r for r in rows if r["bits"] == bits]
        x = [r["h"] for r in rr]
        ax.plot(x, [r["circuit_mean_switching_V"] for r in rr],
                "o", ms=3, color="#2B6F9C", label="Saved circuit sweep")
        ax.plot(x, [r["bare_square_root_V"] for r in rr],
                "--", color="#777777", label="Square-root law")
        ax.plot(x, [r["pass_corrected_V"] for r in rr],
                lw=2, color="#D58035", label="With pass-cell correction")
        ax.set_title(f"{bits} bits / {2 * bits} cells")
        ax.set_xlabel("Hamming distance h")
        ax.set_ylabel("Sensed-on critical low-read voltage (V)")
        ax.grid(alpha=.2)
        ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(ROOT / "dc_model_validation.png", dpi=210, bbox_inches="tight")
    plt.close(fig)
    return rows


def validate_probabilities() -> tuple[list[dict], list[dict]]:
    with (PROJECT / "hundredtwentyeight_bit_sweep/full_summary_counts.csv").open(newline="") as f:
        actual_rows = list(csv.DictReader(f))
    points = ((5.445, .050), (5.465, .060), (5.485, .075))
    comparison = []
    metrics = []
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.0), sharey=True)
    for ax, (voltage, sigma) in zip(axes, points):
        observed = sorted([r for r in actual_rows
                           if float(r["vread_low_V"]) == voltage
                           and float(r["sigma_scale_V"]) == sigma],
                          key=lambda r: int(r["h"]))
        actual = np.array([float(r["mean_on_count_per_500"]) for r in observed])
        predicted = 500 * probability_curve(128, voltage, sigma)
        diff = predicted - actual
        metrics.append({
            "vread_low_V": voltage, "sigma_scale_V": sigma,
            "mean_absolute_count_error": float(np.mean(np.abs(diff))),
            "rmse_count": float(np.sqrt(np.mean(diff**2))),
            "max_absolute_count_error": float(np.max(np.abs(diff))),
        })
        for h in range(129):
            comparison.append({
                "vread_low_V": voltage, "sigma_scale_V": sigma, "h": h,
                "analytical_mean_on_per_500": float(predicted[h]),
                "circuit_mean_on_per_500": float(actual[h]),
                "difference_count": float(diff[h]),
            })
        ax.plot(range(129), actual, lw=2, color="#2B6F9C", label="Saved circuit mean")
        ax.plot(range(129), predicted, "--", lw=2, color="#D58035", label="Analytical recurrence")
        ax.set_title(f"Vlow={voltage:.3f} V, σ={sigma:.3f} V", fontsize=10)
        ax.set(xlim=(0, 128), ylim=(0, 510), xlabel="Hamming distance h")
        ax.set_xticks((0, 32, 64, 96, 128))
        ax.grid(alpha=.2)
        ax.legend(frameon=False, fontsize=8)
        print(metrics[-1], flush=True)
    axes[0].set_ylabel("Mean sensed-on reads out of 500")
    fig.suptitle("128-bit / 256-cell prediction with no fitted count parameters", fontsize=13)
    fig.tight_layout()
    fig.savefig(ROOT / "probability_model_validation.png", dpi=210, bbox_inches="tight")
    plt.close(fig)
    write_csv("probability_prediction.csv", comparison)
    write_csv("prediction_metrics.csv", metrics)
    return comparison, metrics


def convergence() -> dict:
    a = probability_curve(128, 5.485, .075, ds=.0001, quadrature_points=48)
    b = probability_curve(128, 5.485, .075, ds=.00005, quadrature_points=80)
    result = {"setting": "128 bits, Vlow=5.485 V, sigma=0.075 V",
              "coarse_ds_V": .0001, "fine_ds_V": .00005,
              "coarse_quadrature": 48, "fine_quadrature": 80,
              "max_probability_change": float(np.max(np.abs(a-b))),
              "max_mean_count_change_per_500": float(500*np.max(np.abs(a-b)))}
    (ROOT / "quadrature_convergence.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result, flush=True)
    return result


if __name__ == "__main__":
    dc = validate_dc()
    for bits in (32, 128):
        errors = np.array([r["prediction_minus_circuit_mV"] for r in dc if r["bits"] == bits])
        print(f"{bits}-bit DC mean/max absolute error (mV): "
              f"{np.mean(np.abs(errors)):.5f}, {np.max(np.abs(errors)):.5f}", flush=True)
    validate_probabilities()
    convergence()

#!/usr/bin/env python3
"""
External baselines and published-CAM reference points, updated to the decisions of 26 Dec 2026.

Question answered: how much energy and time would a conventional system need to compute the
Hamming distance between one query and N stored 128-bit codes, compared with doing the
T-read stochastic readout inside the 3D NAND array?

Conventional baseline ("read-out + host Hamming"):
  read all N codes out of a 3D NAND SSD, move them over the bus, compute exact Hamming
  distances on the host.
  * SSD read energy: Samsung 980 PRO datasheet, 6.1 W active read / 7,000 MB/s
    = about 108.9 pJ/bit. This is a DRIVE-LEVEL estimate (controller, DRAM cache and PCIe
    included), not the energy of the NAND chip alone.
  * host DRAM access 1.3-2.6 nJ and 32-bit add 0.1 pJ (Horowitz, ISSCC 2014).
  * latency: max(streaming at 7 GB/s, serial 16 KiB page reads with t_R = 22.5 us).
    22.5 us is the SLC-mode chip page-read time t_R reported by Flash-Cosmos (MICRO 2022).

This work:
  * "WL-only": energy of the word-line drivers from the transient SPICE study (warm-start,
    T = 500), plus the one-time pass-WL charge. Excludes bit lines, sense amplifiers, counters.
  * "with peripheral estimates": adds bit-line precharge (C_BL = 0.1-0.3 pF at 0.7 V) and
    sense amplifier + counter (0.05-0.2 pJ per bit line per read). These peripheral numbers
    are ENGINEERING ESTIMATES pending collaborator specs.
  * parallelism P = 16,384 strings (one batch). N = 10^4 needs 1 batch, 10^5 needs 7,
    10^6 needs 62. The earlier row "10^6 vectors at P = 131,072" was removed from the main
    table because a 5 pF word-line capacitance is clearly too small at that parallelism.
  * latency: T x sensing time per read x batches, with sensing time 0.2 / 1 / 5 us, and a
    worst case of 22.5 us (every sample is a full page read).

Outputs (results/):
  baseline_readout_hamming.csv, comparison_main_table.csv, peripheral_sensitivity.csv,
  cam_reference_points.csv, latency_table.csv
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SUMMARY = HERE.parent / "03_energy_latency" / "reference" / "main_summary.json"

# ---------------- literature / datasheet constants ----------------
SSD_BW = 7000e6            # B/s, Samsung 980 PRO sequential read up to 7,000 MB/s
SSD_P_2TB = 6.1            # W, Samsung 980 PRO 2 TB active read (avg, up to)
e_ssd_pJ = SSD_P_2TB / (SSD_BW * 8) * 1e12   # ~108.9 pJ/bit, drive-level
T_R = 22.5e-6              # s, Flash-Cosmos MICRO'22 SLC-mode chip t_R, 16 KiB page
PAGE_BITS = 16 * 1024 * 8
DRAM_LO, DRAM_HI = 1.3e-9, 2.6e-9   # J per 64-bit DRAM access (Horowitz ISSCC 2014)
ADD32 = 0.1e-12            # J per 32-bit integer add (Horowitz ISSCC 2014)

# ---------------- design choices and peripheral estimates ----------------
BITS = 128
T = 500
P = 16384                  # parallel strings per batch
NS = [10**4, 10**5, 10**6]
V_BL = 0.7
C_BL_LO, C_BL_HI = 0.1e-12, 0.3e-12      # F, bit-line capacitance estimate
SA_LO, SA_HI = 0.05e-12, 0.2e-12         # J, sense amplifier + counter per bit line per read
T_SENSE = [0.2e-6, 1e-6, 5e-6]           # s, assumed time of one sensing step
PLANES = 7


def baseline(N):
    nb = N * BITS
    pages = math.ceil(nb / PAGE_BITS)
    e_ssd = nb * e_ssd_pJ * 1e-12
    dram_acc = math.ceil(BITS / 64)
    e_dram_lo, e_dram_hi = N * dram_acc * DRAM_LO, N * dram_acc * DRAM_HI
    e_comp = N * (2 * BITS / 32) * ADD32
    t_stream = nb / 8 / SSD_BW
    t_pages = pages * T_R
    return dict(N_vectors=N, total_bits=nb, pages_16KiB=pages,
                ssd_drive_energy_uJ=e_ssd * 1e6,
                dram_energy_low_uJ=e_dram_lo * 1e6, dram_energy_high_uJ=e_dram_hi * 1e6,
                host_xor_popcount_energy_uJ=e_comp * 1e6,
                baseline_total_low_uJ=(e_ssd + e_dram_lo + e_comp) * 1e6,
                baseline_total_high_uJ=(e_ssd + e_dram_hi + e_comp) * 1e6,
                latency_streaming_us=t_stream * 1e6,
                latency_serial_pages_tR_us=t_pages * 1e6,
                latency_baseline_us=max(t_stream, t_pages) * 1e6,
                ssd_energy_note="Samsung 980 PRO drive-level datasheet estimate (~%.1f pJ/bit)" % e_ssd_pJ,
                tR_note="Flash-Cosmos SLC-mode chip t_R = 22.5 us")


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    RESULTS.mkdir(exist_ok=True)
    S = json.load(open(SUMMARY))
    e_wl_warm = S["warm"]["T"][str(T)]["E_wl_drawn_J"] + S["warm"]["E_pass_WL_J"]
    e_wl_cold = S["cold"]["T"][str(T)]["E_wl_drawn_J"] + S["cold"]["E_pass_WL_J"]

    base = [baseline(N) for N in NS]
    write_csv(RESULTS / "baseline_readout_hamming.csv", base)

    comp, lat_rows, sens = [], [], []
    for b in base:
        N = b["N_vectors"]
        batches = math.ceil(N / P)
        wl_warm = e_wl_warm * batches
        wl_cold = e_wl_cold * batches
        # peripheral energy: every batch precharges P bit lines on each of the T reads
        bl_lo = batches * P * T * C_BL_LO * V_BL ** 2
        bl_hi = batches * P * T * C_BL_HI * V_BL ** 2
        sa_lo, sa_hi = batches * P * T * SA_LO, batches * P * T * SA_HI
        per_lo = wl_warm + bl_lo + sa_lo
        per_hi = wl_warm + bl_hi + sa_hi
        row = dict(
            N_vectors=N, parallel_strings_P=P, batches=batches, T=T,
            baseline_total_low_uJ=b["baseline_total_low_uJ"],
            baseline_total_high_uJ=b["baseline_total_high_uJ"],
            ours_WL_only_warm_uJ=wl_warm * 1e6,
            ours_WL_only_cold_uJ=wl_cold * 1e6,
            saving_WL_only_warm_low_x=b["baseline_total_low_uJ"] / (wl_warm * 1e6),
            saving_WL_only_warm_high_x=b["baseline_total_high_uJ"] / (wl_warm * 1e6),
            ours_with_peripheral_low_uJ=per_lo * 1e6,
            ours_with_peripheral_high_uJ=per_hi * 1e6,
            saving_with_peripheral_best_x=b["baseline_total_high_uJ"] / (per_hi * 1e6) if per_hi < per_lo else b["baseline_total_high_uJ"] / (per_lo * 1e6),
            saving_with_peripheral_low_x=b["baseline_total_low_uJ"] / (per_hi * 1e6),
            saving_with_peripheral_high_x=b["baseline_total_high_uJ"] / (per_lo * 1e6),
            peripheral_share_of_batch_energy_pct_low=100 * (bl_lo + sa_lo) / per_lo,
            peripheral_share_of_batch_energy_pct_high=100 * (bl_hi + sa_hi) / per_hi,
            ours_fJ_per_bit_per_candidate_WL_only=wl_warm / (N * BITS) * 1e15,
            ours_fJ_per_bit_per_candidate_peripheral_low=per_lo / (N * BITS) * 1e15,
            ours_fJ_per_bit_per_candidate_peripheral_high=per_hi / (N * BITS) * 1e15,
            peripheral_note="C_BL=0.1-0.3 pF, SA+counter=0.05-0.2 pJ/BL/read: engineering estimates pending collaborator specs",
        )
        comp.append(row)
        lat = dict(N_vectors=N, batches_serial=batches, baseline_latency_us=b["latency_baseline_us"])
        for ts in T_SENSE + [T_R]:
            key = f"{ts*1e6:g}us"
            ser = T * ts * batches
            par = T * ts * math.ceil(batches / PLANES)
            lat[f"serial_latency_{key}_us"] = ser * 1e6
            lat[f"serial_slowdown_{key}_x"] = ser * 1e6 / b["latency_baseline_us"]
            lat[f"planes{PLANES}_latency_{key}_us"] = par * 1e6
            lat[f"planes{PLANES}_slowdown_{key}_x"] = par * 1e6 / b["latency_baseline_us"]
            lat[f"serial_slowdown_vs_streaming_{key}_x"] = ser * 1e6 / b["latency_streaming_us"]
        lat["baseline_streaming_us"] = b["latency_streaming_us"]
        lat_rows.append(lat)

    # peripheral sensitivity: vary C_BL and SA energy one at a time around the range
    for N in NS:
        batches = math.ceil(N / P)
        b = [x for x in base if x["N_vectors"] == N][0]
        for c_bl in (0.05e-12, 0.1e-12, 0.2e-12, 0.3e-12, 0.5e-12, 1.0e-12):
            for sa in (SA_LO, SA_HI):
                e = e_wl_warm * batches + batches * P * T * (c_bl * V_BL ** 2 + sa)
                sens.append(dict(N_vectors=N, C_BL_pF=c_bl * 1e12, SA_counter_pJ=sa * 1e12,
                                 ours_energy_uJ=e * 1e6,
                                 saving_vs_baseline_low_x=b["baseline_total_low_uJ"] / (e * 1e6),
                                 saving_vs_baseline_high_x=b["baseline_total_high_uJ"] / (e * 1e6)))
    write_csv(RESULTS / "comparison_main_table.csv", comp)
    write_csv(RESULTS / "latency_table.csv", lat_rows)
    write_csv(RESULTS / "peripheral_sensitivity.csv", sens)

    cam = [
        dict(design="This work, warm-start, T=500, WL-only",
             function="T-read graded Hamming-distance count (similarity ranking)",
             evidence="ngspice transient, Level-1 3D NAND string model, assumed C_WL = 5 pF",
             energy="%.1f nJ per query per 128-WL set (WL drivers + pass WL)" % (e_wl_warm * 1e9),
             latency="ready-based %.2f us per WL set (WL settling only)" % (S["warm"]["T"]["500"]["ready_latency_s"] * 1e6),
             comparison_note="not directly comparable per bit: needs T reads and returns a graded distance"),
        dict(design="This work, warm-start, T=500, with peripheral estimates",
             function="T-read graded Hamming-distance count (similarity ranking)",
             evidence="WL energy from SPICE + estimated bit-line, SA and counter energy",
             energy="%.0f-%.0f fJ per bit per candidate at N=10^4" % (
                 comp[0]["ours_fJ_per_bit_per_candidate_peripheral_low"],
                 comp[0]["ours_fJ_per_bit_per_candidate_peripheral_high"]),
             latency="depends on sensing time (0.2 / 1 / 5 us per read; worst case 22.5 us)",
             comparison_note="peripheral values are engineering estimates"),
        dict(design="3D-NAND CAM, Yang et al., Sci. China Inf. Sci. 66, 142402 (2023)",
             function="one-shot exact match (TCAM)",
             evidence="HSPICE simulation",
             energy="0.196 fJ/bit/search (16 layers); 0.123 fJ/bit/search (higher layer count)",
             latency="143 ns search (16 layers); 1177 ns (96 layers)",
             comparison_note="exact match, no graded distance; density 157x SRAM CAM at 16 layers"),
        dict(design="SRAM TCAM, cited by Yang et al. (32 nm)",
             function="one-shot exact match (TCAM)", evidence="secondary citation",
             energy="0.58 fJ/bit/search", latency="1 ns", comparison_note="secondary citation"),
        dict(design="SRAM TCAM, Choi et al., IEEE JSSC 40, 254 (2005)",
             function="one-shot exact match (TCAM)", evidence="cited by Ni et al., NE 2019",
             energy="0.7 fJ/bit/search", latency="2.2 ns", comparison_note=""),
        dict(design="SRAM TCAM, Huang & Hwang, IEEE JSSC 46, 507 (2011)",
             function="one-shot exact match (TCAM)", evidence="cited by Ni et al., NE 2019",
             energy="0.165 fJ/bit/search", latency="not extracted", comparison_note=""),
        dict(design="2FeFET TCAM, Ni et al., Nature Electronics 2, 521 (2019)",
             function="exact-match TCAM used for memory-augmented neural networks",
             evidence="measured prototype + simulation",
             energy="60x lower energy than GPU cosine-distance search", latency="2700x lower latency than GPU",
             comparison_note="system-level ratios, not per-bit values"),
    ]
    write_csv(RESULTS / "cam_reference_points.csv", cam)

    print(f"  Samsung 980 PRO drive-level estimate: {e_ssd_pJ:.1f} pJ/bit; Flash-Cosmos SLC t_R = 22.5 us")
    print("  N        baseline uJ      WL-only uJ   saving(WL)      +peripheral uJ    saving(+periph)")
    for r in comp:
        print(f"  {r['N_vectors']:<8d} {r['baseline_total_low_uJ']:7.1f}-{r['baseline_total_high_uJ']:<7.1f}"
              f" {r['ours_WL_only_warm_uJ']:9.3f}   {r['saving_WL_only_warm_low_x']:6.0f}-{r['saving_WL_only_warm_high_x']:<6.0f}x"
              f"  {r['ours_with_peripheral_low_uJ']:7.2f}-{r['ours_with_peripheral_high_uJ']:<7.2f}"
              f" {r['saving_with_peripheral_low_x']:6.0f}-{r['saving_with_peripheral_high_x']:<5.0f}x")
    for r in lat_rows:
        print(f"  latency N={r['N_vectors']}: baseline streaming {r['baseline_streaming_us']:.1f} us "
              f"(serial pages {r['baseline_latency_us']:.1f} us); serial batches "
              + ", ".join(f"{ts*1e6:g}us->{r[f'serial_latency_{ts*1e6:g}us_us']:.0f}us ({r[f'serial_slowdown_{ts*1e6:g}us_x']:.1f}x)"
                           for ts in T_SENSE + [T_R]))
    print("  wrote results/comparison_main_table.csv, latency_table.csv, peripheral_sensitivity.csv, "
          "cam_reference_points.csv, baseline_readout_hamming.csv")


if __name__ == "__main__":
    main()

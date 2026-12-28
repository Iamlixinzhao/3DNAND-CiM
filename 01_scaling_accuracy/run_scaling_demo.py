#!/usr/bin/env python3
"""
Cell-scaling and Hamming-distance accuracy demo for the 3D NAND GRNG-CAM.

What this script does
---------------------
It rebuilds, in one uniform script, the "start small and grow" study: NAND
strings with 4, 8, 16, 32, 64, 128, 256 and (optionally) 512 cells.
Two neighbouring cells store one logical bit (the bit and its complement), so
a string with C cells stores C/2 bits.

For every string size it
  1. writes SPICE netlists (one candidate string per Hamming distance h),
  2. runs the open-source simulator ngspice on them (no LTspice needed),
  3. decides for every read whether the string conducts (>= 100 nA),
  4. counts how many of the T reads conducted, for every h,
  5. measures how well the count tells apart candidates whose distances
     differ by 1 (adjacent-distance ranking accuracy),
  6. saves CSV tables and one summary figure.

Circuit (identical to Xinzhao's original LTspice decks)
------------------------------------------------------
* Level-1 NMOS models:  LVT VTO=-2.369 V,  HVT VTO=5.312 V,  KP=200u, LAMBDA=0.02,
  W/L = 10u/1u, body tied to source.
* Bit line held at V_BL = 0.7 V; the far end of the string (source line) is at 0 V.
* Each bit uses two cells in series:
    - match    (query bit == stored bit): HVT cell with gate at 8 V (pass level),
                                          then LVT cell with gate at the noisy low read voltage
    - mismatch (query bit != stored bit): LVT cell with gate at 8 V,
                                          then HVT cell with gate at the noisy low read voltage
  Only a mismatched bit puts an HVT cell under the low, noisy read voltage, so
  only mismatched bits can block the string. More mismatches -> fewer
  conducting reads.
* Noisy low read voltage on word line b at read t:  mu + sigma * z,
  z = clip(sum of 12 uniform(0,1) samples - 6, -2, 2)   (a clipped Gaussian-like noise,
  the same law as the original experiments). The same noise draws are shared by
  all candidate strings of one layout, as in the original decks.
* Operating point: mu = 5.550 V, sigma = 0.108070345 V (the frozen
  rmse_threshold_128 point). It is used unchanged at every size, so the curves
  show the pure effect of string length.
* A read is "sensed on" when the bit-line current is >= 100 nA.

ngspice note: the original decks use LTspice behavioural sources
"B... V=table(...)". ngspice does not know the table() function, so this script
uses plain DC voltage sources and sets their value before each read with the
ngspice command "alter". The circuit itself is unchanged. Module 02 shows that
this reproduces the LTspice currents.

Usage
-----
  python3 run_scaling_demo.py            # same as --quick
  python3 run_scaling_demo.py --quick    # 4..256 cells, 50 reads, 4 layouts, 256 cells at 9 distances
  python3 run_scaling_demo.py --full     # 4..512 cells, 500 reads, 8 layouts, every distance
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
RESULTS = HERE / "results"
NETLISTS = HERE / "netlists"
WORK = HERE / "results" / "_work"
REFERENCE = HERE.parent / "02_ltspice_calibration" / "reference" / "ltspice_reference_128bit.npz"

# ---- device and read parameters (from the original LTspice decks) ----
VT_L = -2.369
VT_H = 5.312
KP = "200u"
LAMBDA = 0.02
V_HIGH = 8.0
V_BL = 0.7
I_SENSE = 100e-9
MU = 5.550
SIGMA = 0.108070345
SEED = 20261228
RETRIES = []  # decks that needed the gmin retry

SCALES_QUICK = [4, 8, 16, 32, 64, 128, 256]
SCALES_FULL = [4, 8, 16, 32, 64, 128, 256, 512]


def noisy_gates(rng, reads, bits, mu=MU, sigma=SIGMA):
    """mu + sigma * clipped-Gaussian noise, shape (reads, bits)."""
    z = np.clip(rng.random((reads, bits, 12)).sum(axis=2) - 6.0, -2.0, 2.0)
    return mu + sigma * z


def random_mask(rng, bits, h):
    m = np.zeros(bits, dtype=bool)
    if h > 0:
        m[rng.choice(bits, h, replace=False)] = True
    return m


def write_netlist(path, bits, masks, gates, comment=""):
    """Write one ngspice deck that evaluates len(gates) reads for every candidate string.

    masks: h -> boolean array of length bits (True = mismatched bit).
    gates: (reads, bits) noisy low read voltages.
    """
    L = [f"* 3D NAND GRNG-CAM scaling demo: {2*bits} cells / {bits} bits {comment}",
         "* Level-1 models exactly as in Xinzhao's LTspice decks",
         f".model LVT NMOS(Level=1 VTO={VT_L} KP={KP} LAMBDA={LAMBDA})",
         f".model HVT NMOS(Level=1 VTO={VT_H} KP={KP} LAMBDA={LAMBDA})",
         f"VREAD_HIGH VREAD_HIGH 0 {V_HIGH}"]
    for b in range(1, bits + 1):
        L.append(f"VP{b:03d} P{b:03d} 0 DC 0")
    for h in sorted(masks):
        tag = f"H{h:03d}"
        L.append(f"* candidate string with Hamming distance h = {h}")
        L.append(f"VBL{tag} BL{tag} 0 {V_BL}")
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
    """Bit-line currents (reads, len(hs)) in ampere, sign flipped so conduction is positive."""
    names = [f"h{h:03d}" for h in hs]
    rows = []
    for blk in text.split(f"i(vbl{names[0]}) = ")[1:]:
        vals = [float(blk.split("\n")[0])]
        for nm in names[1:]:
            m = re.search(rf"i\(vbl{nm}\) = (\S+)", blk)
            if m is None:
                raise RuntimeError(f"missing current for {nm} in ngspice output")
            vals.append(float(m.group(1)))
        rows.append(vals)
    return -np.array(rows)


def run_deck(path, hs, reads):
    p = subprocess.run(["ngspice", "-b", str(path)], capture_output=True, text=True)
    A = parse_currents(p.stdout, hs)
    if A.shape[0] != reads:
        # Rare DC convergence failure ("operating point could not be simulated").
        # Retry with a slightly larger minimum conductance gmin = 1e-11 S, which adds at
        # most ~0.01 nA per node, far below the 100 nA decision threshold.
        base = path.read_text().replace(".options gmin=1e-11\n", "")
        for gm in ("1e-11", "1e-10"):
            path.write_text(base.replace("VREAD_HIGH VREAD_HIGH", f".options gmin={gm}\nVREAD_HIGH VREAD_HIGH", 1))
            p = subprocess.run(["ngspice", "-b", str(path)], capture_output=True, text=True)
            A = parse_currents(p.stdout, hs)
            RETRIES.append(f"{path.name} (gmin={gm})")
            if A.shape[0] == reads:
                break
    if A.shape != (reads, len(hs)):
        raise RuntimeError(f"ngspice returned {A.shape}, expected {(reads, len(hs))} for {path}\n"
                           + p.stdout[-2000:] + p.stderr[-2000:])
    return A




def simulate(bits, masks, gates, tag, chunk, pool, keep_netlist=None, group=None):
    """Simulate all reads, split into short read chunks and small groups of candidate
    strings (short, small ngspice runs are much faster and use less memory)."""
    hs = sorted(masks)
    n = len(gates)
    group = group or len(hs)
    groups = [hs[i:i + group] for i in range(0, len(hs), group)]
    col = {h: i for i, h in enumerate(hs)}
    jobs = []
    for gi, gh in enumerate(groups):
        for ci, a in enumerate(range(0, n, chunk)):
            f = WORK / f"{tag}_g{gi:02d}_c{ci:03d}.cir"
            write_netlist(f, bits, {h: masks[h] for h in gh}, gates[a:a + chunk])
            jobs.append((a, f, min(chunk, n - a), gh))
    if keep_netlist is not None:
        write_netlist(keep_netlist, bits, masks, gates[:min(chunk, n)],
                      comment="(all candidate strings, first reads of layout 0)")
    out = np.zeros((n, len(hs)))
    results = list(pool.map(lambda j: run_deck(j[1], j[3], j[2]), jobs))
    for (a, f, m, gh), A in zip(jobs, results):
        for k, h in enumerate(gh):
            out[a:a + m, col[h]] = A[:, k]
        f.unlink()
    return out


def spearman(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if len(x) < 2 or np.std(y) == 0 or np.std(x) == 0:
        return float("nan")
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])


def pearson(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if len(x) < 2 or np.std(y) == 0 or np.std(x) == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def pick_h(bits, npts):
    """Evenly spaced subset of Hamming distances 0..bits (always includes 0 and bits)."""
    if npts is None or bits + 1 <= npts:
        return list(range(bits + 1))
    return sorted(set(int(round(v)) for v in np.linspace(0, bits, npts)))


def ltspice_anchor_check(pool, n_reads=500):
    """Replay the original 128-bit LTspice inputs (same WL voltages, same mismatch layouts)
    and compare the decisions with the saved LTspice currents."""
    ref = np.load(REFERENCE)
    gates, masks5, L = ref["gates"], ref["masks"], ref["ltspice_A"]
    hs = [0, 32, 64, 96, 128]
    masks = {h: masks5[h].astype(bool) for h in hs}  # masks5 has one row per h = 0..128
    A = simulate(128, masks, gates[:n_reads], "anchor128", 10, pool)
    L = L[:n_reads]
    Lref = L[:, hs]
    return dict(
        decisions=int(A.size),
        decision_differences_vs_ltspice=int(np.count_nonzero((A >= I_SENSE) != (Lref >= I_SENSE))),
        ngspice_counts={str(h): int(v) for h, v in zip(hs, (A >= I_SENSE).sum(0))},
        ltspice_counts={str(h): int(v) for h, v in zip(hs, (Lref >= I_SENSE).sum(0))},
        max_abs_current_diff_nA=float(np.max(np.abs(A - Lref)) * 1e9),
    )


# Operating points -----------------------------------------------------------
# "frozen": mu = 5.550 V, sigma = 0.108070345 V, the operating point chosen for the
#           128-bit / 256-cell string (rmse_threshold_128). Used unchanged at every size.
# "ppt_small": mu = 5.335 V, sigma = 0.075 V, one of the read settings shown on the
#           early PPT slides for the 4-bit / 8-cell and 10-bit / 20-cell strings.
OP_FROZEN = ("frozen_128bit_point", MU, SIGMA)
OP_PPT = ("ppt_small_string_setting", 5.335, 0.075)


def run_sweep(pool, op, scales, reads, layouts, h_subset, tag_prefix, keep_netlists):
    """Run one operating point over several string sizes. Returns summary rows and curves."""
    op_name, mu, sigma = op
    summary, curves, acc_rows = [], {}, []
    for cells in scales:
        bits = cells // 2
        hs = pick_h(bits, h_subset.get(cells))
        counts = np.zeros((layouts, len(hs)), dtype=int)
        group = 5 if cells >= 128 else None
        for lay in range(layouts):
            rng = np.random.default_rng([SEED, cells, lay, int(round(mu * 1000))])
            gates = noisy_gates(rng, reads, bits, mu, sigma)
            masks = {h: random_mask(rng, bits, h) for h in hs}
            keep = None
            if keep_netlists and lay == 0:
                keep = NETLISTS / f"{tag_prefix}string_{cells:03d}cells_{bits:03d}bit_layout0.cir"
            A = simulate(bits, masks, gates, f"{tag_prefix}s{cells}_l{lay}", 10, pool, keep, group)
            counts[lay] = (A >= I_SENSE).sum(0)
        mean_counts = counts.mean(0)
        p_on = mean_counts / reads
        hs_arr = np.array(hs)
        # ranking accuracy for consecutive sampled distances h_i, h_(i+1)
        acc, gaps = [], []
        for i in range(len(hs) - 1):
            a = (np.mean(counts[:, i] > counts[:, i + 1])
                 + 0.5 * np.mean(counts[:, i] == counts[:, i + 1]))
            acc.append(float(a))
            gaps.append(hs[i + 1] - hs[i])
            acc_rows.append(dict(operating_point=op_name, cells=cells, bits=bits, h_near=hs[i],
                                 h_far=hs[i + 1], gap=hs[i + 1] - hs[i],
                                 ranking_accuracy=float(a)))
        acc = np.array(acc)
        gaps = np.array(gaps)
        target = reads * (1 - hs_arr / bits)
        row = dict(operating_point=op_name, mu_V=mu, sigma_V=sigma, cells=cells, bits=bits,
                   reads_per_trial_T=reads, layouts=layouts,
                   h_values_simulated=" ".join(map(str, hs)),
                   mean_count_h0=float(mean_counts[0]),
                   mean_count_hmax=float(mean_counts[-1]),
                   pearson_count_vs_h=pearson(hs_arr, mean_counts),
                   spearman_count_vs_h=spearman(hs_arr, mean_counts),
                   mean_ranking_accuracy_consecutive_samples=float(acc.mean()) if len(acc) else float("nan"),
                   fraction_consecutive_samples_above_75pct=float(np.mean(acc >= 0.75)) if len(acc) else float("nan"),
                   min_gap_between_samples=int(gaps.min()) if len(gaps) else 0,
                   rmse_to_linear_target_counts=float(np.sqrt(np.mean((mean_counts - target) ** 2))))
        summary.append(row)
        curves[(op_name, cells)] = (hs_arr, mean_counts, acc, gaps)
        suffix = "" if op_name == OP_FROZEN[0] else "_ppt_setting"
        with open(RESULTS / f"count_vs_h_{cells}cells_{bits}bit{suffix}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["h"] + [f"count_layout{l}" for l in range(layouts)]
                       + ["mean_count", "mean_p_on", "linear_target"])
            for i, h in enumerate(hs):
                w.writerow([h] + counts[:, i].tolist() + [f"{mean_counts[i]:.4f}", f"{p_on[i]:.6f}",
                                                          f"{target[i]:.4f}"])
        rho = row["spearman_count_vs_h"]
        print(f"  [{op_name}] {cells:4d} cells / {bits:3d} bit: mean count h=0 -> {mean_counts[0]:.1f}, "
              f"h={bits} -> {mean_counts[-1]:.1f}; Spearman {rho:.3f}; "
              f"mean ranking accuracy {row['mean_ranking_accuracy_consecutive_samples']:.3f}"
              f" (gap {row['min_gap_between_samples']})", flush=True)
    return summary, curves, acc_rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--quick", action="store_true",
                   help="4..256 cells, T=50, 4 layouts; 256 cells sampled at 9 distances (default)")
    g.add_argument("--full", action="store_true",
                   help="4..512 cells, T=500, 8 layouts, every Hamming distance")
    ap.add_argument("--reads", type=int, default=None)
    ap.add_argument("--layouts", type=int, default=None)
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    args = ap.parse_args()
    full = args.full
    mode = "full" if full else "quick"
    if full:
        scales, reads, layouts, h_subset = SCALES_FULL, 500, 8, {}
        ppt_scales = [4, 8, 16, 32, 64, 128]
    else:
        scales, reads, layouts, h_subset = SCALES_QUICK, 20, 2, {256: 9}
        ppt_scales = [4, 8, 16, 32, 64]
    reads = args.reads or reads
    layouts = args.layouts or layouts

    if shutil.which("ngspice") is None:
        print("ERROR: ngspice not found on PATH", file=sys.stderr)
        return 2
    RESULTS.mkdir(exist_ok=True)
    NETLISTS.mkdir(exist_ok=True)
    for old in RESULTS.glob("count_vs_h_*.csv"):
        old.unlink()
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    t0 = time.time()

    with ThreadPoolExecutor(args.jobs) as pool:
        print(f"  operating point 1: frozen 128-bit point mu={MU} V, sigma={SIGMA} V", flush=True)
        s1, c1, a1 = run_sweep(pool, OP_FROZEN, scales, reads, layouts, h_subset, "", True)
        print(f"  operating point 2: PPT small-string setting mu={OP_PPT[1]} V, sigma={OP_PPT[2]} V", flush=True)
        s2, c2, a2 = run_sweep(pool, OP_PPT, ppt_scales, reads, layouts, {}, "ppt_", True)
        print("  cross-check: replaying the original 128-bit LTspice inputs ...", flush=True)
        anchor = ltspice_anchor_check(pool, 500 if full else 100)

    summary = s1 + s2
    with open(RESULTS / "scaling_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    with open(RESULTS / "ranking_accuracy.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(a1[0]))
        w.writeheader()
        w.writerows(a1 + a2)
    if (RESULTS / "adjacent_ranking_accuracy.csv").exists():
        (RESULTS / "adjacent_ranking_accuracy.csv").unlink()

    # ---------------- figure ----------------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15.5, 4.8))
    cmap = plt.get_cmap("viridis")
    for i, cells in enumerate(scales):
        h, mc, acc, gaps = c1[(OP_FROZEN[0], cells)]
        bits = cells // 2
        col = cmap(i / max(1, len(scales) - 1))
        ax[0].plot(h / bits, mc / reads, "o-", ms=3.5, color=col, label=f"{cells} cells / {bits} bit")
    ax[0].plot([0, 1], [1, 0], "k--", lw=1, label="linear target T(1 - h/bits)")
    ax[0].set_xlabel("Normalised Hamming distance h / bits")
    ax[0].set_ylabel("Fraction of reads sensed on (count / T)")
    ax[0].set_title(f"(a) Frozen 128-bit point: mu = {MU} V, sigma = {SIGMA:.4f} V", fontsize=10)
    ax[0].grid(alpha=.25)
    ax[0].legend(fontsize=7, frameon=False)

    cmap2 = plt.get_cmap("plasma")
    for i, cells in enumerate(ppt_scales):
        h, mc, acc, gaps = c2[(OP_PPT[0], cells)]
        bits = cells // 2
        col = cmap2(i / max(1, len(ppt_scales) - 1) * 0.85)
        ax[1].plot(h / bits, mc / reads, "s-", ms=3.5, color=col, label=f"{cells} cells / {bits} bit")
    ax[1].set_xlabel("Normalised Hamming distance h / bits")
    ax[1].set_ylabel("Fraction of reads sensed on (count / T)")
    ax[1].set_title(f"(b) PPT small-string setting: mu = {OP_PPT[1]} V, sigma = {OP_PPT[2]} V", fontsize=10)
    ax[1].grid(alpha=.25)
    ax[1].legend(fontsize=7, frameon=False)

    labels = [f"{r['cells']}\n({r['bits']} bit)" for r in s1]
    x = np.arange(len(s1))
    ax[2].bar(x - 0.2, [r["mean_ranking_accuracy_consecutive_samples"] for r in s1], 0.4,
              color="#2B6F9C", label=f"frozen point (mu = {MU} V)")
    ppt_by_cells = {r["cells"]: r["mean_ranking_accuracy_consecutive_samples"] for r in s2}
    ax[2].bar(x + 0.2, [ppt_by_cells.get(r["cells"], np.nan) for r in s1], 0.4,
              color="#D58035", label=f"PPT setting (mu = {OP_PPT[1]} V)")
    ax[2].axhline(0.5, color="gray", ls=":", lw=1)
    ax[2].set_xticks(x)
    ax[2].set_xticklabels(labels, fontsize=8)
    ax[2].set_xlabel("Cells per string (bits)")
    ax[2].set_ylabel("Mean ranking accuracy, consecutive sampled h")
    ax[2].set_ylim(0, 1.05)
    ax[2].set_title("(c) Distance ranking accuracy vs string size", fontsize=10)
    ax[2].grid(alpha=.25, axis="y")
    ax[2].legend(fontsize=7, frameon=False, loc="lower right")
    fig.suptitle(f"3D NAND GRNG-CAM: cell scaling and Hamming-distance readout "
                 f"({mode} run, T = {reads}, {layouts} layouts, ngspice)")
    fig.tight_layout()
    fig.savefig(RESULTS / "scaling_accuracy.png", dpi=160)
    plt.close(fig)

    shutil.rmtree(WORK, ignore_errors=True)
    meta = dict(mode=mode, scales_cells=scales, reads_per_trial_T=reads, layouts=layouts,
                h_subset_quick=h_subset, seed=SEED, elapsed_s=round(time.time() - t0, 1),
                ltspice_anchor_check_128bit=anchor, decks_retried_with_gmin=list(RETRIES), summary=summary)
    (RESULTS / "scaling_run_info.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"  128-bit anchor replay vs LTspice: {anchor['decisions']} decisions, "
          f"{anchor['decision_differences_vs_ltspice']} differences; counts ngspice {anchor['ngspice_counts']} "
          f"vs LTspice {anchor['ltspice_counts']}")
    print(f"  wrote results/scaling_summary.csv, results/count_vs_h_*.csv, results/ranking_accuracy.csv, "
          f"results/scaling_accuracy.png ({meta['elapsed_s']} s)")
    if anchor["decision_differences_vs_ltspice"] != 0:
        print("ERROR: anchor replay disagrees with LTspice", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

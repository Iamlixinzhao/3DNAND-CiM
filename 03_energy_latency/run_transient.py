#!/usr/bin/env python3
"""
Cold-start vs warm-start: word-line energy and latency of T repeated reads.

Idea
----
The stochastic Hamming readout senses every candidate string T times (T = 500 in the
paper) and counts how often it conducts. The count is high for small Hamming
distance and low for large distance.

  * cold-start: before every read, all 128 noisy word lines (WLs) are discharged to
    0 V and then charged again to their new noisy value (about 5.5 V).
  * warm-start: the WLs are charged once to the first noisy value and then only
    moved by the small read-to-read noise change (a few tenths of a volt).
    The energy to charge a capacitor grows with the square of the voltage swing,
    so small swings cost much less.

The original LTspice decks are static (DC) and contain no capacitances. For this
transient study each noisy WL got a driver resistance R_drv = 200 ohm and a
capacitance C_WL = 5 pF, the edges are 2 ns, and internal string nodes have
0.1 fF. These are ENGINEERING ESTIMATES, not measured values (see the root README).

Energy = integral of the positive driver power (energy drawn from the WL drivers;
energy returned during discharge is not counted as recovered).

Usage
-----
  python3 run_transient.py          # same as --quick
  python3 run_transient.py --quick  # live ngspice run with T = 2 reads (cold and warm),
                                    # checked against the saved LTspice DC currents,
                                    # plus the verified full T = 500 tables
  python3 run_transient.py --full   # re-run the whole T = 500 cold and warm transient
                                    # (about 30 minutes per mode) and rebuild the tables
"""
from __future__ import annotations

import argparse
import csv
import json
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
CAL_REF = HERE.parent / "02_ltspice_calibration" / "reference" / "ltspice_reference_128bit.npz"

R_DRV = 200.0        # ohm, WL driver resistance (engineering estimate)
C_WL = 5e-12         # F, WL capacitance (engineering estimate)
C_NODE = 0.1e-15     # F, internal string node capacitance
T_EDGE = 2e-9        # s, ramp time of every WL transition
T_CYCLE = 200e-9     # s, length of one read cycle
T_STEP = T_EDGE / 5  # s, max transient step
BACK = 10e-9         # s, sense 10 ns before the end of the hold
I_SENSE = 100e-9
HS = [0, 16, 32, 48, 64, 80, 96, 112, 128]
TS = [50, 100, 200, 500]


def fmt(x):
    return f"{x:.12g}"


def schedule(mode, targets):
    """Driver waveform breakpoints for every WL, and the time window of every read."""
    T, nwl = targets.shape
    pwl = [[] for _ in range(nwl)]
    windows = []
    if mode == "cold":
        for k in range(T):
            t0 = k * T_CYCLE
            for j in range(nwl):
                v = targets[k, j]
                p = pwl[j]
                if k == 0:
                    p.append((0.0, 0.0))
                p.append((t0 + T_EDGE, v))
                p.append((t0 + T_CYCLE - T_EDGE, v))
                p.append((t0 + T_CYCLE, 0.0))
            windows.append((t0, t0 + T_CYCLE))
        tend = T * T_CYCLE
    else:  # warm
        for j in range(nwl):
            pwl[j].append((0.0, 0.0))
            pwl[j].append((T_EDGE, targets[0, j]))
        windows.append((0.0, T_CYCLE))
        for k in range(1, T):
            t0 = T_CYCLE + (k - 1) * T_CYCLE
            for j in range(nwl):
                pwl[j].append((t0, targets[k - 1, j]))
                pwl[j].append((t0 + T_EDGE, targets[k, j]))
            windows.append((t0, t0 + T_CYCLE))
        tend = T * T_CYCLE
    return pwl, windows, tend


def string_lines(h, mask):
    """Device lines of one 256-cell string with Hamming distance h (same as the LTspice decks)."""
    tag = f"H{h:02d}"
    L = [f"VBL{tag} BL{tag} 0 0.7"]
    upper = f"BL{tag}"
    for bit in range(1, 129):
        first, second = ("LVT", "HVT") if mask[bit - 1] else ("HVT", "LVT")
        mid = f"N{tag}_{2*bit-1:03d}"
        low = "0" if bit == 128 else f"N{tag}_{2*bit:03d}"
        L.append(f"M{tag}_{2*bit-1} {upper} VREAD_HIGH {mid} {mid} {first} W=10u L=1u")
        L.append(f"M{tag}_{2*bit} {mid} P{bit:02d} {low} {low} {second} W=10u L=1u")
        upper = low
    nodes = sorted({n for l in L[1:] for n in (l.split()[1], l.split()[3]) if n.upper().startswith("N")})
    L += [f"CN_{n} {n} 0 {fmt(C_NODE)}" for n in nodes]
    return L


def write_deck(path, mode, targets, masks, out_csv):
    pwl, windows, tend = schedule(mode, targets)
    L = ["* transient cold/warm start deck derived from Xinzhao's LTspice DC decks",
         ".model LVT NMOS(Level=1 VTO=-2.369 KP=200u LAMBDA=0.02)",
         ".model HVT NMOS(Level=1 VTO=5.312 KP=200u LAMBDA=0.02)",
         ".options reltol=1e-4 abstol=1e-13 vntol=1e-7"]
    for j in range(128):
        pts = " ".join(f"{fmt(t)} {fmt(v)}" for t, v in pwl[j])
        L.append(f"VDRV{j+1:03d} D{j+1:03d} 0 PWL({pts})")
        L.append(f"RDRV{j+1:03d} D{j+1:03d} P{j+1:02d} {fmt(R_DRV)}")
        L.append(f"CWL{j+1:03d} P{j+1:02d} 0 {fmt(C_WL)}")
    L.append(f"VPASS DPASS 0 PWL(0 0 {fmt(T_EDGE)} 8)")
    L.append(f"RPASS DPASS VREAD_HIGH {fmt(R_DRV)}")
    L.append(f"CPASS VREAD_HIGH 0 {fmt(C_WL)}")
    for h in HS:
        L += string_lines(h, masks[h])
    L.append(f".tran {fmt(T_STEP)} {fmt(tend)} 0 {fmt(T_STEP)}")
    saves = ([f"i(vdrv{j+1:03d})" for j in range(128)] + ["i(vpass)"]
             + [f"i(vblh{h:02d})" for h in HS] + [f"v(p{j+1:02d})" for j in range(128)])
    L += [".control", "run", f"wrdata {out_csv} " + " ".join(saves), ".endc", ".end"]
    path.write_text("\n".join(L) + "\n")
    return pwl, windows


def load_wrdata(path, names):
    d = np.loadtxt(path)
    out = {"time": d[:, 0]}
    for i, n in enumerate(names):
        out[n] = d[:, 2 * i + 1]
    return out


def cumtrap(y, t):
    return np.concatenate([[0.0], np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(t))])


def driver_wave(pwl_j, t):
    tt, vv = zip(*pwl_j)
    return np.interp(t, tt, vv)


def analyse(mode, targets, csv_path):
    names = ([f"i(vdrv{j+1:03d})" for j in range(128)] + ["i(vpass)"]
             + [f"i(vblh{h:02d})" for h in HS] + [f"v(p{j+1:02d})" for j in range(128)])
    d = load_wrdata(csv_path, names)
    t = d["time"]
    pwl, windows, _ = schedule(mode, targets)
    drawn = np.zeros_like(t)
    for j in range(128):
        vd = driver_wave(pwl[j], t)
        drawn += np.maximum(vd * (-d[f"i(vdrv{j+1:03d})"]), 0)
    cd = cumtrap(drawn, t)
    vpass = np.interp(t, [0, T_EDGE], [0, 8.0])
    e_pass = float(cumtrap(np.maximum(vpass * (-d["i(vpass)"]), 0), t)[-1])
    rows = []
    for k, (w0, w1) in enumerate(windows):
        t_sense = ((w0 + T_CYCLE - T_EDGE) if mode == "cold" else w1) - BACK
        row = dict(read=k + 1, E_wl_drawn_cum_J=float(np.interp(w1 - 1e-12, t, cd)))
        for h in HS:
            I = float(np.interp(t_sense, t, -d[f"i(vblh{h:02d})"]))
            row[f"I_h{h:02d}_A"] = I
            row[f"on_h{h:02d}"] = int(I >= I_SENSE)
        rows.append(row)
    return rows, e_pass


def run_mode(mode, T):
    ref = np.load(CAL_REF)
    gates, masks_all = ref["gates"], ref["masks"].astype(bool)
    masks = {h: masks_all[h] for h in HS}
    targets = gates[:T]
    cir = WORK / f"{mode}_T{T}.cir"
    out = WORK / f"{mode}_T{T}.csv"
    write_deck(cir, mode, targets, masks, out)
    t0 = time.time()
    with open(WORK / f"{mode}_T{T}.log", "w") as f:
        subprocess.run(["ngspice", "-b", str(cir)], stdout=f, stderr=subprocess.STDOUT)
    rows, e_pass = analyse(mode, targets, out)
    return mode, rows, e_pass, time.time() - t0


def compare_with_ltspice(rows, T):
    LT = np.load(CAL_REF)["ltspice_A"][:T]
    diffs, maxd = 0, 0.0
    counts = {}
    for h in HS:
        I = np.array([r[f"I_h{h:02d}_A"] for r in rows])
        R = LT[:, h]
        diffs += int(np.count_nonzero((I >= I_SENSE) != (R >= I_SENSE)))
        maxd = max(maxd, float(np.max(np.abs(I - R))))
        counts[h] = (int(np.sum(I >= I_SENSE)), int(np.sum(R >= I_SENSE)))
    return diffs, maxd * 1e9, counts


def print_verified_tables():
    print("  verified full T = 500 study (reference/cold_vs_warm_T_sweep.csv):")
    print("    T    cold WL energy   warm WL energy   reduction   cold ready lat.  warm ready lat.")
    for r in csv.DictReader(open(REF / "cold_vs_warm_T_sweep.csv")):
        print(f"    {r['T']:>3}  {float(r['cold_WL_energy_nJ']):10.1f} nJ  {float(r['warm_WL_energy_nJ']):10.1f} nJ"
              f"   {float(r['WL_energy_reduction_x']):6.1f}x   {float(r['cold_ready_latency_us']):8.3f} us"
              f"     {float(r['warm_ready_latency_us']):8.3f} us")
    cv = list(csv.DictReader(open(REF / "count_vs_h.csv")))
    print("  T=500 counts vs h (cold / warm / LTspice DC): " + ", ".join(
        f"h={r['h']}: {r['cold_count_T500']}/{r['warm_count_T500']}/{r['ltspice_dc_count_T500']}" for r in cv))


def build_tables_from_per_read(per_read, e_pass):
    """Rebuild cold_vs_warm_T_sweep.csv and count_vs_h.csv from per-read rows (full mode)."""
    S = json.load(open(REF / "main_summary.json"))
    rows = []
    for T in TS:
        c = per_read["cold"][T - 1]["E_wl_drawn_cum_J"]
        w = per_read["warm"][T - 1]["E_wl_drawn_cum_J"]
        cl = S["cold"]["T"][str(T)]["ready_latency_s"]
        wl = S["warm"]["T"][str(T)]["ready_latency_s"]
        rows.append(dict(T=T, cold_WL_energy_nJ=c * 1e9, warm_WL_energy_nJ=w * 1e9,
                         WL_energy_reduction_x=c / w,
                         cold_WL_energy_per_read_nJ=c / T * 1e9, warm_WL_energy_per_read_nJ=w / T * 1e9,
                         passWL_charge_once_pJ=e_pass["cold"] * 1e12,
                         fixed_cycle_latency_us=T * 0.2,
                         cold_ready_latency_us=cl * 1e6, warm_ready_latency_us=wl * 1e6,
                         ready_latency_speedup_x=cl / wl))
    with open(RESULTS / "cold_vs_warm_T_sweep_rerun.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    LT = np.load(CAL_REF)["ltspice_A"]
    old = {int(r["h"]): r for r in csv.DictReader(open(REF / "count_vs_h.csv"))}
    out = []
    for h in HS:
        row = dict(h=h, analytical_p_on=old[h]["analytical_p_on"])
        for T in TS:
            for mode in ("cold", "warm"):
                row[f"{mode}_count_T{T}"] = sum(r[f"on_h{h:02d}"] for r in per_read[mode][:T])
            row[f"ltspice_dc_count_T{T}"] = int(np.sum(LT[:T, h] >= I_SENSE))
            row[f"analytical_expected_T{T}"] = old[h][f"analytical_expected_T{T}"]
        out.append(row)
    with open(RESULTS / "count_vs_h_rerun.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(out[0]))
        wr.writeheader()
        wr.writerows(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--quick", action="store_true")
    g.add_argument("--full", action="store_true")
    ap.add_argument("--quick-reads", type=int, default=2)
    args = ap.parse_args()
    if shutil.which("ngspice") is None:
        print("ERROR: ngspice not found on PATH", file=sys.stderr)
        return 2
    RESULTS.mkdir(exist_ok=True)
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    T = 500 if args.full else args.quick_reads
    mode_name = "full" if args.full else "quick"

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda m: run_mode(m, T), ["cold", "warm"]))
    per_read, e_pass, ok = {}, {}, True
    live = []
    for mode, rows, ep, el in results:
        per_read[mode] = rows
        e_pass[mode] = ep
        diffs, maxd, counts = compare_with_ltspice(rows, T)
        ok &= diffs == 0
        e = rows[-1]["E_wl_drawn_cum_J"]
        live.append(dict(mode=mode, T=T, WL_energy_nJ=e * 1e9, pass_WL_energy_pJ=ep * 1e12,
                         decision_differences_vs_ltspice_dc=diffs, max_abs_current_diff_nA=maxd,
                         counts_vs_ltspice=";".join(f"h{h}:{a}/{b}" for h, (a, b) in counts.items()),
                         runtime_s=round(el, 1)))
        print(f"  live {mode}-start, T = {T}: WL energy {e*1e9:.3f} nJ, pass-WL charge {ep*1e12:.1f} pJ, "
              f"{diffs} decision differences vs LTspice DC, max |dI| {maxd:.3f} nA ({el:.1f} s)")
    print(f"  live energy ratio cold/warm at T = {T}: "
          f"{live[0]['WL_energy_nJ'] / live[1]['WL_energy_nJ']:.2f}x")
    with open(RESULTS / f"transient_live_{mode_name}.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(live[0]))
        wr.writeheader()
        wr.writerows(live)
    for mode in ("cold", "warm"):
        with open(RESULTS / f"per_read_{mode}_{mode_name}.csv", "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(per_read[mode][0]))
            wr.writeheader()
            wr.writerows(per_read[mode])

    if args.full:
        build_tables_from_per_read(per_read, e_pass)
        print("  wrote results/cold_vs_warm_T_sweep_rerun.csv and results/count_vs_h_rerun.csv")
    else:
        for fn in ("cold_vs_warm_T_sweep.csv", "count_vs_h.csv", "main_summary.json"):
            shutil.copy(REF / fn, RESULTS / fn)
        print_verified_tables()
        print("  copied verified tables to results/")
    shutil.rmtree(WORK, ignore_errors=True)
    if not ok:
        print("ERROR: transient decisions differ from LTspice DC", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

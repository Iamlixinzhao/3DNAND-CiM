# 03 - Cold-start vs warm-start: energy and latency

## Question

The readout repeats the same sensing step T times. How much word-line energy and time does it
cost if the word lines are reset to 0 V before every read (**cold-start**), compared with
keeping them near mu and only changing them by the small noise step (**warm-start**)?

## Circuit

* Same 128-bit / 256-cell strings as the original LTspice DC decks, 9 candidate strings with
  h = 0, 16, 32, 48, 64, 80, 96, 112, 128, and the original 500 word-line voltage draws.
* Added for the transient simulation (not in the original static decks):
  each noisy WL has a driver resistance **R_drv = 200 ohm** and a capacitance **C_WL = 5 pF**,
  every transition has a **2 ns** edge, internal string nodes have 0.1 fF, and the pass WLs are
  charged once from 0 to 8 V through the same R and C.
  **These parasitics are engineering estimates, pending collaborator measurements.**
* One read cycle is 200 ns. The current is sampled 10 ns before the end of the hold.
* Energy = integral of the positive driver power (discharge energy is not recovered).

## Run

```bash
python3 run_transient.py --quick   # live ngspice transient with T = 2 reads, cold and warm,
                                   # checked against LTspice DC; prints the verified T = 500 tables
python3 run_transient.py --full    # re-runs the full T = 500 cold and warm transients (about 30 min each)
                                   # and writes results/*_rerun.csv
```

## Verified results (`reference/`)

| T | Cold WL energy | Warm WL energy | Reduction | Cold ready latency | Warm ready latency |
|---:|---:|---:|---:|---:|---:|
| 50 | 610.1 nJ | 25.9 nJ | 23.5x | 1.031 us | 0.433 us |
| 100 | 1,217.1 nJ | 36.4 nJ | 33.4x | 1.879 us | 0.803 us |
| 200 | 2,429.6 nJ | 57.6 nJ | 42.2x | 4.007 us | 1.559 us |
| 500 | 6,068.3 nJ | 121.4 nJ | **50.0x** | 9.225 us | 3.864 us |

* Pass-WL charge 0 -> 8 V once: 251.8 pJ.
* "Ready" latency = time until all WLs are within 1 mV of their target and all decisions are final.
  It only measures word-line settling; bit-line precharge and sensing time are not included.
* Decisions: at the 9 distances and T = 50/100/200/500, cold, warm and LTspice DC counts agree
  (4,500 decisions, 0 differences). T = 500 counts: 500, 499, 440, 336, 231, 139, 97, 49, 26.

Files: `reference/cold_vs_warm_T_sweep.csv`, `reference/count_vs_h.csv`,
`reference/main_summary.json`, `reference/per_read_{cold,warm}.csv` (per-read energies, currents
and settling times). `transient_source/` keeps the original generation and analysis scripts;
they expect the large raw files and the original source tree, so use `run_transient.py` to run.
The live quick run writes `results/transient_live_quick.csv` and per-read files.

# 04 - External baselines, CAM reference points and figures

## Run

```bash
python3 baselines.py    # writes the comparison tables to results/
python3 make_plots.py   # writes results/summary_T500_warm_start.png and results/peripheral_sensitivity.png
```

## Baseline: conventional read-out + host Hamming distance

Full data flow, constants and low/high definition: [BASELINE_SAMSUNG_980PRO.md](BASELINE_SAMSUNG_980PRO.md).

All N stored 128-bit codes are read out of a 3D NAND SSD, moved over the bus, and the host
computes exact Hamming distances.

| Input | Value | Source and label |
|---|---|---|
| SSD read energy | ~108.9 pJ/bit | Samsung 980 PRO datasheet, 6.1 W / 7,000 MB/s. **Drive-level estimate** (controller, DRAM, PCIe included), not NAND-chip energy. |
| DRAM access | 1.3-2.6 nJ | Horowitz, ISSCC 2014 |
| 32-bit add | 0.1 pJ | Horowitz, ISSCC 2014 |
| Page read time | 22.5 us | Flash-Cosmos (MICRO 2022), **SLC-mode chip t_R**, 16 KiB page |

## This work, with the decisions of 26 Dec 2026

* Rows: N = 10^4, 10^5 and 10^6 vectors, all at **P = 16,384** parallel strings
  (1, 7 and 62 batches). The earlier "10^6 vectors at P = 131,072" row is **removed** from the
  main table, because a 5 pF word-line capacitance is clearly too small at that parallelism.
* **WL-only** column: word-line driver energy from the transient study (warm-start, T = 500).
* **With peripheral estimates** column: adds bit-line precharge (C_BL = 0.1-0.3 pF at 0.7 V) and
  sense amplifier + counter (0.05-0.2 pJ per bit line per read). **Engineering estimates pending
  collaborator specs.**
* Latency: T x sensing time x batches, sensing time 0.2 / 1 / 5 us, worst case 22.5 us
  (every sample is a full page read). `latency_table.csv` compares with the baseline streaming
  time and the serial-page time, for serial batches and for 7 planes in parallel.

| N | Baseline (uJ) | WL-only warm (uJ) | Saving WL-only | With peripherals (uJ) | Saving with peripherals |
|---:|---:|---:|---:|---:|---:|
| 10^4 | 165-191 | 0.122 | ~1,360-1,574x | 0.93-2.96 | **~56-205x** |
| 10^5 | 1,654-1,914 | 0.851 | ~1,943-2,249x | 6.53-20.75 | **~80-293x** |
| 10^6 | 16,544-19,144 | 7.54 | ~2,194-2,539x | 57.8-183.8 | ~90-331x |

## Published CAM reference points (`results/cam_reference_points.csv`)

3D-NAND CAM (Yang et al. 2023), SRAM TCAMs, and 2FeFET TCAM (Ni et al., Nature Electronics 2019)
are listed with their reported energy and latency. They perform a **one-shot exact match**
(match / no match). This work performs **T = 500 reads and returns a graded Hamming distance**,
which can rank candidates by similarity. Because the functions differ, the table is a reference
for context, **not** a per-bit energy contest.

`reference/` keeps the earlier (22 Dec 2026) tables and figure for comparison.

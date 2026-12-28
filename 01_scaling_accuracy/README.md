# 01 - Cell scaling and Hamming-distance accuracy

## Question

If the same read voltages and the same noise are used, how does the stochastic readout behave
when the NAND string gets longer: 4, 8, 16, 32, 64, 128, 256 cells, and 512 cells in `--full`?
Two cells store one bit, so these strings hold 2, 4, 8, 16, 32, 64, 128 and 256 bits.

Xinzhao's PPT follows the same "start small, then grow" path: slides 28-33 show
**4-bit / 8-cell**, **10-bit / 20-cell** and **32-bit / 64-cell** strings, then
**128-bit / 256-cell** (slide 34). The 4-cell (2-bit) string is added here as the smallest
step. The PPT plots "sensed-on reads out of 500" against the Hamming distance h, which is
exactly what this script computes.

## Run

```bash
python3 run_scaling_demo.py --quick   # 4..256 cells, T = 20 reads, 2 random layouts; 256 cells at 9 distances
python3 run_scaling_demo.py --full    # 4..512 cells, T = 500 reads, 8 random layouts, every distance
```

## What the script does

1. For each string size and each "layout" (random placement of the mismatched bits), it builds
   one candidate string for every Hamming distance h.
2. It writes ngspice netlists with the **same circuit as the original LTspice decks**:
   Level-1 `LVT VTO=-2.369`, `HVT VTO=5.312`, `KP=200u`, `LAMBDA=0.02`, `W/L = 10u/1u`,
   bit line 0.7 V, pass gates 8 V, body tied to source.
   * matched bit: HVT cell with gate at 8 V, then LVT cell with gate at the noisy low voltage
   * mismatched bit: LVT cell with gate at 8 V, then HVT cell with gate at the noisy low voltage
3. Noisy low read voltage = mu + sigma * z, with z = clip(sum of 12 uniform samples - 6, -2, 2),
   the same noise law as the original experiments. All candidate strings of one layout share the
   same noise draws, as in the original decks.
4. Each read is one DC solution. A read is counted if the bit-line current is >= 100 nA.
5. It computes, for every h, the count of conducting reads, and the **ranking accuracy** between
   neighbouring distances: P(C_h > C_h+1) + 0.5 P(tie), averaged over layouts (same definition as
   in the original reports).
6. As a cross-check it replays the original 128-bit LTspice inputs (same word-line voltages and
   mismatch positions) and compares with the saved LTspice currents.

Two operating points are simulated:

* **frozen_128bit_point**: mu = 5.550 V, sigma = 0.108070345 V, the point chosen for the
  128-bit / 256-cell string, used unchanged at every size.
* **ppt_small_string_setting**: mu = 5.335 V, sigma = 0.075 V, one of the settings on the early
  PPT slides for 4-bit / 8-cell and 10-bit / 20-cell strings.

Why two? At mu = 5.55 V a short string has little series resistance, so even a mismatched
string passes more than 100 nA and the count stays near T for every h. The lower PPT setting
shows the distance dependence of the small strings.

## Outputs (`results/`)

| File | Content |
|---|---|
| `scaling_summary.csv` | One row per operating point and string size: mean count at h = 0 and h = max, correlation of count with h (Pearson, Spearman), mean ranking accuracy, RMSE to the linear target T(1 - h/bits). |
| `count_vs_h_<cells>cells_<bits>bit.csv` | Count per layout and mean count vs h at the frozen point. |
| `count_vs_h_<cells>cells_<bits>bit_ppt_setting.csv` | Same at the PPT small-string setting. |
| `ranking_accuracy.csv` | Ranking accuracy for each pair of consecutive sampled distances. |
| `scaling_accuracy.png` | Summary figure: count vs h at both operating points, and ranking accuracy vs size. |
| `scaling_run_info.json` | Settings, runtime, and the 128-bit LTspice cross-check. |

`netlists/` keeps one readable netlist per size and operating point (layout 0).

Note: in `--quick`, the 256-cell string is simulated at 9 evenly spaced distances
(0, 16, ..., 128), so its ranking accuracy compares distances 16 apart and is higher than the
adjacent-distance accuracy. `--full` uses every distance.

## `ltspice_originals/`

Curated copies of the original files (macOS `._*` files and large batch logs removed):

* `analytical_model/`: `stack_model.py`, `design_window.py`, `run_validation.py`, derivation notes.
* `rmse_threshold_128/`: reports and two original DC netlists of the 128-bit threshold study
  (the frozen point mu = 5.55 V, sigma = 0.108070345 V).
* `cell_scaling_512/`, `optimized_512/`: reports and summaries of the 512-cell scaling studies.
* `inverse_design_validation/`: report and one netlist of the inverse-design validation.

The original scripts use paths from Xinzhao's Mac and call LTspice; they are kept for reference.
The runnable, portable version is `run_scaling_demo.py`.

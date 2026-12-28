# 3DNAND-CiM

## Interactive GitHub Pages demo

[Open the interactive demo](https://Iamlixinzhao.github.io/3DNAND-CiM/)

An animation of randomized word-line voltages and repeated current sensing in one short NAND string.

- 4 bits / 8 cells, using two complementary threshold-state cells per bit.
- Click the Query or Data bits to change mismatch positions; Query switches the complementary WL drives while Data sets the stored threshold states.
- Adjustable low-read voltage and random-voltage scale.
- Live Gaussian-approximation diagram: voltage center, width, ±2σ clipping, and voltage mass on either side of the high threshold.
- Animated sampling, whole-string current sensing, and count accumulation.
- Single-read and 500-read modes.

Open [`index.html`](index.html) locally or use the GitHub Pages link above. No installation, backend, or model download is needed.

**Scope:** This is an uncalibrated Level-1 MOS mechanism demonstration, not a validated 3D NAND simulator or a silicon measurement result. Animation timing does not represent hardware latency.

See [model assumptions](DEMO_MODEL.md) for electrical parameters, randomization, and limitations.

---

# 3D NAND GRNG-CAM: simulation code for the DAC27 / Nature Electronics paper

This repository also collects the circuit simulations behind the paper on **stochastic Hamming-distance
retrieval inside a 3D NAND flash array**. It is written so that a reader who has never used a
circuit simulator can understand what was simulated, run everything with one command, and see
where every number comes from.

**You do not need LTspice.** The original simulations were done in LTspice, but this release runs
them with **ngspice**, a free, open-source simulator that solves the same circuit equations.
Module 02 shows that ngspice reproduces the original LTspice results exactly (64,500 reads,
0 different decisions).

## 1. Quick start

```bash
# install the simulator once (Ubuntu/Debian; on macOS use: brew install ngspice)
sudo apt-get install ngspice
# Python packages, if missing
python3 -m pip install -r requirements.txt

./run_all.sh            # quick check of all four modules
./run_all.sh --full     # full reproduction (about 1 hour, dominated by the T = 500 transient)
```

`run_all.sh` checks for `ngspice` and a Python with numpy and matplotlib, runs the four modules,
and lists every output file it produced. Each module can also be run on its own, for example
`python3 03_energy_latency/run_transient.py --quick`.

## 2. What the circuit does, in plain words

* A database of binary codes (for example 128-bit hashes of images) is stored in 3D NAND flash.
* A query code is applied to the array. For each stored code, the hardware should say how
  different it is from the query. The difference is the **Hamming distance** `h`: the number of
  bit positions where query and stored code disagree.
* Each stored code sits in one **NAND string** (a chain of memory cells in series). The string
  conducts current only if every cell in it is switched on.
* The design stores each bit in **two cells** (the bit and its complement). A bit position where
  query and data match leaves both cells on. A mismatched position leaves one
  high-threshold cell only weakly driven, so it can block the string.
* A small random voltage ("noise", meant to come from a Gaussian random number generator, GRNG)
  is added to the read voltage. Because of this noise, a string with `h` mismatches conducts on
  some reads and not on others. The string is read **T times** (T = 500) and the number of
  conducting reads is counted. **A high count means a small distance**, a low count means a large
  distance. So the count is a graded similarity score, obtained without moving data out of the chip.

## 3. Glossary for non-hardware readers

| Term | Meaning |
|---|---|
| **3D NAND string** | A vertical stack of flash memory cells connected in series, like a chain of switches. Current flows through the string only if all cells conduct. |
| **Cell** | One flash transistor. Its **threshold voltage** (V_t) is set during programming and stores data. |
| **LVT / HVT** | Low-threshold state (V_t = -2.369 V, always on at read voltages) and high-threshold state (V_t = 5.312 V, on only if its gate is well above 5.3 V). |
| **Word line (WL)** | The wire that drives the gates of cells in one layer. The 128 "noisy" WLs carry the low read voltage plus noise; the other WLs ("pass" WLs) are held at 8 V so their cells always conduct. |
| **Pass WL** | A word line held at a high voltage (8 V here) so that its cells act as closed switches. Charging the pass WLs from 0 to 8 V once costs 251.8 pJ in the transient model. |
| **Bit line (BL)** | The wire at the top of the string where the current is measured. Held at V_BL = 0.7 V. |
| **Sense amplifier (SA)** | The circuit that decides whether the bit-line current is above the sensing threshold. |
| **Sensing threshold (100 nA)** | A read counts as "conducting" (sensed on) if the bit-line current is at least 100 nA = 0.0000001 A. |
| **Hamming distance h** | Number of bit positions in which query and stored code differ. |
| **T** | Number of repeated reads per query. The count of conducting reads (0..T) is the output. |
| **mu, sigma** | Mean and spread of the noisy low read voltage. Main operating point: mu = 5.550 V, sigma = 0.108070345 V. |
| **SPICE** | Standard family of circuit simulators. It computes voltages and currents of a circuit described in a text file. |
| **Netlist (.cir / .net)** | The text file that describes a circuit: one line per component (transistor, voltage source, resistor, capacitor) plus analysis commands. LTspice saves netlists as `.net`; ngspice reads the same text as `.cir`. |
| **LTspice** | Free circuit simulator from Analog Devices, with a graphical interface, used for the original study. |
| **ngspice** | Free, open-source circuit simulator that runs in batch mode from the command line. Used here so the code runs without LTspice. |
| **DC operating point** | Simulation of the steady state with constant voltages. Used for the accuracy studies: each read is one DC solution. |
| **Transient simulation** | Simulation of voltages and currents over time. Needed to compute energy and latency of charging the word lines. |
| **Cold-start** | Before every read, the noisy WLs are discharged to 0 V and charged again to about 5.5 V. Simple, but costs a lot of energy. |
| **Warm-start** | The noisy WLs stay near 5.5 V between reads and only move by the small noise change. Much less energy, same decisions. |
| **Level-1 MOSFET model** | The simplest transistor equation set in SPICE. The study uses LVT `VTO=-2.369`, HVT `VTO=5.312`, `KP=200u`, `LAMBDA=0.02`, `W/L=10u/1u`. |

### Why ngspice reproduces LTspice without LTspice installed

Both simulators read the same netlist syntax and solve the same Level-1 transistor equations.
The only difference that matters here is one LTspice feature: the original decks set the
word-line voltages with behavioural sources written `B... V=table(V(READ_INDEX), ...)`, and
ngspice does not know the `table()` function. The release therefore uses ordinary DC voltage
sources and sets their value before each read with the ngspice command `alter`. The circuit is
unchanged, and module 02 checks the result against the saved LTspice currents.

### Opening a preserved netlist in the LTspice graphical interface (optional)

1. Install LTspice (free, Windows or macOS).
2. Open any `.net` file from `01_scaling_accuracy/ltspice_originals/` with *File > Open* (choose
   file type "Netlist").
3. Run it with *Simulate > Run*. The original decks sweep `VINDEX` from 1 to the number of reads
   (`.dc VINDEX 1 N 1`); each step is one read. Plot `I(VBL...)` and compare with 100 nA.

The generated `.cir` files in `01_scaling_accuracy/netlists/` are written for ngspice batch mode
(they contain `.control` blocks with `alter` commands).

## 4. Repository map

| Folder / file | Content |
|---|---|
| `index.html`, `DEMO_MODEL.md`, `.nojekyll` | Interactive GitHub Pages demo of the probabilistic NAND readout mechanism. |
| `run_all.sh`, `requirements.txt` | One-command run of all simulation modules. |
| `01_scaling_accuracy/` | Cell-scaling study from 4 cells (2 bits) to 256 cells (128 bits), and 512 cells (256 bits) in `--full`. Count vs Hamming distance and ranking accuracy. `ltspice_originals/` keeps key original LTspice decks, analytical model scripts and reports. |
| `02_ltspice_calibration/` | ngspice vs LTspice check on the original 128-bit inputs. |
| `03_energy_latency/` | Transient cold-start vs warm-start energy and latency, T = 50/100/200/500. `reference/` holds the verified results; `transient_source/` the original analysis scripts. |
| `04_baselines_and_plots/` | External baseline (read-out + host Hamming), peripheral-circuit estimates, published CAM reference points, and figures. |
| `memos/` | Discussion memos of 26 Dec 2026 (in Chinese) on WL parasitics, baseline sources, peripheral estimates and the Nature Electronics assessment. |

## 5. Key results

| Result | Value | Where |
|---|---|---|
| ngspice vs LTspice calibration | 64,500 DC reads, **0** decision differences, median relative current difference 6.5e-7, max difference 4.8 nA (threshold 100 nA) | `02_ltspice_calibration/` |
| Warm-start vs cold-start WL energy, T = 500 | cold 6,068 nJ, warm 121.4 nJ, **50.0x** lower | `03_energy_latency/reference/cold_vs_warm_T_sweep.csv` |
| Same, T = 50 / 100 / 200 | 23.5x / 33.4x / 42.2x lower | same |
| WL-settling latency, T = 500 | cold 9.22 us, warm 3.86 us (**2.4x** faster); WL settling only, sensing time not included | same |
| Pass-WL charge 0 -> 8 V (once) | 251.8 pJ | `03_energy_latency/reference/main_summary.json` |
| T = 500 counts at h = 0, 16, ..., 128 | 500, 499, 440, 336, 231, 139, 97, 49, 26 (cold = warm = LTspice DC) | `03_energy_latency/reference/count_vs_h.csv` |
| Energy vs read-out baseline, WL-only, warm, P = 16,384 | N = 10^4: ~1,360-1,574x; N = 10^5: ~1,943-2,249x | `04_baselines_and_plots/results/comparison_main_table.csv` |
| Energy vs read-out baseline, **with peripheral estimates** | N = 10^4: **~56-205x**; N = 10^5: **~80-293x**; N = 10^6: ~90-331x | same |
| Latency with sensing time 0.2 / 1 / 5 us, N = 10^5, 7 serial batches | 0.7 / 3.5 / 17.5 ms; worst case (22.5 us per read) 78.8 ms | `04_baselines_and_plots/results/latency_table.csv` |

The scaling results produced by `01_scaling_accuracy/run_scaling_demo.py` are in
`01_scaling_accuracy/results/scaling_summary.csv` (see that folder's README).

## 6. Assumptions and caveats

* **Word-line parasitics are engineering estimates.** The transient study adds
  `R_drv = 200 ohm`, `C_WL = 5 pF` and `2 ns` edges (plus 0.1 fF on internal nodes). They are not
  measured and are not in the original static LTspice decks. Absolute energies scale with
  `C_WL`; the cold/warm ratio is much less sensitive because both scale together. Measured values
  are pending from the collaborators.
* **Peripheral estimates are assumptions.** Bit-line capacitance `C_BL = 0.1-0.3 pF`, sense
  amplifier + counter `0.05-0.2 pJ` per bit line per read, and sensing time `0.2 / 1 / 5 us`
  (worst case 22.5 us) are engineering estimates pending collaborator specs. With them, bit lines
  and sensing dominate the energy, and the WL-only saving of thousands drops to tens or hundreds.
* **Samsung 980 PRO ~108.9 pJ/bit** is a **drive-level** estimate from the datasheet
  (6.1 W / 7,000 MB/s). It includes controller, DRAM cache and PCIe, so it is not a NAND-chip
  read energy. A chip-level single-page read energy is still to be added.
* **Flash-Cosmos 22.5 us** is the SLC-mode chip page-read time `t_R` (16 KiB page).
* **Parallelism.** The main comparison uses P = 16,384 parallel strings. The earlier
  "10^6 vectors, P = 131,072" row was removed because 5 pF is clearly too small at that
  parallelism.
* **Published CAM reference points** (3D-NAND CAM, SRAM TCAM, 2FeFET TCAM) do a **one-shot exact
  match**. This work uses **T reads to return a graded Hamming distance**. They should be compared
  by function, not by declaring a winner on fJ/bit.
* **Device model.** Level-1 MOSFET model, body tied to source; no subthreshold conduction,
  device-to-device variation, read disturb or temperature effects. All results are simulations,
  not silicon measurements. The noise is a clipped sum of 12 uniform random numbers, a
  Gaussian-like approximation.
* **Scaling operating point.** At the frozen 128-bit point (mu = 5.55 V) short strings
  (4-32 cells) always conduct, because they have little series resistance. The scaling module
  therefore also shows the small-string read setting from the early PPT slides
  (mu = 5.335 V, sigma = 0.075 V).

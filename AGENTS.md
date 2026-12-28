# AGENTS.md — guidance for AI coding assistants

Use this file when helping a user explore **3DNAND-CiM** (Cursor, Claude Code,
Codex, etc.). Prefer `--quick` runs and the published `reference/` / `results/`
tables over inventing numbers. For human-facing overview, see `README.md`.

## Project in 30 Seconds

This repo evaluates **stochastic Hamming-distance retrieval** inside a 3D NAND
array (GRNG-CAM / compute-in-memory):

- Each **NAND string** stores one binary code (two complementary cells per bit).
- Query bits drive noisy **word-line (WL)** voltages; repeated reads sense
  string current and accumulate a **graded similarity count**.
- Closer Hamming distance → more conducting reads → higher count, **without**
  streaming every stored bit off-chip for a host XOR.

Interactive sketch: `index.html` / `DEMO_MODEL.md` (uncalibrated). The numbered
modules are the calibrated **ngspice** evaluation path.

## Where Everything Lives & How to Run

Prereqs: `ngspice` on PATH + `python3 -m pip install -r requirements.txt`.
LTspice is **not** required for reproduction.

| Path | Entry point | What it answers |
|---|---|---|
| `01_scaling_accuracy/` | `python3 run_scaling_demo.py --quick` | How count-vs-h and ranking accuracy scale from 4→256 cells |
| `02_ltspice_calibration/` | `python3 run_calibration.py --quick` | ngspice vs reference LTspice DC (0 decision diffs on 64,500 reads) |
| `03_energy_latency/` | `python3 run_transient.py --quick` | Cold-start vs warm-start WL energy and ready latency |
| `04_baselines_and_plots/` | `python3 baselines.py` then `make_plots.py` | SSD/host baselines, peripheral sensitivity, figures |
| Root | `./run_all.sh --quick` | Fast end-to-end check of all four modules (default) |
| Root | `./run_all.sh --full` | Full reproduction (~1 hour; dominated by T=500 transient) |

**Safe default for interactive exploration:** `./run_all.sh --quick` (or a
single module’s `--quick`). Use `--full` only when the user asks to re-run the
complete study. Each folder’s `README.md` has methodology and a SPICE glossary.
Verified headline numbers also live in each module’s `reference/`.

## Using SPICE MCP (`ltspice-mcp`)

With [`Cognitohazard/ltspice-mcp`](https://github.com/Cognitohazard/ltspice-mcp)
connected (`LTSPICE_MCP_SIMULATOR=ngspice`), you can:

1. **Inspect** `.net` / `.cir` decks under `01_…/netlists/`,
   `01_…/ltspice_originals/`, and generated decks from modules 02–03.
2. **Run** short DC or transient experiments (prefer tiny T / few distances).
3. **Plot** WL voltages, bit-line current, or settling waveforms and summarize
   cold-start vs warm-start behavior in plain language.

Prefer the MCP tools over shell-parsing `.raw` files when the server is
available. Point `LTSPICE_MCP_WORKING_DIR` at this repo root. See README §5 for
install + MCP JSON. Example asks:

- “Open a small netlist in `01_scaling_accuracy/netlists/` and explain matched
  vs mismatched bit cells.”
- “Why is warm-start WL energy ~50× lower than cold-start at T=500?”
- “Run a tiny transient and summarize WL settling vs bit-line current.”

## Guardrails Against Misstatement

Do **not** overclaim silicon readiness or chip-level energy. Stick to these:

1. **Device model** is Level-1 MOSFET (e.g. LVT/HVT `VTO`, `KP`, `LAMBDA`). No
   process variation, disturb, retention, or temperature. All numbers are
   **simulations**, not measured silicon.
2. **WL parasitics** in module 03 — `R_drv = 200 Ω`, `C_WL = 5 pF`, **2 ns**
   edges — are engineering estimates pending collaborator measurements.
   Absolute energies scale with `C_WL`.
3. **Peripherals** (`C_BL`, SA+counter energy, sensing time) in module 04 are
   likewise estimates; once included they **dominate** total energy vs WL-only.
4. **Samsung 980 PRO (~108.9 pJ/bit)** is a **drive-level** datasheet estimate
   (controller, DRAM, PCIe), **not** chip-level NAND page-read energy.
5. **`index.html` / `DEMO_MODEL.md`** is an uncalibrated mechanism sketch. Do
   not treat its animation timing or parameters as the calibrated SPICE model
   used in modules 01–04.
6. CAM reference points (exact match) are **context**, not a fair per-bit
   contest against this work’s T-read **graded** Hamming distance.
7. Module 03 “ready” latency is **WL settling only** (within 1 mV of target);
   bit-line precharge and sensing time are excluded unless the user asks about
   the peripheral latency table in module 04.

When quoting savings, state the condition (e.g. warm-start, T=500, P=16,384,
with/without peripherals) and point at the CSV/JSON that holds the number.

## Recommended Walkthrough Order

When a user asks “explain this repo,” walk modules in order:

1. **`01_scaling_accuracy/`** — mechanism: count vs Hamming distance as the
   string grows; complementary two-cell bits; noisy low-WL reads.
2. **`02_ltspice_calibration/`** — model fidelity: open-source ngspice matches
   the original LTspice decisions (64,500 DC reads, 0 differences).
3. **`03_energy_latency/`** — hardware savings: cold-start (reset WLs to 0 each
   read) vs warm-start (keep WLs near μ, apply small noise steps).
4. **`04_baselines_and_plots/`** — system view: vs conventional SSD readout +
   host Hamming; open assumptions on peripherals and drive-level baselines.

Then offer `./run_all.sh --quick` or a single-module `--quick` if they want a
live check. Keep answers concrete, cite paths, and flag every estimate.

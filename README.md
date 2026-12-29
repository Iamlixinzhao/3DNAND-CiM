# 3DNAND-CiM

Hardware-evaluation code for **stochastic Hamming-distance retrieval** inside a 3D NAND
flash array (GRNG-CAM). Each stored code lives in one NAND string; repeated noisy reads
produce a graded similarity count without moving data off-chip.

Interactive mechanism demo: [GitHub Pages](https://Iamlixinzhao.github.io/3DNAND-CiM/)
(`index.html` / [`DEMO_MODEL.md`](DEMO_MODEL.md)).

You do not need LTspice — the release runs on free **ngspice**. Module 02 shows ngspice
matches the original LTspice decisions on 64,500 DC reads (0 differences).

## 1. Quickstart

```bash
# install the simulator once (Ubuntu/Debian; on macOS: brew install ngspice)
sudo apt-get install ngspice

# Python packages
python3 -m pip install -r requirements.txt

./run_all.sh --quick   # live check of all four modules (minutes)
./run_all.sh --full    # full reproduction (~1 hour; dominated by T = 500 transient)
```

`run_all.sh` checks for `ngspice` and a Python with numpy/matplotlib, then runs the four
modules. Each module can also be run alone, e.g.
`python3 03_energy_latency/run_transient.py --quick`.

## 2. Repository Map

| Path | Role |
|---|---|
| `01_scaling_accuracy/` | 4-to-256 cell string scaling and stochastic Hamming-distance retrieval accuracy |
| `02_ltspice_calibration/` | Python/ngspice Level-1 3D NAND model verification against reference LTspice decks (64,500 DC reads, 0 decision deviations) |
| `03_energy_latency/` | SPICE transient simulations comparing cold-start vs. warm-start wordline energy and ready-based delay (T = 50–500) |
| `04_baselines_and_plots/` | System-level SSD/peripheral energy & latency baselines and figure generation |
| `slides/` | Latest hardware-evaluation deck, PPTX + PDF |
| `run_all.sh` | One-command driver for all four modules (`--quick` / `--full`) |
| `requirements.txt` | Python deps (numpy, matplotlib); install ngspice separately |
| `AGENTS.md` | Guidance for AI coding assistants exploring this repo |
| `index.html`, `DEMO_MODEL.md` | Interactive GitHub Pages demo and its electrical-model notes |

Each numbered folder has its own `README.md` with methodology, SPICE glossary, and run details.

## 3. Key Results

| Result | Value | Where |
|---|---|---|
| ngspice vs LTspice calibration | 64,500 DC reads, **0** decision differences; median relative ΔI = 6.5e-7 | `02_ltspice_calibration/` |
| Warm vs cold WL energy, T = 500 | cold 6,068 nJ → warm 121.4 nJ (**50.0×** lower) | `03_energy_latency/` |
| Same, T = 50 / 100 / 200 | 23.5× / 33.4× / 42.2× lower | same |
| WL-settling latency, T = 500 | cold 9.22 µs → warm 3.86 µs (**2.4×** faster); settling only | same |
| Pass-WL charge 0 → 8 V (once) | 251.8 pJ | same |
| Energy vs read-out baseline (with peripherals) | N = 10⁴: **~56–205×**; N = 10⁵: **~80–293×** (P = 16,384) | `04_baselines_and_plots/` |

Scaling outputs from `01_scaling_accuracy/run_scaling_demo.py` land in
`01_scaling_accuracy/results/` (see that folder’s README).

## 4. Key Assumptions & Notes

- **WL parasitics** (`R_drv = 200 Ω`, `C_WL = 5 pF`, 2 ns edges) are engineering estimates,
  not measured silicon values; absolute energies scale with `C_WL`.
- **Peripheral estimates** (bit-line C, SA+counter energy, sensing time) are assumptions
  pending collaborator specs — they dominate energy once included.
- **Device model** is Level-1 MOSFET (no variation, disturb, or temperature); all numbers
  are simulations, not chip measurements. The Pages demo is an uncalibrated mechanism sketch.
- See each folder’s `README.md` for full methodology, SPICE glossary, baselines, and caveats.

## 5. AI-Assisted Exploration (SPICE MCP)

[`AGENTS.md`](AGENTS.md) is written for AI coding assistants (Cursor, Claude Code,
Codex, …): project mechanism, run entry points, misstatement guardrails, and a
recommended walkthrough order. Humans can ignore it and stay with §§1–4.

To let an assistant inspect netlists and run ngspice from chat, install open-source
[`Cognitohazard/ltspice-mcp`](https://github.com/Cognitohazard/ltspice-mcp)
(`pip install ltspice-mcp` or `uv tool install ltspice-mcp`; works with **ngspice**
on Linux/macOS/Windows — no LTspice GUI required; Windows can also use LTspice):

```json
{
  "mcpServers": {
    "spice": {
      "command": "ltspice-mcp",
      "env": {
        "LTSPICE_MCP_SIMULATOR": "ngspice",
        "LTSPICE_MCP_WORKING_DIR": "/path/to/3DNAND-CiM"
      }
    }
  }
}
```

Example prompts: explain a `.net` in `02_ltspice_calibration/` or
`03_energy_latency/`; contrast cold-start vs warm-start WL settling; run a tiny
sweep and summarize the waveforms.

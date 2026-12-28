#!/usr/bin/env bash
# One-command reproduction of the 3D NAND GRNG-CAM simulation results.
#
#   ./run_all.sh           quick mode (default): live checks of every module, well under a few minutes
#   ./run_all.sh --quick   same as above
#   ./run_all.sh --full    full reproduction: all 64,500 calibration reads, full scaling
#                          (4..512 cells, T = 500, every distance) and the full T = 500
#                          cold/warm transient (about 1 hour)
#
# The three simulation modules run in parallel.
# Needs: ngspice and python3 with numpy + matplotlib. LTspice is NOT needed.
set -u
cd "$(dirname "$0")"

MODE="--quick"
if [ "${1:-}" = "--full" ]; then MODE="--full"; fi
if [ "${1:-}" = "--quick" ]; then MODE="--quick"; fi

if ! command -v ngspice >/dev/null 2>&1; then
  echo "ERROR: ngspice is not installed or not on PATH."
  echo "  Ubuntu/Debian: sudo apt-get install ngspice    macOS: brew install ngspice"
  exit 2
fi

# Pick a Python that has numpy and matplotlib.
PY=""
for cand in "${PYTHON:-}" "/workspace/dac27_ltspice/.venv/bin/python3" "python3" "python"; do
  [ -z "$cand" ] && continue
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import numpy, matplotlib" >/dev/null 2>&1; then
    PY="$cand"; break
  fi
done
if [ -z "$PY" ]; then
  if ! command -v python3 >/dev/null 2>&1; then echo "ERROR: python3 not found"; exit 2; fi
  echo "numpy/matplotlib not found; creating a local virtual environment .venv ..."
  python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || {
    echo "ERROR: could not install numpy/matplotlib. Run: pip install -r requirements.txt"; exit 2; }
  PY=".venv/bin/python3"
fi

echo "Using python: $PY"
echo "Using $(ngspice --version 2>&1 | grep -m1 ngspice-)"
echo "Mode: $MODE"
START=$(date +%s)
FAIL=0

run_step() {
  local title="$1"; shift
  echo
  echo "=================================================================="
  echo " $title"
  echo "=================================================================="
  if ! "$@"; then echo "FAILED: $title"; FAIL=1; fi
}

# The three simulation modules are independent, so they run at the same time.
LOGDIR=$(mktemp -d)
step_bg() {
  local name="$1"; shift
  ( if "$@" > "$LOGDIR/$name.log" 2>&1; then echo 0 > "$LOGDIR/$name.rc"; else echo 1 > "$LOGDIR/$name.rc"; fi ) &
}
step_bg m1 "$PY" 01_scaling_accuracy/run_scaling_demo.py $MODE
step_bg m2 "$PY" 02_ltspice_calibration/run_calibration.py $MODE
step_bg m3 "$PY" 03_energy_latency/run_transient.py $MODE
step_bg m4 "$PY" 04_baselines_and_plots/baselines.py
wait

show_step() {
  echo
  echo "=================================================================="
  echo " $2"
  echo "=================================================================="
  cat "$LOGDIR/$1.log"
  if [ "$(cat "$LOGDIR/$1.rc")" != "0" ]; then echo "FAILED: $2"; FAIL=1; fi
}
show_step m1 "[1/4] Cell scaling and Hamming-distance accuracy"
show_step m2 "[2/4] ngspice vs LTspice calibration"
show_step m3 "[3/4] Cold-start vs warm-start energy and latency"
show_step m4 "[4/4] External baselines and CAM reference points"
if [ "$(cat "$LOGDIR/m4.rc")" = "0" ]; then
  run_step "[4/4] Figures" "$PY" 04_baselines_and_plots/make_plots.py
fi
rm -rf "$LOGDIR"

# Check that every expected output exists and is non-empty.
echo
echo "Checking generated outputs ..."
EXPECTED="
01_scaling_accuracy/results/scaling_summary.csv
01_scaling_accuracy/results/ranking_accuracy.csv
01_scaling_accuracy/results/scaling_accuracy.png
01_scaling_accuracy/results/count_vs_h_4cells_2bit.csv
01_scaling_accuracy/results/count_vs_h_256cells_128bit.csv
02_ltspice_calibration/results/calibration_${MODE#--}.csv
02_ltspice_calibration/results/calibration_${MODE#--}.json
03_energy_latency/results/transient_live_${MODE#--}.csv
03_energy_latency/results/cold_vs_warm_T_sweep.csv
03_energy_latency/results/count_vs_h.csv
04_baselines_and_plots/results/comparison_main_table.csv
04_baselines_and_plots/results/latency_table.csv
04_baselines_and_plots/results/peripheral_sensitivity.csv
04_baselines_and_plots/results/cam_reference_points.csv
04_baselines_and_plots/results/summary_T500_warm_start.png
04_baselines_and_plots/results/peripheral_sensitivity.png
"
for f in $EXPECTED; do
  if [ -s "$f" ]; then echo "  OK      $f"; else echo "  MISSING $f"; FAIL=1; fi
done

END=$(date +%s)
echo
if [ $FAIL -eq 0 ]; then
  echo "All steps finished successfully in $((END-START)) s."
else
  echo "Some steps failed (see above)."
fi
exit $FAIL

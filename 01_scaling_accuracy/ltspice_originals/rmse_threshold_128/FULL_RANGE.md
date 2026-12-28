# Full-range LTspice rerun

The earlier LTspice check sampled five distances. The full rerun expands
the check to every integer Hamming distance from 0 through 128. Each
distance is a 256-cell string and has 500 DC operating-point reads. A
read is sensed on if the magnitude of the bit-line current is at least
100 nA. No parameters are refitted to the LTspice results:
`mu = 5.550 V`, `sigma = 0.108070345 V`, and `VBL = 0.7 V`.

Each distance uses one fixed mismatch layout and the same 500 random
word-line voltage vectors. The five original distances use their original
layouts and voltages, but the operating points are solved again. The plotted
model curve is still the mean of 48 held-out layouts with 4 trials each.
The model on the identical LTspice inputs is computed separately as a
per-read numerical check and is not a fourth line in the graph.

The runner retains LTspice netlists, solver logs, RAW files and parsed
batches under `spice_full_range/dc_batches/`. The analysis requires one
finite current per distance and read, with no gaps or duplicated records.
Launcher failures do not count as sensed-off reads. A RAW file recovered
after a launcher timeout is accepted only if the LTspice log shows normal
solver completion and the RAW passes the usual validation.

Run `full_spice.py status` to see completed coverage. Once the run is
complete, `full_spice.py summarize` writes the full-range counts, per-read
comparisons and RMSEs. `report.py --full-range` regenerates the comparison
plot with just the linear target, model curve and LTspice curve.

## Results

All 64,500 reads were accepted: 500 at each of the 129 distances. The
five rerun anchors reproduced all 2,500 original decisions. With identical
masks and word-line draws, the analytical model agreed with LTspice on all
64,500 classifications at 100 nA. This verifies the numerical model
against the same nominal Level-1 circuit, not against measured hardware.

Across the 129 distances, the RMSE of the LTspice counts from the
held-out model mean is 7.22 counts. The RMSEs from the linear target
are 43.17 counts for LTspice and 43.62 counts for the model.

[Three-line comparison](model_vs_ltspice.png) ·
[All 129 counts](spice_full_range/counts.csv) ·
[Summary metrics](spice_full_range/summary.json)

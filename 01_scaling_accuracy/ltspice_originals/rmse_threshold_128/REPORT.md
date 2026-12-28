# Threshold-stopped RMSE search and LTspice check

128 bits / 256 cells; 500 reads per trial; same Level-1 NMOS model and clipped
noise as the prior experiment. The loss compares the ensemble count at all 129
integer distances to 500(1-h/128), without scaling or smoothing the counts.

The 50-count tolerance and ordered search were recorded before running
development data. The search evaluated 21 candidates and stopped
with status: first candidate at or below 50. Frozen mean voltage 5.550000000 V and noise
scale 0.108070345 V. Development RMSE: 43.2294 counts.
Independent 129-point model RMSE: 43.6249 counts (layout-bootstrap
95% interval [43.35371316947436, 43.919495587928104]). The threshold is applied to the 129-point model
objective, not the sparser validation metric. No global optimum is claimed.

| h | Target | Held-out model mean | Model, identical SPICE inputs | LTspice |
|---:|---:|---:|---:|---:|
| 0 | 500 | 500.00 | 500 | 500 |
| 32 | 375 | 452.57 | 440 | 440 |
| 64 | 250 | 222.55 | 231 | 231 |
| 96 | 125 | 82.98 | 97 | 97 |
| 128 | 0 | 23.88 | 26 | 26 |

Five prespecified distances, 500 reads at each. Matched-input count RMSE:
0.0000 counts; held-out model-mean versus SPICE anchor RMSE:
9.2763 counts. The latter comparison includes
layout and read sampling differences. LTspice anchor RMSE to the target:
34.7736 counts. Matched decisions that differ:
0/2500. Model and SPICE use the same
nominal circuit parameters, so this is numerical verification, not a silicon
measurement.

## Voltage-drop calculation

At each cell, set u = Vg - Vt - source. Invert the Level-1 current law at
I_sense = 100 nA to obtain that cell's minimum Vds, including the channel-length
modulation factor (1 + lambda * Vds). Apply the triode or saturation branch as
appropriate and pass source + Vds to the next cell. SL starts at 0 V. If the
required total exceeds 0.7 V, the read fails. If a cell is cut off, the required
voltage is represented by a fail sentinel. This model computes the voltages
required at the threshold current, not the operating-point voltage drops at the
actual LTspice string current.

Example from the fixed validation inputs: h = 64, read 1.
Required total 0.018663 V. The full trace, including the
gate and source voltages for each of the 256 cells, is in voltage_drop_example.csv.

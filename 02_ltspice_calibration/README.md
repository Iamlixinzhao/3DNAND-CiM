# 02 - ngspice vs LTspice calibration

## Question

Can the open-source simulator ngspice replace LTspice for this circuit?

## Method

The original 128-bit / 256-cell full-range LTspice study (`rmse_threshold_128/spice_full_range`)
computed the bit-line current for every Hamming distance h = 0..128 and 500 reads per distance:
129 x 500 = **64,500 DC reads**, at mu = 5.550 V, sigma = 0.108070345 V, V_BL = 0.7 V, 100 nA.

`reference/ltspice_reference_128bit.npz` stores:

* `gates`: the 500 x 128 noisy word-line voltages used in the LTspice decks,
* `masks`: for each h, which bit positions are mismatched (read back from the original netlists),
* `ltspice_A`: the bit-line current LTspice computed for every read and distance.

`run_calibration.py` rebuilds the same circuit, runs each read as a DC operating point in
ngspice, and compares decisions (current >= 100 nA) and current values with `ltspice_A`.
The original LTspice `V=table(...)` sources are replaced by DC sources set with `alter`
before each read, because ngspice does not support `table()`. `reference/calibrate_original.py`
is the script used for the December 2026 verification.

## Run

```bash
python3 run_calibration.py --quick   # live: 50 reads x 9 distances (450 reads), plus the stored full result
python3 run_calibration.py --full    # live: all 500 reads x 129 distances (64,500 reads)
```

## Verified result

| Quantity | Value |
|---|---|
| Reads compared | 64,500 |
| Decision differences vs LTspice | **0** |
| Median relative current difference | 6.5e-7 |
| Largest absolute current difference | 4.8 nA (threshold 100 nA) |

Stored in `reference/calibration_summary_verified.json`. Outputs of a run go to `results/`.

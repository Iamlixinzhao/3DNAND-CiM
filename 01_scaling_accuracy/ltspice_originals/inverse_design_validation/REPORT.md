# Prospective validation of the inverse-designed operating point

## Frozen design and scope

The previous derivation numerically solved p32 ≈ 0.95 and p96 ≈ 0.05 on one
specified design layout. Freeze Vread,low = 5.457611219479 V and sigma scale =
0.058918584534 V BEFORE generating fresh validation noise or solving LTspice.
The point is not a global optimum. h64 and all other unselected distances
are out-of-target checks; two independently randomized mismatch layouts
were generated without refitting. The h32/h96 target values are design
conditions, not independent evidence of parameter optimality.

The models are the same assumed Level-1 NMOS: KP=200 uA/V², W/L=10,
beta=0.002 A/V², VT,H=5.312 V, VT,L=-2.369 V, lambda=0.02/V, local bodies
tied to sources, high WL=8 V, BL=0.7 V, Isense=100 nA. No measured I-V
calibration, subthreshold, body effect, parasitic or sense-amplifier noise
is added. This experiment tests mathematical consistency with that circuit,
NOT the physical accuracy of an actual 3D NAND device or retrieval recall.

## Three separated validation questions

1. **Per-input deterministic prediction:** feed the same actual saved WL
   voltages into the independent minimum-drop/source-propagation model.
   Compare each final current and threshold decision to LTspice. Every
   match and mismatch cell is retained. No independent on-probability
   product or lumped background resistor is substituted.
2. **Distribution prediction:** independently propagate probability mass
   through match/mismatch kernels using the known noise distribution.
   Predict p, and compare n*p to the realized LTspice count. Theory is
   generated without reading any RAW or fitting any device/count parameter.
   A probability predicts an expectation, not the exact count of one sample.
3. **Position holdout:** repeat at frozen parameters on two new fixed random
   layouts, at nine distances. Positions stay fixed across reads. This
   checks limited transfer across layouts, not all possible placements.

## Sampling and accepted LTspice data

- 128 logical bits / 256 physical series cells per string.
- Design layout: nine distances h=0,16,...,128, each with 64 reads.
- Extend only h=32,64,96 to **500 actual reads each**, using indices 64...499;
  do not count the first64 twice. These are NOT 500 full-curve reads.
- Two held-out layouts: nine distances each, **32 actual reads** per distance.
- Total accepted circuit decisions: 2460.
- All reads use new IID WL vectors; candidates share the same vector on a
  given read. The seed, all positions, inputs and net hashes are frozen in
  protocol.json before simulation. Current/decision comparisons across h
  or layouts are correlated and are not IID Bernoulli error-rate trials.
- DC continuation indexes explicit WL tables at integer indices. This
  solves static operating points; no claimed read latency or dynamic
  settling behavior is inferred. LTspice jobs are run sequentially.
- Complete RAW row counts, integer indices, BL/high biases, finite currents
  and WL agreement (<1 uV) are required. Failed/incomplete files are not
  counted. Model code and input/netlist hashes are checked.
- Some operating points require LTspice's standard Gmin stepping after
  direct Newton iteration fails. Complete RAW solutions are checked rather
  than treating those fallback messages as failed measurements. No physical
  shunt resistor or extra device was added to obtain convergence.
- Noise is clip(sum12_uniform-6,-2,2), not an unbounded exact Gaussian;
  its actual standard deviation is approximately 0.963294 times the scale.

## Results

### A. Same-input current and sense decision

- Decision disagreements: **0 / 2460**.
- Maximum absolute current difference: **0.004667 nA**.
- Maximum relative current difference for reference currents >=1 nA:
  **0.000959%**.
- All comparisons, including near-zero currents, remain in
  per_read_comparison.csv. Relative near-zero errors are not summarized.

### B. Fresh 500-read check at the design targets and unselected h64

| h | Predicted expected /500 | LTspice observed /500 | Same-input model /500 | Exact pointwise 95% interval for p |
|---:|---:|---:|---:|---:|
| 32 | 475.24 | 485 | 485 | 0.9510–0.9831 |
| 64 | 183.52 | 206 | 206 | 0.3685–0.4566 |
| 96 | 24.78 | 28 | 28 | 0.0375–0.0799 |

### C. Distribution and numerical convergence

- 25 / 27 predicted probabilities fall
  inside pointwise exact 95% binomial intervals from each actual count.
  This is NOT a claim of 95% model accuracy or simultaneous coverage.
- Maximum probability change under source-grid/noise-quadrature refinement
  (100 uV/128 nodes to 50 uV/256 nodes):
  0.3421 expected reads per500.
- Maximum empirical-probability residual across differing sample budgets:
  0.080824.
- Two retained pointwise interval outliers are shown below; the model was
  NOT retuned and the original 500-read results were not replaced.

| Layout | h | Predicted p | Observed p | Exact pointwise 95% interval | Two-sided p-value |
|---:|---:|---:|---:|---:|---:|
| 0 | 32 | 0.950476 | 0.970000 | 0.951002–0.983114 | 0.0490 |
| 0 | 64 | 0.367046 | 0.412000 | 0.368490–0.456557 | 0.0411 |

- Exact two-sided binomial checks with Holm multiplicity adjustment across
  the 27 points reject 0 points at familywise level 0.05
  (smallest adjusted p = 1). Holm adjustment
  does not require independence between candidates. Not rejecting a null
  is not proof of equality, especially with the 32/64-read secondary samples.
- mathematical_mc_diagnostic.csv is a separate 10,000-input mathematical
  Monte Carlo check of the probability integration for each layout. It is
  explicitly NOT extra LTspice simulations or measurements.
- 27/27 numerical-integration predictions are inside the independent
  mathematical Monte Carlo's pointwise exact 95% intervals. On the design
  layout, the independent empirical probabilities at h32, h64 and h96 are
  0.9509, 0.3632 and 0.0497, respectively. This supports the noise integration,
  but does not erase the two original LTspice sample-count discrepancies.

### D. Why propagation rather than multiplying isolated-cell probabilities

The minimum applied low-WL voltage under the actual clipped noise is
V0 - 2*sigma = 5.339774050 V. Its source-grounded HVT overdrive is
27.774 mV, already larger than the approximately 10 mV
needed to support 100 nA. Each isolated source-grounded cell therefore passes
the current test for every possible applied voltage in this experiment.
An isolated-cell product would incorrectly predict p=1 for every h. The full
series model instead predicts the observed falling count curve because each
cell's required Vds raises the next cell's source and reduces its overdrive.
This comparison diagnoses the independence/source-ground approximation;
it is not a separate fitted baseline or claim about arbitrary physical NAND.

## Interpretation and limits

Agreement of same-input currents supports the single-cell inverse and physical
series propagation. The probability/count comparisons support the noise
integration overall, but h32/h64 lie just outside their individual 95%
intervals. A nonzero expected-count residual can reflect finite-sample
variation and is distinct from same-input current-model disagreement;
the interval outliers are not automatically dismissed as noise. Independent
read-sequence replication would strengthen this statistical assessment. Position checks
do not establish uniform guarantees, and unchanged parameters do not establish
that the model is accurate for calibrated silicon, all device models, other
noise correlations, readout nonidealities or transient operation.

The two-target inverse design does not imply all Hamming distances are equally
resolvable: both saturated low-h and rare-event high-h regions remain. The
next design objective must be finite-read ranking accuracy, not visual curve
smoothness. No joint shared-WL ranking model is validated by marginal p alone.

## Reproduction

The frozen protocol and theory are created before LTspice. Preserve protocol,
inputs, RAWs/logs, status files, CSVs and scripts as a reproducible package.

    python analytical_model/inverse_design_validation/validate.py theory
    python analytical_model/inverse_design_validation/validate.py spice
    MPLCONFIGDIR=/private/tmp/dac27_mpl python analytical_model/inverse_design_validation/validate.py analyze

An initial prepare stage is only for a new empty output folder; it deliberately
refuses to overwrite the existing prospective protocol. No GUI is required.

# A transistor-derived model for the read-voltage / noise-scale window

This note derives a reduced analytical model of the **existing Level-1
two-cell-per-bit equivalent circuit**. It predicts the mean sensed-on count
and a candidate operating window without fitting retrieval counts. Its
scope is the assumed circuit; a calibrated 3D NAND device model would require
the measured string I–V and peripheral sensing behavior.

## 1. Variables and assumptions

Let N be the logical bit count, 2N the physical cell count, and h the number
of mismatched bits. Each match presents an HVT cell at the high WL voltage
and an LVT cell at the low WL voltage. Each mismatch instead presents one
near-threshold HVT cell at the low WL voltage; its complementary LVT cell is
strongly conducting at the high WL voltage.

Use V0 for the nominal low-read voltage, VH for the high-read/pass voltage,
VT,H and VT,L for the two threshold parameters, beta=KP(W/L), and Is for the
current sensing threshold. The parameters here are

\[
\beta=0.002\ \mathrm{A/V^2},\quad I_s=100\ \mathrm{nA},\quad
V_{T,H}=5.312\ \mathrm V,\quad V_{T,L}=-2.369\ \mathrm V,
\]
\[
V_H=8\ \mathrm V,\qquad V_{BL}=0.7\ \mathrm V.
\]

The leading derivation neglects body effect (the implemented model ties each
body to its source), subthreshold current, and channel-length modulation.
The reference circuit has lambda=0.02/V; the latter is a small correction
at the available 0.7 V string bias. Strongly conducting cells are approximated
by small-VDS resistances. These are explicit approximations, not fitted
adjustments.

The starting MOS equations are the usual gradual-channel square-law
expressions; see [MIT 6.012, Lecture 11](https://ocw.mit.edu/courses/6-012-microelectronic-devices-and-circuits-fall-2009/33eea31f564b67fc47cd9c2796500669_MIT6_012F09_lec11.pdf).
The [Analog Devices LTspice reference](https://github.com/analogdevicesinc/ltspice-reference/blob/main/llms-full.txt)
identifies Level 1 as the Shichman–Hodges model and describes VTO, KP, and
LAMBDA. The following stack and probability derivations are specific to this
study's assumptions.

## 2. From one MOS transistor to a string-current constraint

For source potential s, gate voltage G, and drain-source voltage d, define
u=G−VT−s. In triode,

\[
I=\beta\left(ud-\frac{d^2}{2}\right),\qquad 0\le d\le u.
\tag{1}
\]

In ideal saturation, I=beta u²/2. Therefore the minimum local overdrive
capable of carrying Is is

\[
\eta\equiv\sqrt{\frac{2I_s}{\beta}}=10\ \mathrm{mV}.
\tag{2}
\]

Consider h identical near-threshold HVT cells with the same gate voltage V0,
and initially neglect all other voltage drops. Write a=V0−VT,H and let
v0,...,vh be successive channel nodes. Equation (1) can be rewritten as

\[
\frac{I}{\beta}
=\frac{(a-v_{j-1})^2-(a-v_j)^2}{2}.
\tag{3}
\]

The differences telescope across the triode portions of the stack. In its
equivalent saturation regime the stack behaves, to this approximation, like
a channel with h times the length:

\[
I_{\mathrm{stack,sat}}\simeq
\frac{\beta}{2h}(V_0-V_{T,H})^2.
\tag{4}
\]

This does not assert that every cell is individually saturated. The internal
source potentials are what produce the 1/h current dependence. The available
BL voltage must be sufficient to reach the stack's pinch-off condition; it
is sufficient in the present near-threshold operating range.

Setting Istack=Is gives the first useful closed-form design rule:

\[
\boxed{V_c(h)\simeq V_{T,H}+\sqrt{\frac{2hI_s}{\beta}}.}
\tag{5}
\]

Thus the required overdrive increases approximately as sqrt(h), with an
explicit dependence on the sensing threshold and transistor strength.

## 3. First-order correction for the other cells

There are N−h HVT cells at VH, N−h LVT cells at V0, and h LVT cells at VH.
At small VDS, their total first-order resistance is

\[
R_{\mathrm{bg}}(N,h,V_0)\simeq
\frac{N-h}{\beta(V_H-V_{T,H})}
+\frac{N-h}{\beta(V_0-V_{T,L})}
+\frac{h}{\beta(V_H-V_{T,L})}.
\tag{6}
\]

Lumping this resistance before the mismatch stack adds a source offset
sbg=Is Rbg and gives the implicit, easily iterated formula

\[
\boxed{V_c(N,h)\simeq V_{T,H}+I_sR_{\mathrm{bg}}(N,h,V_c)
+\sqrt{\frac{2hI_s}{\beta}}.}
\tag{7}
\]

The lumped resistance ignores the exact pass-cell positions and their
source-dependent overdrives. It is intentionally a leading approximation.

For N=128, the unfitted predictions are:

| h | Equation (7) | Saved circuit sweep, 1 mV voltage grid |
| --- | ---: | ---: |
| 32 | 5.37113 V | about 5.371 V |
| 64 | 5.39391 V | about 5.394 V |
| 96 | 5.41124 V | about 5.411 V |
| 128 | 5.42575 V | about 5.426 V |

Across the saved 32-bit and 128-bit no-noise sweeps, mean absolute prediction
errors were 0.152 mV and 0.338 mV respectively; maximum absolute errors were
0.533 mV and 0.756 mV. The reference voltage-grid resolution limits how these
numbers should be interpreted. See [DC comparison](dc_model_validation.png)
and [data](dc_prediction.csv).

## 4. Random WL voltages require a source-potential recurrence

Let each noisy low-read WL be

\[
G_j=V_0+\sigma Z_j,
\tag{8}
\]

with independent Zj across WLs and read trials. Candidate strings share the
same WL vector on a read. For a prescribed Is and current source potential
s, use

\[
u(s,z)=V_0+\sigma z-V_{T,H}-s.
\]

If u<eta, an ideal square-law transistor cannot carry Is. Otherwise its
minimum required drain-source voltage follows directly from (1):

\[
d(u)=u-\sqrt{u^2-\eta^2}
=\frac{\eta^2}{u+\sqrt{u^2-\eta^2}}.
\tag{9}
\]

The minimum next node is therefore T(s,z)=s+d(u(s,z)). Define Qj(s) as the
probability that j additional noisy HVT cells can carry Is when starting at
source potential s. With Q0(s)=1 on 0<=s<=VBL and zero outside,

\[
\boxed{
Q_j(s)=\int \mathbf 1\{u(s,z)\ge\eta\}
Q_{j-1}\!\left(T(s,z)\right)\,dF_Z(z).
}
\tag{10}
\]

The whole-string probability is approximated by

\[
\boxed{p_h(V_0,\sigma)\simeq
Q_h\!\left(I_sR_{\mathrm{bg}}(N,h,V_0)\right).}
\tag{11}
\]

This is a one-dimensional integral recurrence that can be evaluated by
quadrature, without Monte Carlo or SPICE. It keeps source-voltage accumulation
inside the probability calculation. It is not the independent-cell formula
p_cell^h, and it can predict a changing source potential even when each cell
has a positive gate-to-threshold voltage.

For T independent reads of a fixed candidate,

\[
\mathbb E[C_h]=T p_h,\qquad
\operatorname{Var}(C_h)=Tp_h(1-p_h).
\tag{12}
\]

Two candidates have correlated counts under shared-WL noise; equation (12)
is a marginal count formula, not an independent-count ranking model. Exact
mismatch locations and their overlap are deliberately omitted in the reduced
mean-curve model.

### Match the distribution to the actual voltage generator

The saved experiments use

\[
Z=\operatorname{clip}\!\left(\sum_{k=1}^{12}U_k-6,-2,2\right),
\quad U_k\sim\operatorname{Uniform}(0,1).
\tag{13}
\]

This has probability masses at the clipping endpoints and an RMS of about
0.9633. The input sigma is therefore a voltage scale; the actual perturbation
standard deviation is approximately 0.9633 sigma. It must not be silently
replaced by an unbounded normal distribution. Equation (10) also accepts a
Gaussian CDF, but its SPICE validation must then use that same Gaussian law.

## 5. Read-voltage / sigma selection

For bounded |Z|<=c, a simple necessary transition-window condition is

\[
V_c(h_{\max})-c\sigma<V_0<V_c(h_{\min})+c\sigma,
\tag{14}
\]

so a nonempty window requires

\[
\boxed{\sigma>
\frac{V_c(h_{\max})-V_c(h_{\min})}{2c}.}
\tag{15}
\]

This bound only rules out support-limited all-off/all-on conditions. It does
not guarantee enough on-counts in 500 reads. For the current c=2 and an
illustrative h=32...96 target band, equation (15) gives sigma>10.0 mV, a very
loose lower bound.

For a quantitative window, first declare a useful distance band and count
range. For example, set N=128, hmin=32, hmax=96, T=500 and require mean counts
between 25 and 475. Then pmin=0.05 and pmax=0.95. Define

\[
V_{\mathrm{lo}}(\sigma)=\inf\{V:p_{96}(V,\sigma)\ge0.05\},
\]
\[
V_{\mathrm{hi}}(\sigma)=\sup\{V:p_{32}(V,\sigma)\le0.95\}.
\tag{16}
\]

The predicted admissible voltage interval is

\[
\boxed{V_{\mathrm{lo}}(\sigma)\le V_0\le
V_{\mathrm{hi}}(\sigma),\quad V_{\mathrm{lo}}\le V_{\mathrm{hi}}.}
\tag{17}
\]

Equations (10) and (16) make this a small deterministic parameter-selection
calculation rather than a large SPICE sweep. The declared h band is an
example; it should eventually come from the task's embedding-distance
distribution.

| sigma scale | Predicted low-read interval | Interpretation |
| --- | --- | --- |
| 0.050 V | empty | Cannot satisfy both count constraints |
| 0.060 V | about 5.4598–5.4602 V | Only 0.4 mV wide; below a useful model-error margin |
| 0.075 V | about 5.4831–5.4884 V | A candidate interval for validation |
| 0.100 V | about 5.5260–5.5365 V | A wider candidate interval |
| 0.125 V | about 5.5711–5.5852 V | Requires a larger voltage-noise support |

See [window plot](predicted_design_window.png) and
[numerical window data](predicted_design_window.csv). Device voltage limits
and peripheral generation limits are additional constraints; the mathematical
count window alone does not supply those limits.

## 6. Validation against existing curves

No count-curve parameters were fitted. Equations (6), (9), and (10) use the
existing device values, the known noise law, and deterministic numerical
quadrature. For the three held-out 128-bit circuit curves:

| V0 / sigma | Mean absolute error, counts/500 | RMSE, counts/500 |
| --- | ---: | ---: |
| 5.445 / 0.050 V | 5.84 | 8.88 |
| 5.465 / 0.060 V | 6.33 | 9.06 |
| 5.485 / 0.075 V | 8.45 | 11.45 |

See [probability comparison](probability_model_validation.png),
[all predicted counts](probability_prediction.csv), and
[metrics](prediction_metrics.csv). The saved circuit means contain finite
Monte Carlo and mismatch-position variation. The analytical model omits the
small channel-length-modulation and distributed-background corrections, so a
small systematic count offset remains.

Halving the source-grid spacing from 100 to 50 microvolts and increasing
quadrature from 48 to 80 interior points changed the predicted curve by at
most 0.36 counts per 500 at 5.485/0.075 V. Thus the displayed discrepancy is
larger than the numerical integration error; see
[convergence check](quadrature_convergence.json).

## 7. Prospective validation and appropriate claim

The next validation point is chosen *from equation (17)*: V0=5.531 V,
sigma=0.100 V, the rounded midpoint of the predicted window. This point was
not present in the saved pilot. A separate LTspice netlist uses 128 bits /
256 cells, h=0,16,...,128, 200 randomized reads, and a new mismatch layout.
The model is not refitted after that comparison.

That prospective run completed with 200/200 valid operating points. All
1,800 fast-solver sensing decisions agreed with LTspice when given the same
saved WL voltages. The nine analytical probabilities lay inside the respective
pointwise 95% Wilson intervals of the LTspice counts. These intervals are
pointwise finite-sample checks, not a simultaneous goodness-of-fit guarantee.

| h | LTspice on-count / 200 | Analytical expected on-count / 200 |
| --- | ---: | ---: |
| 0 | 200 | 200.00 |
| 16 | 195 | 191.51 |
| 32 | 146 | 142.67 |
| 48 | 94 | 94.15 |
| 64 | 57 | 58.74 |
| 80 | 29 | 34.37 |
| 96 | 12 | 18.70 |
| 112 | 10 | 9.36 |
| 128 | 1 | 4.28 |

See the [prospective LTspice figure](prospective_ltspice_validation.png),
[comparison data](prospective_ltspice_comparison.csv), and
[run summary](prospective_ltspice_summary.json). No parameter was fitted to
these counts. This is stronger evidence of predictive utility than evaluating
only bias settings that were selected from the original circuit sweep.

The mathematical contribution is a physically motivated parameter-selection
model for the sensing task. The square-law transistor relation and basic
series-stack scaling are established circuit theory. The probability
recurrence, design constraints, finite-read utility, and their validation
should be presented with their assumptions and measured/model error. Agreement
with LTspice supports the assumed equivalent circuit; device calibration and
application-level ranking quality remain separate questions.

## Files and reproduction

`stack_model.py` contains the transistor-derived model. `run_validation.py`
checks the saved DC and count curves; `design_window.py` computes the interval;
`validate_new_point_ltspice.py` performs the prospective circuit check.

```text
python analytical_model/run_validation.py
python analytical_model/design_window.py
python analytical_model/validate_new_point_ltspice.py
```

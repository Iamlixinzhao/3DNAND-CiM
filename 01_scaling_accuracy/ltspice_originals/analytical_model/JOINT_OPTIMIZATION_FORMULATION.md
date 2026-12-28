# Joint selection of sensing current, low-read voltage, and WL noise scale

The earlier count-window model predicts whether counts saturate. The present
objective is stronger: choose parameters that maximize the probability of
correct Hamming-distance ordering after a finite number of reads.

## 1. A concrete default objective

Let N=Ncells/2, T=500, theta=(Is,V0,sigma). For a candidate with mismatch set
M, define its binary sensing output on read t as

\[
Y_{M,t}(\theta)=\mathbf 1\{I_{BL}(M;V_0+\sigma\mathbf Z_t,V_H)
\ge I_s\},\qquad C_M=\sum_{t=1}^T Y_{M,t}.
\tag{1}
\]

IBL comes from the transistor/string model. All candidates receive the same
WL-noise vector on each read. For mismatch sets M and M' with |M|=h and
|M'|=h+1, define

\[
A_T(M,M';\theta)=\Pr(C_M>C_{M'})
+\tfrac12\Pr(C_M=C_{M'}).
\tag{2}
\]

The tie term represents random tie-breaking; a completely uninformative
all-500 or all-zero pair scores 0.5. It must not be counted as a successful
distance distinction.

For the hardware-characterization assumption used in the current experiment,
draw each mismatch set uniformly at its specified cardinality, independently
of the other candidate's mismatch positions. A natural joint-design problem is

\[
\boxed{
\theta^*(N)=\operatorname*{arg\,max}_{\theta\in\Omega}
\sum_{h=0}^{N-1}w_h\,
\mathbb E_{M,M'\mid h,h+1}[A_T(M,M';\theta)],
\qquad w_h=\frac1N.
}
\tag{3}
\]

This is a precise interpretation of "distinguish as many Hamming distances as
possible" in average adjacent-distance ranking accuracy. Other task priorities
can change wh, but the chosen weights must be declared before optimization.
For retrieval, they can eventually reflect the distances of candidates near
the top-K cutoff. A target resolution h versus h+4 instead of h versus h+1
defines a different optimization problem and can give a different optimum.

If coverage above a required accuracy alpha is the intended metric, replace
the weighted accuracy in (3) by

\[
\sum_h w_h\mathbf 1\{\mathbb E_{M,M'}A_T(M,M';\theta)\ge\alpha\}.
\tag{4}
\]

Equation (4) is a coverage criterion; it is not equivalent to (3). The current
24-layout sample is small for confidently estimating a high-alpha coverage.

## 2. Finite-read probability and shared-WL correlation

Condition on a fixed candidate pair and let

\[
a=\Pr(Y_M=1,Y_{M'}=0),\qquad
b=\Pr(Y_M=0,Y_{M'}=1),\qquad c=1-a-b.
\tag{5}
\]

One read contributes D=YM−YM' in {−1,0,+1}, with probabilities b,c,a. Across
independent reads, the exact probability distribution of the count difference
is given by the coefficients of

\[
G(z)=(az+c+bz^{-1})^T.
\]

Thus

\[
A_T=\sum_{d=1}^{T}[z^d]G(z)+\tfrac12[z^0]G(z).
\tag{6}
\]

This is a finite multinomial probability calculation. The standard
[multinomial probability mass function](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.multinomial.html)
provides an equivalent explicit finite sum. No Gaussian approximation is
needed near saturated or rare-event count regions.

For interpretation, write delta=a−b and v=a+b−(a−b)^2. Then the mean and
variance of CM−CM' are T*delta and T*v. Away from saturation, a useful normal
approximation is

\[
A_T\approx\Phi\!\left(\frac{\sqrt T(a-b)}
{\sqrt{a+b-(a-b)^2}}\right).
\tag{7}
\]

This expresses the desired separation divided by read-to-read uncertainty.
It explains why maximizing the slope or the non-saturated count range alone
does not necessarily maximize ordering accuracy.

Let pM=Pr(YM=1), pM'=Pr(YM'=1), and p11=Pr(YM=YM'=1). Then
a=pM−p11 and b=pM'−p11. The joint term p11 is required because of shared-WL
noise. Treating the two count distributions as independent is generally
incorrect. Each individual count is marginally binomial for independent reads
of a fixed string; its mean/variance follow the standard
[binomial formulas](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366i.htm),
but this does not imply independence between strings.

The earlier one-dimensional source-potential recurrence predicts marginal
mean curves p_h. It is useful for initial search bounds. A joint analytical
ranking model must propagate both source potentials under the same Z, or use
the full pair of transistor strings to estimate a and b. Averaging p_h over
positions before computing (7) can conceal position-dependent inversions;
the position expectation in (3) should remain outside the pairwise accuracy.

## 3. What the existing three settings actually show

Using all saved h=0...128 counts, each trial supplies 128 adjacent comparisons.
The table reports the mean across 24 independently randomized layouts, with
random tie-breaking as in (2). It does not use only the appearance of the
mean curves.

| V0 / sigma, Is=100 nA | h versus h+1, uniform base h | h versus h+4, uniform base h |
| --- | ---: | ---: |
| 5.445 / 0.050 V | 66.29% | 84.57% |
| 5.465 / 0.060 V | 67.33% | 86.82% |
| 5.485 / 0.075 V | 65.59% | 91.53% |

The green setting has the largest point estimate under the default adjacent
objective, but is not a global optimum. The paired layout-bootstrap 95%
interval for green minus blue is approximately −0.15 to +2.21 percentage
points; this sample does not establish a clear advantage over blue. The
orange setting is better for the coarser h-versus-h+4 criterion. These results
demonstrate why "optimal" requires a declared resolution and weighting.

## 4. Cell count alone cannot identify a unique optimal sensing current

With beta fixed, define the voltage scale and normalized search parameters

\[
\eta=\sqrt{2I_s/\beta},\qquad
x=(V_0-V_{T,H})/\eta,\qquad y=\sigma/\eta.
\tag{8}
\]

Ignoring the small background-pass correction and assuming enough BL headroom,
the source-potential recurrence in units of eta depends on x,y,N, and the noise
law. It is invariant under

\[
\boxed{I_s\mapsto k^2I_s,\quad
V_0-V_{T,H}\mapsto k(V_0-V_{T,H}),\quad
\sigma\mapsto k\sigma.}
\tag{9}
\]

The idealized model therefore has approximately equivalent parameter families.
For example, the leading mismatch-stack model maps 100 nA / 5.465 V / 0.060 V
to 400 nA / 5.618 V / 0.120 V. Distributed pass drops, finite BL headroom,
channel-length modulation, and real sensing behavior break exact equivalence;
equation (9) is not a measured-hardware claim.

A physically meaningful optimum for Is needs a feasible sensing-current range
or a sensing-noise/integration-time model. The current ideal comparator has
no explicit readout noise floor, so an unconstrained numerical Is optimum can
be arbitrary or driven by the search boundary.

For the current clipped WL perturbation, an example feasible set is

\[
\Omega=\{\theta:I_{\min}\le I_s\le I_{\max},\quad
0\le\sigma\le\sigma_{\max},\quad
V_{\min}\le V_0-2\sigma,\quad V_0+2\sigma\le V_{\max}\}.
\tag{10}
\]

The numerical bounds must be supplied by the permitted sensing circuit and
WL generator, rather than inferred from the number of cells. N, T, device
parameters, the noise law, the desired resolution, and Omega together define
the joint optimum in (3).

## 5. Recommended mathematical design flow

For the present characterization, declare N=128, T=500, adjacent h/h+1,
uniform base-h weights, independent random mismatch positions, and shared-WL
noise. Keep the transistor-derived critical-voltage and probability models to
bound the search. Evaluate the finite-read pairwise objective (3) for candidate
triplets and validate selected parameters on fresh positions/noise. Once a
permitted sensing-current range is known, Is belongs in the same search.

The existing three settings were compared only at Is=100 nA. No three-variable
global optimization has been performed or established by this note.

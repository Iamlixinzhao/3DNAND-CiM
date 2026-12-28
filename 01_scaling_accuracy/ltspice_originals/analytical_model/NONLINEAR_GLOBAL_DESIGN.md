# Nonlinear selection of one global low-read voltage and WL-noise scale

## Scope and what is (not) being claimed

This is a design formulation derived from the project's assumed Level-1 MOS
equivalent circuit, not a first-principles semiconductor calculation and not a
calibrated silicon model. It replaces the failed local Gaussian linearization.
N is the number of logical bits; there are 2N physical cells. Is, VBL, VH,
beta, thresholds, and lambda must be specified before selecting V0 and sigma.
All candidates and all unknown Hamming distances use the same selected pair.

The one-dimensional probability recurrence previously tested against count
curves neglects lambda and lumps pass resistance. The complete bit-pair
recurrence below instead retains both physical cells, their actual order,
and optionally lambda. Its full 128-bit numerical implementation and accuracy
have NOT been established by this derivation alone.

## 1. Fixed-current inverse of one transistor

For source voltage s, gate G, threshold VT, and d=VDS, define u=G-VT-s.
The assumed current law for d>=0 is

\[
I(u,d)=\begin{cases}
0,&u\le0,\\
\beta(ud-d^2/2)(1+\lambda d),&u>0,\ 0\le d\le u,\\
\beta u^2(1+\lambda d)/2,&u>0,\ d\ge u.
\end{cases}
\tag{1}
\]

The square-law linear/saturation branches follow the usual gradual-channel
compact-model approximation; see [MIT 6.012 Lecture 11](https://ocw.mit.edu/courses/6-012-microelectronic-devices-and-circuits-fall-2009/33eea31f564b67fc47cd9c2796500669_MIT6_012F09_lec11.pdf).
The use of these branches with the stated lambda correction matches the
project's assumed circuit law. It is not a claim that real 3D NAND has this law.

Define the minimum voltage required to pass the comparator current Is:

\[
D_{I_s}(u)=\inf\{d\ge0:I(u,d)\ge I_s\}.
\tag{2}
\]

An empty set gives D=+infinity (a failed state). With lambda=0, let
eta=sqrt(2Is/beta). Then

\[
\boxed{D_{I_s}(u)=\begin{cases}
u-\sqrt{u^2-\eta^2},&u\ge\eta,\\
+\infty,&u<\eta.
\end{cases}}
\tag{3}
\]

This is the minimum required drain voltage, not a claim that every actual
cell is always in triode. A saturated cell can have a larger actual d.
The failure branch must not be evaluated by squaring a negative overdrive.

For lambda>0, define Iedge=beta*u^2*(1+lambda*u)/2. For u>0:
- Is<=Iedge: solve beta*(u*d-d^2/2)*(1+lambda*d)=Is on [0,u].
- Is>Iedge: D=(2Is/(beta*u^2)-1)/lambda, which is greater than u.
- u<=0: D=+infinity.

The triode inversion is a monotone cubic-root problem. The second branch
includes the possibility that channel-length modulation permits Is in
saturation; the lambda=0 condition u>=eta is not exact when lambda>0.

## 2. A source-potential transition

For threshold type tau in {L,H}, set

\[
\mathcal F_\tau(s,G)=s+D_{I_s}(G-V_{T,\tau}-s).
\tag{4}
\]

Starting at SL=0, propagate this transition through the physical cells from
SL toward BL. A result exceeding VBL, or infinity, is a failed state.
For the monotone, forward-conducting assumed model, a complete string can
supply at least Is precisely when its minimum required BL voltage is <=VBL.
The comparison is always a current-sensing feasibility test, not a gate-vs-VT
Boolean shortcut. The no-body-effect and no-extra-leakage assumptions matter.

The inverse-minimum construction also handles ideal saturation at lambda=0:
excess available BL voltage need not increase current if a device saturates.

## 3. Keep both cells of each bit

Every noisy low WL has G(z)=V0+sigma*z. VH is fixed. In the existing physical
ordering, the low-WL cell is encountered first when walking from SL to BL.
Define

\[
\boxed{\begin{aligned}
\mathcal M(s,z)&=\mathcal F_H(\mathcal F_L(s,G(z)),V_H),\\
\mathcal X(s,z)&=\mathcal F_L(\mathcal F_H(s,G(z)),V_H).
\end{aligned}}
\tag{5}
\]

M is a matched bit (low-WL LVT, high-WL HVT); X is a mismatched bit
(low-WL HVT, high-WL LVT). Thus pass-cell voltage drops are retained at their
physical locations. No Rbg source lump is needed in this full formulation.

## 4. Average over unknown mismatch positions, not over read voltages

Let Q[n,h](s) be the probability that n remaining bits containing h mismatches
can pass Is, starting from source s. Conditional on h, mismatch positions are
uniform among all subsets of size h (the project's characterization model).
No data-dependent h is supplied during retrieval.

The terminal condition is

\[
Q_{0,0}(s)=\mathbf1\{0\le s\le V_{BL}\}.
\tag{6}
\]

Q is zero for invalid counts h<0 or h>n, and for failed source states. Then

\[
\boxed{
Q_{n,h}(s)=\frac{n-h}{n}\int Q_{n-1,h}(\mathcal M(s,z))\,dF_Z(z)
+\frac{h}{n}\int Q_{n-1,h-1}(\mathcal X(s,z))\,dF_Z(z).
}
\tag{7}
\]

Zero-weight terms at h=0 or h=n are omitted. In particular, 0*infinity is
never numerically evaluated. The conditional h/n choice correctly averages
uniform mismatch subsets without assuming nested positions.

For every h, one candidate operating pair gives

\[
\boxed{\bar p_h(V_0,\sigma)=Q_{N,h}(0;V_0,\sigma),\quad
\mathbb E[C_h]=T\bar p_h.}
\tag{8}
\]

The position-averaged bar is important: positions are fixed across repeated
reads of a physical candidate. Its conditional count is binomial for IID reads,
but the mixture over random positions generally is NOT binomial(T,bar p_h).
Shared-WL noise also couples different candidates. Equation (8) predicts
marginal mean counts, not finite-read ranking probabilities by itself.

For actual data with nonuniform bit statistics or fixed programmed positions,
replace the h/n position mixture by the actual fixed sequence of M/X operators
and average over the relevant candidate population afterward.

FZ must be the implemented law. The current generator uses
clip(sum of 12 independent uniforms - 6, -2, 2), with atoms at the endpoints.
Integrate against dFZ, including the atoms; do not silently substitute an
unbounded Gaussian density or confuse sigma scale with the resulting RMS.

## 5. Solve for one global pair

To continue the previous declared curve-design objective, take
r_h=1-h/(N+1), h=1,...,N, and choose uniform weights w_h=1/N. Then

\[
\boxed{
(V_0^*,\sigma^*)\in\operatorname*{argmin}_{(V_0,\sigma)\in\Omega}
\sum_{h=1}^{N}w_h[Q_{N,h}(0;V_0,\sigma)-r_h]^2.
}
\tag{9}
\]

h=0 is evaluated separately and can be imposed as a high-match-current
constraint. A count-domain objective multiplies (9) by T^2 and has the same
minimizers. The objective seeks the declared mean-curve shape; it is NOT an
optimization of recall or finite-read ranking. A linear target need not be
physically attainable by any single setting. Alternative objectives must be
declared before optimization, not chosen afterward for a favorable plot.

An example feasible set for the current clipped support is

\[
\Omega=\{(V_0,\sigma):0\le\sigma\le\sigma_{max},\quad
V_{min}\le V_0-2\sigma,\quad V_0+2\sigma\le V_{max}\}.
\tag{10}
\]

These are engineering constraints to be supplied, not inferred from N.
Numerical source-grid quadrature plus bounded 2-D optimization solves (9).
Check grid/quadrature convergence, then validate selected parameters on new
positions and noise using the full circuit. There is no elementary closed-form
solution being claimed, nor a proven unique or global optimum from a local fit.

For a finite-read ranking objective, replace (9) by an average or worst-case
over A_T(M,M';theta)=Pr(CM>CM')+0.5Pr(CM=CM'). For each FIXED candidate pair,
obtain a=Pr(YM=1,YM'=0), b=Pr(YM=0,YM'=1) by a two-source recurrence using
the SAME z in the two transitions at each WL. Coefficients of
(a z+1-a-b+b z^-1)^T give the count-difference distribution. Average the
resulting A_T over fixed position pairs only after this calculation. Raising a
position-averaged one-read transition law to power T would incorrectly resample
the hardware's programmed positions at every read.

## 6. An explicit necessary voltage/noise bound for search pruning

In the assumed model, forward cell drops satisfy 0<=d<=VBL and sources s>=0.
Every weak HVT must have

\[
G\ge V_{T,H}+\eta_\lambda,\quad
\eta_\lambda=\sqrt{2I_s/[\beta(1+\lambda V_{BL})]}.
\tag{11}
\]

Consequently, for independent WL noise and sigma>0,

\[
\boxed{
p_h\le\left[\Pr\!\left(Z\ge
\frac{V_{T,H}+\eta_\lambda-V_0}{\sigma}\right)\right]^h.
}
\tag{12}
\]

This is a necessary-condition bound, NOT a replacement probability model:
it ignores source rise and the voltage budget, so it can be optimistic.
For a standard Gaussian, demanding mean count at h=N at least T*pmin gives

\[
\boxed{V_0\ge V_{T,H}+\eta_\lambda
+\sigma\Phi^{-1}(p_{min}^{1/N}).}
\tag{13}
\]

For N=128, Is=100 nA, beta=0.002 A/V^2, VTH_H=5.312 V,
lambda=0.02/V, VBL=0.7 V, T=500, choose the EXAMPLE requirement
E[C128]>=25, i.e. pmin=0.05. Then eta_lambda=0.00993073 V and
Phi^-1(0.05^(1/128))=approximately 1.99297, giving approximately

\[
V_0\gtrsim 5.32193\ \mathrm V+1.99297\sigma.
\tag{14}
\]

At sigma=0.06 V, V0 must be at least approximately 5.44151 V even before
source rises are included. This excludes the failed 5.39562 V initializer,
but does not prove that 5.44151 V suffices. For a clipped/non-Gaussian law,
use (12) with its actual survival function and endpoint atoms.

## Implementation/validation status

The prior reduced Q_h model already exists in stack_model.py and has count
checks. The fuller Q[n,h] formulation in (7) is a new proposed improvement.
The accompanying `check_full_bit_recurrence.py` verifies its combinatorial
weights and transitions for a two-bit toy case by exhaustive summation and
the existing full-circuit decision solver. This is an algebra/implementation
sanity check, NOT a 128-bit validation or a numerical solution of (9).

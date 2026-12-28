"""Reduced analytical current/survival model, independent of the SPICE solver.

All parameters are the existing study's assumed Level-1 device parameters.
The probability calculation is deterministic quadrature of a source-potential
recurrence; it neither fits count data nor samples random WL voltages.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.special import ndtr
from scipy.stats import irwinhall

BETA = 0.002  # KP * W/L, A/V^2
ISENSE = 100e-9
VTH_H = 5.312
VTH_L = -2.369
VHIGH = 8.0
VBL = 0.7
ETA = np.sqrt(2.0 * ISENSE / BETA)


def background_resistance(bits: int, h: int | np.ndarray, vread: float) -> np.ndarray:
    """Leading small-Vds resistance of all strongly conducting pass cells.

There are (bits-h) HVT-at-high-WL, (bits-h) LVT-at-low-WL,
and h LVT-at-high-WL devices. Source rise and low-WL noise on the
strongly on LVT devices are neglected in this first-order correction.
"""
    h = np.asarray(h, dtype=float)
    return ((bits - h) / (BETA * (VHIGH - VTH_H))
            + (bits - h) / (BETA * (vread - VTH_L))
            + h / (BETA * (VHIGH - VTH_L)))


def critical_voltage(bits: int, h: int) -> float:
    """No-noise common-gate critical voltage including a pass-cell correction.

The mismatch stack is in its equivalent saturation regime at I_sense;
VBL must exceed its pinch-off voltage plus the background drop.
"""
    if h <= 0:
        raise ValueError("The h=0 string has no near-threshold mismatch stack")
    voltage = VTH_H + ETA * np.sqrt(h)
    for _ in range(12):
        voltage = VTH_H + ETA * np.sqrt(h) + float(
            ISENSE * background_resistance(bits, h, voltage)
        )
    return float(voltage)


@lru_cache(maxsize=16)
def noise_quadrature(points: int = 48, law: str = "clipped12") -> tuple[np.ndarray, np.ndarray]:
    """Quadrature nodes and weights, including clipping atoms at +/-2.

clipped12 means clip(sum_{k=1}^{12} Uniform(0,1)-6,-2,2), as in the
current experiment. 'clipped_normal' is provided as a distinct idealization.
    """
    x, w = np.polynomial.legendre.leggauss(points)
    z = 2 * x
    if law == "clipped12":
        dist = irwinhall(12)
        weights = 2 * w * dist.pdf(z + 6)
        lower = float(dist.cdf(4))
        upper = float(dist.sf(8))
    elif law == "clipped_normal":
        weights = 2 * w * np.exp(-z * z / 2) / np.sqrt(2 * np.pi)
        lower = upper = float(ndtr(-2))
    else:
        raise ValueError(law)
    nodes = np.r_[-2.0, z, 2.0]
    weights = np.r_[lower, weights, upper]
    assert abs(weights.sum() - 1.0) < 1e-9
    return nodes, weights / weights.sum()


def probability_curve(bits: int, vread: float, sigma: float,
                      ds: float = 0.0001, quadrature_points: int = 48,
                      law: str = "clipped12", max_h: int | None = None) -> np.ndarray:
    """Predict p_on(h), h=0..bits, by a one-dimensional integral recurrence.

q_j(s) is the probability that j further noisy HVT cells can pass I_sense
when their starting source potential is s. Background pass resistance is
lumped before that stack; its h-dependent drop is included at evaluation.
Channel-length modulation is omitted here (lambda=0), unlike the SPICE
model's small lambda=0.02. This is an approximation with no fitted factors.
    """
    if bits <= 0 or sigma < 0 or ds <= 0:
        raise ValueError("invalid bit count, sigma, or source-grid resolution")
    max_h = bits if max_h is None else max_h
    if not 0 <= max_h <= bits:
        raise ValueError("max_h must lie between 0 and bits")
    hs = np.arange(max_h + 1)
    source_background = ISENSE * background_resistance(bits, hs, vread)
    result = np.ones(max_h + 1)
    result[0] = float(source_background[0] <= VBL)
    if sigma == 0:
        for h in range(1, max_h + 1):
            result[h] = float(vread >= critical_voltage(bits, h))
        return result

    nodes, weights = noise_quadrature(quadrature_points, law)
    a = vread - VTH_H
    # Every surviving minimum-drain transition lies below the largest gate
    # overdrive; retain the final-cell output state, not only valid sources.
    upper = min(VBL, max(a + 2 * sigma, ds))
    source = np.arange(int(np.ceil(upper / ds)) + 1, dtype=float) * ds
    local_overdrive = a + sigma * nodes[None, :] - source[:, None]
    valid = local_overdrive >= ETA
    safe = np.maximum(local_overdrive, ETA)
    # Stable inversion of I = beta*(u*d-d^2/2), avoiding cancellation.
    drop = ETA**2 / (safe + np.sqrt(np.maximum(safe**2 - ETA**2, 0)))
    next_source = source[:, None] + drop
    valid &= next_source <= VBL
    index_float = next_source / ds
    index = np.floor(index_float).astype(int)
    fraction = index_float - index
    valid &= index < len(source) - 1
    index = np.clip(index, 0, len(source) - 2)
    transition_weights = weights[None, :] * valid

    q = np.ones(len(source))
    for h in range(1, max_h + 1):
        interpolated = ((1 - fraction) * q[index] + fraction * q[index + 1])
        q = np.sum(transition_weights * interpolated, axis=1)
        result[h] = np.interp(source_background[h], source, q,
                              left=0.0, right=0.0)
    return np.clip(result, 0.0, 1.0)


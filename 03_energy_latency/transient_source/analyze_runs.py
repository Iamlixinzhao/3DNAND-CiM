"""Measure energy, settling and decisions of cold/warm transient runs."""
import numpy as np, json, sys, csv
from rawread import read_raw
from gen import schedule
from analyze import driver_wave

THR = 1e-7

def cumtrap(y, t):
    return np.concatenate([[0.0], np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(t))])

def analyze(raw, mode, targets, hs, tcycle, tedge=2e-9, wl_tols=(5e-3, 1e-3), i_tol=0.01):
    d = read_raw(raw)
    t = d["time"]
    T, nwl = targets.shape
    pwl, windows, tend = schedule(mode, targets, tcycle, tedge)
    drawn = np.zeros_like(t); diss = np.zeros_like(t)
    vwl = np.stack([d[f"v(p{j+1:02d})"] for j in range(nwl)])
    tgt_t = np.stack([driver_wave(pwl[j], t) for j in range(nwl)])
    for j in range(nwl):
        i = -d[f"i(vdrv{j+1:03d})"]
        drawn += np.maximum(tgt_t[j] * i, 0)
        diss += (tgt_t[j] - vwl[j]) * i
    cd, cs = cumtrap(drawn, t), cumtrap(diss, t)
    vpass = np.interp(t, [0, tedge], [0, 8.0])
    cp = cumtrap(np.maximum(vpass * (-d["i(vpass)"]), 0), t)
    ibl = {h: -d[f"i(vbl{h})"] for h in hs}
    cbl = {h: cumtrap(0.7 * ibl[h], t) for h in hs}
    rows = []
    for k, (w0, w1) in enumerate(windows):
        tcmd = w0
        ts = (w0 + tcycle - tedge) if mode == "cold" else w1
        ts -= 1e-12
        row = dict(read=k + 1,
                   E_wl_drawn_cum_J=float(np.interp(w1 - 1e-12, t, cd)),
                   E_wl_res_cum_J=float(np.interp(w1 - 1e-12, t, cs)))
        m = (t >= tcmd) & (t <= ts)
        tt = t[m]
        err = np.max(np.abs(vwl[:, m] - targets[k][:, None]), axis=0)
        for tol in wl_tols:
            bad = np.nonzero(err > tol)[0]
            row[f"wl_settle_{tol*1e3:.0f}mV_s"] = float(tt[min(bad[-1] + 1, len(tt) - 1)] - tcmd) if len(bad) else 0.0
        for h in hs:
            I = float(np.interp(ts, t, ibl[h]))
            fin = I
            ii = ibl[h][m]
            bad = np.nonzero(np.abs(ii - fin) > i_tol * abs(fin))[0]
            row[f"I_{h}_A"] = I
            row[f"on_{h}"] = int(I >= THR)
            row[f"i_settle_{h}_s"] = float(tt[min(bad[-1] + 1, len(tt) - 1)] - tcmd) if len(bad) else 0.0
            # decision settling: last time the decision differs from final decision
            dd = np.nonzero((ii >= THR) != (fin >= THR))[0]
            row[f"dec_settle_{h}_s"] = float(tt[min(dd[-1] + 1, len(tt) - 1)] - tcmd) if len(dd) else 0.0
            row[f"E_bl_{h}_cum_J"] = float(np.interp(w1 - 1e-12, t, cbl[h]))
        rows.append(row)
    return rows, float(cp[-1])

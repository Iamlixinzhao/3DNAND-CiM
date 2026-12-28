import numpy as np
from rawread import read_raw
from gen import schedule

def driver_wave(pwl_j, t):
    tt, vv = zip(*pwl_j)
    return np.interp(t, tt, vv)

def energies(d, pwl, nwl=128, tedge=2e-9):
    t = d["time"]
    out = {}
    drawn = recov = res = 0.0
    drawn_w = np.zeros_like(t); res_w = np.zeros_like(t)
    for j in range(nwl):
        vd = driver_wave(pwl[j], t)
        i = -d[f"i(vdrv{j+1:03d})"]  # current delivered by driver into the WL
        p = vd * i
        drawn_w += np.maximum(p, 0)
        vw = d[f"v(p{j+1:02d})"]
        res_w += (vd - vw) * i  # power in R_DRV (>=0)
    vpass = np.interp(t, [0, tedge], [0, 8.0])
    ip = -d["i(vpass)"]
    pass_drawn = np.trapezoid(np.maximum(vpass * ip, 0), t)
    return dict(t=t, drawn_w=drawn_w, res_w=res_w,
                E_wl_drawn=float(np.trapezoid(drawn_w, t)),
                E_wl_resistor=float(np.trapezoid(res_w, t)),
                E_pass_drawn=float(pass_drawn))

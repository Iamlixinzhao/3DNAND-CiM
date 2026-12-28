import numpy as np
from build_tran import load_strings

def fmt(x): return f"{x:.12g}"

def schedule(mode, targets, tcycle, tedge, treset_frac=0.5, tpre=None):
    """targets: (T, 128). returns list of (time, 128 voltages) PWL breakpoints per WL handled jointly.
    cold: each cycle starts at 0, ramps to target, holds, ramps back to 0 at end of cycle.
    warm: precharge 0->mu_first? handled by caller; then small transitions between targets at cycle boundaries.
    returns dict wl_index -> list of (t, v), and cycle windows [(start_hold, end_cycle)]"""
    T = len(targets)
    pwl = [[] for _ in range(targets.shape[1])]
    windows = []
    if mode == "cold":
        for k in range(T):
            t0 = k * tcycle
            for j in range(targets.shape[1]):
                v = targets[k, j]
                p = pwl[j]
                if k == 0: p.append((0.0, 0.0))
                p.append((t0 + tedge, v))
                p.append((t0 + tcycle - tedge, v))
                p.append((t0 + tcycle, 0.0))
            windows.append((t0, t0 + tcycle))
        tend = T * tcycle
    elif mode == "warm":
        tpre = tpre or tcycle
        # precharge from 0 to first target during [0, tpre]
        for j in range(targets.shape[1]):
            pwl[j].append((0.0, 0.0))
            pwl[j].append((tedge, targets[0, j]))
        windows.append((0.0, tpre))
        for k in range(1, T):
            t0 = tpre + (k - 1) * tcycle
            for j in range(targets.shape[1]):
                pwl[j].append((t0, targets[k - 1, j]))
                pwl[j].append((t0 + tedge, targets[k, j]))
            windows.append((t0, t0 + tcycle))
        tend = tpre + (T - 1) * tcycle
    else:
        raise ValueError(mode)
    return pwl, windows, tend

def write_deck(path, strings, targets, mode, tcycle, tedge, c_wl, r_drv, c_node, out_raw, tstep=None, pass_drivers=True, extra_opts=""):
    pwl, windows, tend = schedule(mode, targets, tcycle, tedge)
    L = ["* transient cold/warm start deck derived from Xinzhao LTspice DC decks",
         ".model LVT NMOS(Level=1 VTO=-2.369 KP=200u LAMBDA=0.02)",
         ".model HVT NMOS(Level=1 VTO=5.312 KP=200u LAMBDA=0.02)"]
    L.append(f".options reltol=1e-4 abstol=1e-13 vntol=1e-7 {extra_opts}")
    nwl = targets.shape[1]
    for j in range(nwl):
        pts = " ".join(f"{fmt(t)} {fmt(v)}" for t, v in pwl[j])
        L.append(f"VDRV{j+1:03d} D{j+1:03d} 0 PWL({pts})")
        L.append(f"RDRV{j+1:03d} D{j+1:03d} P{j+1:02d} {fmt(r_drv)}")
        L.append(f"CWL{j+1:03d} P{j+1:02d} 0 {fmt(c_wl)}")
    # pass WL at 8 V
    L.append(f"VPASS DPASS 0 PWL(0 0 {fmt(tedge)} 8)")
    L.append(f"RPASS DPASS VREAD_HIGH {fmt(r_drv)}")
    L.append(f"CPASS VREAD_HIGH 0 {fmt(c_wl)}")
    for name, lines in strings.items():
        L += lines
        # node caps on internal nodes
        nodes = set()
        for l in lines[1:]:
            tok = l.split()
            for n in (tok[1], tok[3]):
                if n.upper().startswith("N"):
                    nodes.add(n)
        for n in sorted(nodes):
            L.append(f"CN_{n} {n} 0 {fmt(c_node)}")
    tstep = tstep or tedge / 5
    L.append(f".tran {fmt(tstep)} {fmt(tend)} 0 {fmt(tstep)}")
    L.append(".control")
    L.append("set filetype=binary")
    L.append("run")
    saves = [f"i(vdrv{j+1:03d})" for j in range(nwl)] + ["i(vpass)"] + [f"i(vbl{n.lower()})" for n in strings] + [f"v(p{j+1:02d})" for j in range(nwl)]
    L.append(f"write {out_raw} " + " ".join(saves))
    L.append(".endc")
    L.append(".end")
    open(path, "w").write("\n".join(L) + "\n")
    return windows, tend

"""Final metrics: sense 10 ns before end of hold (cold: before discharge ramp starts)."""
import numpy as np, json, csv
from rawread import read_raw
from gen import schedule
from analyze import driver_wave

THR = 1e-7
BACK = 10e-9
TC, TE = 200e-9, 2e-9
HSI = [0, 16, 32, 48, 64, 80, 96, 112, 128]
TS = [50, 100, 200, 500]
G = np.load('../src/rmse_threshold_128/spice_inputs.npz')['gates'][:500]
ref = np.load('../src/rmse_threshold_128/spice_full_range/per_read.npz')['ltspice_A']

def cumtrap(y, t):
    return np.concatenate([[0.0], np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(t))])

def last_cross(tt, bad, tcmd):
    if not len(bad):
        return 0.0
    j = min(bad[-1] + 1, len(tt) - 1)
    return float(tt[j] - tcmd)

results, perread = {}, {}
for mode in ['cold', 'warm']:
    d = read_raw(f'runs/main_{mode}.raw')
    t = d['time']
    pwl, windows, tend = schedule(mode, G, TC, TE)
    nwl = 128
    drawn = np.zeros_like(t); diss = np.zeros_like(t)
    vwl = np.stack([d[f'v(p{j+1:02d})'] for j in range(nwl)])
    for j in range(nwl):
        vd = driver_wave(pwl[j], t)
        i = -d[f'i(vdrv{j+1:03d})']
        drawn += np.maximum(vd * i, 0)
        diss += (vd - vwl[j]) * i
    cd, cs = cumtrap(drawn, t), cumtrap(diss, t)
    vpass = np.interp(t, [0, TE], [0, 8.0])
    Epass = float(cumtrap(np.maximum(vpass * (-d['i(vpass)']), 0), t)[-1])
    rows = []
    for k, (w0, w1) in enumerate(windows):
        t_sense = ((w0 + TC - TE) if mode == 'cold' else w1) - BACK
        row = dict(read=k + 1, E_wl_drawn_cum_J=float(np.interp(w1 - 1e-12, t, cd)),
                   E_wl_diss_cum_J=float(np.interp(w1 - 1e-12, t, cs)))
        m = (t >= w0) & (t <= t_sense)
        tt = t[m]
        err = np.max(np.abs(vwl[:, m] - G[k][:, None]), axis=0)
        t_wl = {tol: last_cross(tt, np.nonzero(err > tol)[0], w0) for tol in (5e-3, 1e-3)}
        row['wl_settle_5mV_s'] = t_wl[5e-3]; row['wl_settle_1mV_s'] = t_wl[1e-3]
        t_dec_all = 0.0
        for h in HSI:
            ib = -d[f'i(vblh{h:02d})']
            I = float(np.interp(t_sense, t, ib))
            fin = I >= THR
            dd = np.nonzero((ib[m] >= THR) != fin)[0]
            tdec = last_cross(tt, dd, w0)
            row[f'I_h{h:02d}_A'] = I; row[f'on_h{h:02d}'] = int(fin); row[f'dec_settle_h{h:02d}_s'] = tdec
            t_dec_all = max(t_dec_all, tdec)
        # ready = WL within 1 mV of target on all 128 WLs AND all 9 strings show their final decision
        row['ready_s'] = max(t_wl[1e-3], t_dec_all)
        rows.append(row)
    perread[mode] = rows
    with open(f'../per_read_{mode}.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    res = dict(E_pass_WL_J=Epass, T={})
    for T in TS:
        e = rows[T - 1]['E_wl_drawn_cum_J']
        res['T'][T] = dict(E_wl_drawn_J=e, E_wl_drawn_per_read_J=e / T,
                           E_wl_plus_pass_J=e + Epass,
                           fixed_cycle_latency_s=(T * TC) if mode == 'cold' else (T * TC),
                           ready_latency_s=float(sum(r['ready_s'] for r in rows[:T]) + (T * TE if mode == 'cold' else 0.0)))
    acc = {}
    for h in HSI:
        I = np.array([r[f'I_h{h:02d}_A'] for r in rows]); R = ref[:500, h]
        acc[h] = dict(max_abs_diff_nA=float(np.max(np.abs(I - R)) * 1e9),
                      decision_diffs_vs_LT=int(np.count_nonzero((I >= 1e-7) != (R >= 1e-7))),
                      counts={T: int(np.sum(I[:T] >= 1e-7)) for T in TS},
                      ltspice_counts={T: int(np.sum(R[:T] >= 1e-7)) for T in TS})
    res['accuracy'] = acc
    rd = np.array([r['ready_s'] for r in rows]); wl1 = np.array([r['wl_settle_1mV_s'] for r in rows])
    res['timing'] = dict(
        ready_first_read_ns=float(rd[0] * 1e9),
        ready_median_after_first_ns=float(np.median(rd[1:]) * 1e9),
        ready_p95_after_first_ns=float(np.percentile(rd[1:], 95) * 1e9),
        ready_p99_after_first_ns=float(np.percentile(rd[1:], 99) * 1e9),
        ready_max_after_first_ns=float(rd[1:].max() * 1e9),
        ready_mean_ns=float(rd.mean() * 1e9),
        wl1mV_median_after_first_ns=float(np.median(wl1[1:]) * 1e9),
        wl1mV_max_after_first_ns=float(wl1[1:].max() * 1e9))
    results[mode] = res

json.dump(results, open('../main_summary.json', 'w'), indent=2, default=str)
for mode, res in results.items():
    print('=====', mode, 'pass WL pJ %.3f' % (res['E_pass_WL_J'] * 1e12))
    for T in TS:
        x = res['T'][T]
        print(f"  T={T}: WL drawn {x['E_wl_drawn_J']*1e9:.3f} nJ ({x['E_wl_drawn_per_read_J']*1e9:.4f} nJ/read), fixed-cycle latency {x['fixed_cycle_latency_s']*1e6:.2f} us, ready-based latency {x['ready_latency_s']*1e6:.3f} us")
    for h, a in res['accuracy'].items():
        print('  h=%d maxdiff %.4g nA, dec diffs %d, counts %s, LT %s' % (h, a['max_abs_diff_nA'], a['decision_diffs_vs_LT'], a['counts'], a['ltspice_counts']))
    print('  timing', {k: round(v, 2) for k, v in res['timing'].items()})

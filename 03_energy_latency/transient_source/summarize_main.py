import numpy as np, json, csv, sys
from analyze_runs import analyze
G = np.load('../src/rmse_threshold_128/spice_inputs.npz')['gates']
ref = np.load('../src/rmse_threshold_128/spice_full_range/per_read.npz')['ltspice_A']
HSI = [0, 16, 32, 48, 64, 80, 96, 112, 128]
hs = [f'h{h:02d}' for h in HSI]
TS = [50, 100, 200, 500]
out = {}
allrows = {}
for mode in sys.argv[1:]:
    rows, pe = analyze(f'runs/main_{mode}.raw', mode, G[:500], hs, 200e-9)
    allrows[mode] = rows
    with open(f'../per_read_{mode}.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    res = dict(pass_WL_charge_energy_J=pe)
    for T in TS:
        r = rows[T - 1]
        res[f'T{T}'] = dict(E_wl_drawn_J=r['E_wl_drawn_cum_J'], E_wl_res_J=r['E_wl_res_cum_J'],
                            E_bl_J={h: r[f'E_bl_{h}_cum_J'] for h in hs})
    acc = {}
    for h, hi in zip(hs, HSI):
        I = np.array([r[f'I_{h}_A'] for r in rows]); R = ref[:500, hi]
        acc[h] = dict(max_abs_diff_nA=float(np.max(np.abs(I - R)) * 1e9),
                      decision_diff_vs_LT=int(np.count_nonzero((I >= 1e-7) != (R >= 1e-7))),
                      counts={str(T): int(np.sum(I[:T] >= 1e-7)) for T in TS},
                      ltspice_counts={str(T): int(np.sum(R[:T] >= 1e-7)) for T in TS})
    res['accuracy'] = acc
    lat = {}
    for key in ['wl_settle_5mV_s', 'wl_settle_1mV_s']:
        v = np.array([r[key] for r in rows])
        lat[key] = dict(first=float(v[0]), median_after_first=float(np.median(v[1:])), p95_after_first=float(np.percentile(v[1:], 95)), max_after_first=float(v[1:].max()), mean_after_first=float(v[1:].mean()))
    for h in hs:
        v = np.array([r[f'dec_settle_{h}_s'] for r in rows])
        lat[f'decision_settle_{h}'] = dict(first=float(v[0]), median_after_first=float(np.median(v[1:])), p95_after_first=float(np.percentile(v[1:], 95)), max_after_first=float(v[1:].max()))
    # combined: time from command until WL within 1 mV AND decision equal to final, for every string
    res['latency'] = lat
    out[mode] = res
json.dump(out, open('../main_summary_' + '_'.join(sys.argv[1:]) + '.json', 'w'), indent=2)
for mode, res in out.items():
    print('=====', mode, 'pass WL energy pJ', res['pass_WL_charge_energy_J'] * 1e12)
    for T in TS:
        d = res[f'T{T}']
        print(f'  T={T}: WL drawn {d["E_wl_drawn_J"]*1e9:.4f} nJ, WL resistor diss {d["E_wl_res_J"]*1e9:.4f} nJ, BL pJ', {h: round(v*1e12, 4) for h, v in d['E_bl_J'].items()})
    for h, a in res['accuracy'].items():
        print('  ', h, 'maxdiff nA %.4g' % a['max_abs_diff_nA'], 'dec diffs', a['decision_diff_vs_LT'], 'counts', a['counts'], 'LT', a['ltspice_counts'])
    for k, v in res['latency'].items():
        print('  ', k, {kk: round(vv * 1e9, 2) for kk, vv in v.items()})

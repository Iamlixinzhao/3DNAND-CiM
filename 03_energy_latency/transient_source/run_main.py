import numpy as np, subprocess, time, sys, os, glob, json
from build_tran import load_strings
from gen import write_deck
tags = sorted(os.path.basename(f)[:-4] for f in glob.glob('../src/rmse_threshold_128/spice_full_range/dc_batches/r000_100_*.net'))
tags = [t for t in tags if not any(x in t for x in ['restart', '_d', '_t'])]
S, TB = load_strings(tags)
G = np.load('../src/rmse_threshold_128/spice_inputs.npz')['gates']
HS = [0, 16, 32, 48, 64, 80, 96, 112, 128]
sub = {f'h{h:02d}': S[f'H{h:02d}'] for h in HS}
mode = sys.argv[1]; T = int(sys.argv[2]); cwl = float(sys.argv[3]); tcyc = float(sys.argv[4]); tag = sys.argv[5]
sub_s = {k: sub[k] for k in (sys.argv[6].split(',') if len(sys.argv) > 6 else sub)}
out = f'runs/{tag}_{mode}'
w, tend = write_deck(out + '.cir', sub_s, G[:T], mode, tcycle=tcyc, tedge=2e-9, c_wl=cwl, r_drv=200, c_node=0.1e-15, out_raw=os.path.abspath(out + '.raw'))
t0 = time.time()
with open(out + '.log', 'w') as f:
    subprocess.run(['ngspice', '-b', out + '.cir'], stdout=f, stderr=subprocess.STDOUT)
print(tag, mode, 'done', round(time.time() - t0, 1), 's', flush=True)

"""Replay Xinzhao's LTspice full-range DC decks (128-bit / 256-cell, mu=5.55, sigma=0.108070345, T=500)
in ngspice and compare per-read bit-line currents with the saved LTspice results."""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src" / "rmse_threshold_128"
RUNS = HERE / "runs"

def parse_net(path):
    lines = Path(path).read_text().split("\n")
    out, i, tables = [], 0, {}
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^(BV\S+)\s+(\S+)\s+(\S+)\s+V=table\(V\(READ_INDEX\),\s*$", l, re.I)
        if m:
            pts = []
            i += 1
            while i < len(lines) and lines[i].startswith("+"):
                pts += [x.strip().rstrip(")") for x in lines[i][1:].split(",") if x.strip().rstrip(")")]
                i += 1
            tables[m.group(2).upper()] = {int(float(pts[k])): float(pts[k + 1]) for k in range(0, len(pts), 2)}
            out.append(f"V{m.group(1)[1:]} {m.group(2)} {m.group(3)} DC 0")
            continue
        if re.match(r"^\.(dc|save|options|end)", l, re.I):
            i += 1
            continue
        out.append(l)
        i += 1
    bls = re.findall(r"^(VBL\S+)\s+(BL\S+)", "\n".join(out), re.M | re.I)
    return "\n".join(out), tables, bls

def run_job(job):
    tag = job["tag"]
    net = SRC / "spice_full_range" / "dc_batches" / (tag + ".net")
    body, tables, bls = parse_net(net)
    idx = sorted(next(iter(tables.values())))
    ctrl = [".control"]
    for k in idx:
        for wl in sorted(tables):
            ctrl.append(f"alter vvp{wl[1:].lower()} = {tables[wl][k]!r}")
        ctrl.append("op")
        ctrl.append("print " + " ".join(f"i({v.lower()})" for v, _ in bls))
    ctrl.append(".endc")
    cir = RUNS / (tag + ".cir")
    cached = RUNS / (tag + ".done")
    cir.write_text(body + "\n" + "\n".join(ctrl) + "\n.end\n")
    log = RUNS / (tag + ".log")
    if not cached.exists():
        with open(log, "w") as f:
            subprocess.run(["ngspice", "-b", str(cir)], stdout=f, stderr=subprocess.STDOUT, check=False)
        cached.write_text("ok")
    txt = log.read_text()
    names = [v.lower() for v, _ in bls]
    rows = []
    for blk in txt.split(f"i({names[0]}) = ")[1:]:
        vals = [float(blk.split("\n")[0])]
        for n in names[1:]:
            vals.append(float(re.search(rf"i\({re.escape(n)}\) = (\S+)", blk).group(1)))
        rows.append(vals)
    A = -np.array(rows)
    hs = [int(b[2:].lstrip("H")) for _, b in bls]
    return job, hs, idx, A

def main():
    jobs = json.load(open(SRC / "spice_full_range" / "protocol.json"))["jobs"]
    ref = np.load(SRC / "spice_full_range" / "per_read.npz")
    got = np.full((500, 129), np.nan)
    with ThreadPoolExecutor(8) as ex:
        for job, hs, idx, A in ex.map(run_job, jobs):
            assert A.shape == (len(idx), len(hs)), (job, A.shape)
            assert hs == job["hs"], (hs, job)
            sl = slice(job["start"], job["end"])
            assert len(idx) == job["end"] - job["start"]
            got[sl, hs] = A
    assert np.isfinite(got).all()
    L = ref["ltspice_A"]
    on_ng, on_lt = got >= 1e-7, L >= 1e-7
    res = dict(
        simulator="ngspice-44.2 (batch, DC operating point per read, WL voltages replayed from the LTspice deck tables)",
        reference="LTspice full-range rerun, rmse_threshold_128/spice_full_range (mu=5.550 V, sigma=0.108070345 V, 128 bit / 256 cells, VBL=0.7 V, 100 nA)",
        decisions=int(got.size),
        decision_disagreements_vs_ltspice=int(np.count_nonzero(on_ng != on_lt)),
        max_abs_current_diff_A=float(np.max(np.abs(got - L))),
        median_rel_current_diff=float(np.median(np.abs(got - L) / np.abs(L))),
        ngspice_counts=on_ng.sum(0).astype(int).tolist(),
        ltspice_counts=on_lt.sum(0).astype(int).tolist(),
        count_differences=int(np.count_nonzero(on_ng.sum(0) != on_lt.sum(0))),
    )
    np.savez_compressed(HERE / "ngspice_full_range_currents.npz", ngspice_A=got, ltspice_A=L)
    json.dump(res, open(HERE / "calibration_summary.json", "w"), indent=2)
    print({k: v for k, v in res.items() if not k.endswith("counts")})

if __name__ == "__main__":
    main()

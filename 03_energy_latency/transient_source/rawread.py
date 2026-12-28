import numpy as np

def read_raw(path):
    b = open(path, "rb").read()
    k = b.find(b"Binary:\n")
    hdr = b[:k].decode("latin1")
    lines = hdr.split("\n")
    nv = int([l for l in lines if l.startswith("No. Variables")][0].split(":")[1])
    npts = int([l for l in lines if l.startswith("No. Points")][0].split(":")[1])
    vi = [i for i, l in enumerate(lines) if l.startswith("Variables")][0]
    names = [lines[vi + 1 + i].split()[1].lower() for i in range(nv)]
    data = np.frombuffer(b[k + len(b"Binary:\n"):], dtype=np.float64).reshape(npts, nv)
    return {n: data[:, i] for i, n in enumerate(names)}

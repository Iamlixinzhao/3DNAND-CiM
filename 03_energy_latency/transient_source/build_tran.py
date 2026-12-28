"""Build transient cold-start / warm-start decks from Xinzhao's LTspice DC decks.

Circuit: identical Level-1 3D NAND strings (256 cells, 128 bits, 2 cells/bit) taken verbatim
from rmse_threshold_128/spice_full_range decks. Added, parameterised parasitics (NOT in the
original decks, which are purely static):
  * each noisy low-WL: driver PWL source -> R_DRV -> WL node; C_WL from WL node to ground
  * each internal string node: C_NODE to ground (numerical + physical channel/junction cap)
  * each pass WL: held at 8 V through R_DRV with C_WL (charged once per query)
"""
import re, json
from pathlib import Path
import numpy as np

SRC = Path(__file__).resolve().parent.parent / "src" / "rmse_threshold_128"

def parse_dc_net(path):
    lines = Path(path).read_text().split("\n")
    body, i, tables = [], 0, {}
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
            body.append(("WL", m.group(2).upper()))
            continue
        if re.match(r"^\.(dc|save|options|end)", l, re.I) or l.upper().startswith("VINDEX"):
            i += 1
            continue
        body.append(l)
        i += 1
    return body, tables

def load_strings(tags):
    """Return device lines per string and WL tables for the first 100-read decks."""
    strings, tables_all = {}, None
    for tag in tags:
        body, tables = parse_dc_net(SRC / "spice_full_range" / "dc_batches" / (tag + ".net"))
        if tables_all is None:
            tables_all = tables
        cur = None
        for l in body:
            if isinstance(l, tuple):
                continue
            m = re.match(r"^VBL(\S+)\s", l, re.I)
            if m:
                cur = m.group(1).upper()
                strings[cur] = [l]
                continue
            if cur and l.upper().startswith("M" + cur):
                strings[cur].append(l)
    return strings, tables_all

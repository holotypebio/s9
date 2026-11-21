#!/usr/bin/env python3
"""Drop alignment columns occupied (non-gap) by fewer than FLOOR sequences.

Usage: trim_floor.py IN.fasta OUT.fasta FLOOR
"""
import sys
import numpy as np

inf, out, floor = sys.argv[1], sys.argv[2], int(sys.argv[3])


def rows(fn):
    nm = None
    cur = []
    for ln in open(fn):
        if ln[0] == ">":
            if nm is not None:
                yield nm, "".join(cur)
            nm = ln[1:].strip()
            cur = []
        else:
            cur.append(ln.strip())
    if nm is not None:
        yield nm, "".join(cur)


counts = None
for nm, s in rows(inf):
    a = np.frombuffer(s.encode(), dtype=np.uint8)
    nz = (a != ord("-")).astype(np.int32)
    counts = nz.copy() if counts is None else counts + nz

keep = np.where(counts >= floor)[0]
with open(out, "w") as o:
    for nm, s in rows(inf):
        a = np.frombuffer(s.encode(), dtype=np.uint8)
        o.write(f">{nm}\n{a[keep].tobytes().decode()}\n")
print(f"{len(keep)} cols >= {floor}")

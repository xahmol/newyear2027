#!/usr/bin/env python3
"""While the card runs: which picture lines are moved sideways or up and down,
compared with the most usual form of each line. Usage: u64lines.py FRAMES"""
import os, sys, collections
import numpy as np
from u64 import HOST
from ultimate import Ultimate
f = []
try:
    with Ultimate(HOST).video_stream(11002) as s: f = s.frames(int(sys.argv[1]))
except Exception as e: print("stopping the stream:", e)
a = np.array([np.frombuffer(b"".join(x), np.uint8).reshape(-1, 384) for x in f])
up = 36 if a.shape[1] < 260 else 0              # (NTSC shows the picture from row 36)
rows = range(180 - up, 218 - up)                          # houses, quay: nothing moves there
ref = {y: np.array([np.bincount(a[:, y, x], minlength=16).argmax() for x in range(384)]) for y in rows}
kinds, bad = collections.Counter(), []
for i, x in enumerate(a):
    n = 0
    for y in rows:
        if (x[y] != ref[y]).sum() > 4:
            n += 1; best = (999, None)
            for dy in (-1, 0, 1):
                if y + dy in ref:
                    for d in range(-12, 13):
                        e = (np.roll(x[y], -d)[16:368] != ref[y + dy][16:368]).sum()
                        if e < best[0]: best = (e, (dy, d))
            kinds[best[1] if best[0] < 30 else "other"] += 1
    if n: bad.append((i, n))
print(len(a), "frames, with moved lines:", len(bad), bad[:12]); print("(line, dots) moved:", kinds.most_common(8))

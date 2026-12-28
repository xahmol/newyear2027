#!/usr/bin/env python3
"""While the card runs on the U64: takes frames in a row from the VIC stream and
checks that the scroller moves 2 pixels in each and no frame is missing.
Usage: u64frames.py FRAMES"""
import os, sys
import numpy as np
from u64 import HOST
from ultimate import Ultimate
try:
    with Ultimate(HOST).video_stream(11002) as s: f = s.frames(int(sys.argv[1]))
except Exception as e:
    print("stopping the stream:", e)
a = [np.frombuffer(b"".join(x), np.uint8).reshape(-1, 384) for x in f]
print(len(a), a[0].shape)
up = 36 if len(a[0]) < 260 else 0               # (NTSC shows the picture from row 36)
band = [x[232 - up:258 - up] for x in a]; steps, sky = {}, []
for p, q in zip(band, band[1:]):
    best = min(range(0, 24, 1), key=lambda d: (p[:, d:384] != q[:, :384 - d]).sum())
    steps[best] = steps.get(best, 0) + 1
print("the scroller's step per frame:", steps)
print("dark frames:", sum((x[120:180] == 0).mean() > .97 for x in a))
print("frames with sparks in the sky:", sum(((x[8:150] >= 11) & (x[8:150] <= 14)).sum() > 30 for x in a))
print("church window colours:", np.unique(a[0][150 - up:180 - up, 333:340], return_counts=True))
d = [i for i, x in enumerate(a) if (x[120:180] == 0).mean() > .97]
print("dark at", d); 
for i in d[:3]: print("rows not black in the dark frame:", [int(y) for y in np.nonzero(a[i].any(1))[0]][:12], "... in the next:", int(a[i + 1].any(1).sum()) if i + 1 < len(a) else "-")

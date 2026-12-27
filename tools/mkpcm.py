#!/usr/bin/env python3
"""The stereo mix as one file for the REU: the left side, then the right side,
8 bit signed, RATE Hz, and the mark "END!". Usage: mkpcm.py LEFT.wav RIGHT.wav OUT.pcm OUT.h"""
import subprocess
import sys

import numpy as np

DIVIDER = 195                           # Ultimate Audio: 6.25 MHz / 195
RATE = 6250000 / DIVIDER
sides = []
for f in sys.argv[1:3]:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-af", "aresample=%d" % round(RATE), "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    sides.append(np.frombuffer(raw, np.float32).astype(float))
n = min(map(len, sides)) // 256 * 256
x = np.stack([s[:n] for s in sides])
# a limiter: the loudest moments held back slowly, so that quiet ones use more of the 8 bits
hop = 256
peak = np.abs(x).max(0).reshape(-1, hop).max(1)
hold = np.array([peak[max(0, i - 12):i + 13].max() for i in range(len(peak))])
want = np.minimum(1 / np.maximum(hold, 1e-4), 1.5 / np.quantile(peak, .97))
k = np.hanning(25)
gain = np.convolve(np.pad(want, 12, "edge"), k / k.sum(), "valid")
x *= np.interp(np.arange(n), np.arange(len(gain)) * hop + hop / 2, gain) * 122
d = np.random.default_rng(1).triangular(-1, 0, 1, x.shape) * .7
y = np.clip(np.round(x + d), -127, 127).astype(np.int8)
y[:, 0] = 0
y[:, -1] = 0
open(sys.argv[3], "wb").write(y[0].tobytes() + y[1].tobytes() + b"END!")
open(sys.argv[4], "w").write("// made by tools/mkpcm.py\n#define PCM_SIDE %dUL\n#define PCM_RATE %d\n" % (n, DIVIDER))
print("%d bytes a side, %.1f s, clipped %d" % (n, n / RATE, (np.abs(x) > 127).sum()))

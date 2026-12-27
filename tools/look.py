#!/usr/bin/env python3
"""Runs the test version in VICE (with an emulated Ultimate) and shows its pictures.
Usage: look.py CYCLES OUT.png"""
import os, struct, subprocess, sys
from PIL import Image
open("build/reu.img", "wb").write(bytes(16 << 20))
subprocess.run(["timeout", "100", "unshare", "-rn", os.environ.get("VICE_UCI", "x64sc"), "-default", "-warp", "-reu", "-reusize", "16384", "-reuimage", "build/reu.img", "-reuimagerw", "-uci", "-uciroot", os.path.abspath("build/stick"), "-autostartprgmode", "1", "-limitcycles", sys.argv[1], "-exitscreenshot", "build/exit.png", "-autostart", "build/test.prg"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
r = open("build/reu.img", "rb").read(); print("end mark", r[0xff0000:0xff0004])
o = Image.new("RGB", (1536, 1024))
for k in range(16):
    b = r[0xa00000 + (k << 16):][:0x10000]; pal = b[0xc000:0xc030]
    im = Image.new("RGB", (384, 256)); q = im.load()
    for c in range(192):
        for y in range(256):
            v = b[c * 256 + y]
            for h in (0, 1): n = (v >> 4 * h & 15) * 3; q[c * 2 + h, y] = tuple(pal[n:n + 3])
    o.paste(im, (k % 4 * 384, k // 4 * 256)); im.resize((1152, 768), 0).save("build/look-%02d.png" % k)
    m, a, n = struct.unpack("<IIH", b[0xc030:0xc03a]); print("frames %4d: longest %6d cycles, mean %6d, over 150000: %d" % (k * 100 + 100, m, a // 100, n))
o.save(sys.argv[2])

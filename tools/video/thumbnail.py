#!/usr/bin/env python3
"""Thumbnails from recorded frames with the most light in the sky.
Usage: thumbnail.py RECORDING.raw OUT_BASE"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import frames
best = []
for i, (t, n, px, pal) in enumerate(frames(sys.argv[1])):
    if i % 5 or i < 600: continue
    sky = px[9:150]; light = np.asarray(pal, float).sum(1); light[:11] = 0; light[15] = 0
    each = [(sky == k).sum() * max(0, light[k] - 250) for k in range(11, 15)]
    best.append((sorted(each)[-2] * 2 + sum(each), i, np.asarray(pal, np.uint8)[px[9:225]]))
best.sort(key=lambda b: -b[0]); picked = []
for b in best:
    if all(abs(b[1] - p[1]) > 500 for p in picked): picked.append(b)
    if len(picked) == 2: break
for k, (_, i, a) in enumerate(picked, 1):
    o = Image.fromarray(a).resize((1920, 1080), 0).resize((1280, 720), Image.LANCZOS); d = ImageDraw.Draw(o)
    f = ImageFont.truetype("assets/font/Lobster-Regular.ttf", 138); s = "Happy new year 2027"
    d.text((640 - d.textlength(s, font=f) / 2, 545), s, font=f, fill=(255, 196, 84), stroke_width=9, stroke_fill=(0, 0, 0))
    o.save("%s%d.jpg" % (sys.argv[2], k), quality=93); print("frame", i)

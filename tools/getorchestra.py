#!/usr/bin/env python3
"""The orchestra: sustained notes from VSCO 2 Community Edition (Versilian
Studios, CC0 1.0, https://github.com/sgossner/VSCO-2-CE), mono, 22,050 Hz, each
with its measured pitch. Needs pyworld, ffmpeg.
Usage: getorchestra.py CACHEDIR OUT.npz
"""
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyworld

RAW = "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/"
API = "https://api.github.com/repos/sgossner/VSCO-2-CE/git/trees/master?recursive=1"
SETS = {                                # name: (folder, pattern, seconds)
    "violin": ("Strings/Violin Section/susVib", r"_v1\.wav", 6),
    "viola": ("Strings/Viola Section/susvib", r"_v1", 6),
    "cello": ("Strings/Cello Section/susvib", r"_v1", 6),
    "bass": ("Strings/Solo Contrabass/SusVib", r"_v1", 6),
    "horn": ("Brass/F Horn/sus", r"_v2_", 6),
    "clarinet": ("Woodwinds/Clarinet/susLong", r"_v1", 6),
    "flute": ("Woodwinds/Flute/susvib", r"_v1", 6),
    "harp": ("Strings/Harp", r"_mf", 6),
    "timpani": ("Percussion/Timpani", r"Hit_v3_rr1", 5),
}
RATE = 22050
PC = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def fetch(path):
    to = os.path.join(sys.argv[1], path.replace("/", "_").replace(" ", "_"))
    if not os.path.exists(to):
        data = urllib.request.urlopen(RAW + urllib.parse.quote(path), timeout=40).read()
        open(to, "wb").write(data)
    return to


def one(job):
    name, path, seconds = job
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", fetch(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    level = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, "same"))
    first = max(0, int(np.argmax(level > level.max() * .12)) - 300)
    x = x[first:first + seconds * RATE]
    mid = x[int(.5 * RATE):int(2.2 * RATE)]
    f, _ = pyworld.harvest(mid, RATE, f0_floor=30, f0_ceil=1600)
    f0 = float(np.median(f[f > 0])) if (f > 0).any() else 0
    return name, os.path.basename(path), x, f0


def main():
    os.makedirs(sys.argv[1], exist_ok=True)
    import json
    tree = [t["path"] for t in json.load(urllib.request.urlopen(API, timeout=30))["tree"]]
    jobs = [(n, p, s) for n, (d, pat, s) in SETS.items() for p in tree
            if os.path.dirname(p) == d and p.endswith(".wav") and re.search(pat, p)]
    out = {}
    with ThreadPoolExecutor(8) as pool:
        for k, (name, file, x, f0) in enumerate(pool.map(one, jobs)):
            note = re.search(r"_([A-G]#?)-?(\d)", file)
            midi = 69 + 12 * np.log2(f0 / 440) if f0 else 0
            ok = "" if name == "timpani" or not note else "" if abs((midi - PC[note[1]] + 6) % 12 - 6) < .6 else "  PITCH?"
            print("%-9s %-34s %7.1f Hz  midi %5.1f  %.1f s%s" % (name, file, f0, midi, len(x) / RATE, ok))
            if not ok:
                out["%s/%05.2f" % (name, midi)] = (x / np.abs(x).max()).astype(np.float32)
    np.savez_compressed(sys.argv[2], **out)


main()

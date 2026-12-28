#!/usr/bin/env python3
"""src/assets.h (palette, sound table, sizes) and build/newyear.pcm: the stereo
music (the left side, then the right), the bangs, the picture, the scroller's strip, "END!".
Usage: mkassets.py GREETING.txt MUSIC.flac OUT.h OUT.pcm BANG..."""
import subprocess, sys
import numpy as np
from picture import BAND, BAND_H, PAL, TOP, im, im_ntsc, packed, picture48, strip
RATE = 6250000 / 195
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", sys.argv[2], "-f", "s16le", "-"], capture_output=True, check=True).stdout
music = np.frombuffer(raw, np.int16).reshape(-1, 2) >> 8        # 8 bits, kept as 16 in the file
data, table = music[:, 0].astype(np.int8).tobytes() + music[:, 1].astype(np.int8).tobytes(), []
side = len(data) // 2
for f in sys.argv[5:]:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-ac", "1", "-ar", str(round(RATE)), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    x = np.round(x / np.abs(x).max() * 122).astype(np.int8)
    x[-1] = 0
    table.append((len(data), len(x)))
    data += x.tobytes()
paragraphs = [" ".join(p.split()) for p in open(sys.argv[1]).read().split("\n\n") if p.strip()]
at, cols = [], []
for p, s in ((im.copy(), strip(paragraphs)), (picture48(), strip(paragraphs, slow=True))):
    p.paste(s.crop((0, 0, 384, BAND_H)), (0, BAND))
    picture, letters = packed(p), packed(s)
    assert len(picture) == 49152
    at += [len(data), len(data) + len(picture)]
    cols.append(len(letters) // BAND_H)
    data += picture + letters
ntsc = []
for p, s in ((im_ntsc.copy(), strip(paragraphs)), (picture48(True), strip(paragraphs, slow=True))):
    p.paste(s.crop((0, 0, 384, BAND_H)), (0, BAND))
    ntsc.append(len(data))
    data += packed(p)
data += b"END!"
open(sys.argv[4], "wb").write(data)
row = lambda v: ",".join(map(str, v))
open(sys.argv[3], "w").write("""// made by tools/mkassets.py
#define BAND %d
#define BAND_H %d
#define SIDE %dUL
#define RATE 195
#define PCM_SIZE %dUL
#define PICTURE %dUL
#define STRIP %dUL
#define PICTURE48 %dUL
#define STRIP48 %dUL
#define NTSC_TOP %d
#define PICTURE_NTSC %dUL
#define PICTURE48_NTSC %dUL
#define STRIP_COLS %d
#define STRIP48_COLS %d
#define BANGS %d
static const char base_pal[48] = {%s};
static const unsigned long bang_at[BANGS] = {%s};
static const unsigned long bang_len[BANGS] = {%s};
""" % (BAND, BAND_H, side, len(data), *at, TOP, *ntsc, *cols, len(table), row(v for c in PAL for v in c),
       row("%dUL" % a for a, _ in table), row("%dUL" % n for _, n in table)))
print("strip %d pixels, %.0f s at 2 a frame; %d bytes" % (s.width, (s.width - 384) / 100.2, len(data)))

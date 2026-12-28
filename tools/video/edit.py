#!/usr/bin/env python3
"""The video: title card, the card from the computer's start screen on (its checks and
the loading bar, then the picture; every frame 4 x 4, in its real colours, with its
sound), closing card. 1920 x 1080, 50 frames a second. Prints the chapters.
Usage: edit.py RECORDING.raw OUT.mp4 [SECONDS from the picture on]   or: edit.py cards"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
os.chdir(ROOT)
from picture import PAL, im
from frames import frames, sound
PAL_HZ = 985248 / (312 * 63); TITLE, CLOSE, FADE = 4.5, 12.0, 0.8
LOBSTER, SANS = "assets/font/Lobster-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG = (8, 6, 18)

def centred(d, y, text, font, fill, mid=960):
    d.text((mid - d.textlength(text, font=font) / 2, y), text, font=font, fill=fill)
def base(dark):
    """the card's own picture, darkened, behind the words"""
    p = im.convert("RGB").crop((0, 0, 384, 216)).resize((1920, 1080), 0)
    q = np.array(p).astype(float); sky = np.array(Image.new("RGB", (1920, 1080), PAL[0])).astype(float)
    q[: 118 * 5, : 262 * 5] = sky[: 118 * 5, : 262 * 5]                 # (without its logo)
    return Image.fromarray((q * dark).astype(np.uint8))
def logo(o, y, n, mid=960):
    g = Image.open("assets/idi8b-logo.png").convert("RGBA").crop((0, 0, 214, 82)); g = g.resize((214 * n, 82 * n), 0)
    o.paste(g, (mid - g.width // 2, y), g)
def cards():
    o = base(.55); d = ImageDraw.Draw(o); logo(o, 110, 4, 680)            # left of the tower
    centred(d, 480, "Happy new year 2027", ImageFont.truetype(LOBSTER, 140), (255, 196, 84), 680)
    centred(d, 690, "A greeting card for the Ultimate 64", ImageFont.truetype(SANS, 46), (255, 255, 255), 680)
    a = o
    o = base(.28); d = ImageDraw.Draw(o); logo(o, 50, 3)
    centred(d, 310, "Happy new year!", ImageFont.truetype(LOBSTER, 92), (255, 196, 84))
    y = 462; k, v = ImageFont.truetype(SANS, 30), ImageFont.truetype(SANS, 30)
    for name, what in (("Song", "Auld Lang Syne, words by Robert Burns"), ("Voice", "Ruth Golding, for LibriVox"),
                       ("Orchestra", "VSCO 2 CE, Versilian Studios"), ("Bagpipe", "IowaSpaceWizard"),
                       ("Closing words", "Alba, University of Edinburgh (CC BY 4.0), by Piper"), ("Fireworks' sound", "rubberduck"),
                       ("Picture mode", "Upic, by Aleksi Eeben"), ("Made by", "Xander Mol, with Claude (Anthropic)")):
        d.text((820 - d.textlength(name, font=k), y), name, font=k, fill=(132, 197, 204)); d.text((860, y), what, font=v, fill=(255, 255, 255)); y += 50
    centred(d, 910, "github.com/xahmol/newyear2027", ImageFont.truetype(SANS, 42), (178, 236, 145))
    centred(d, 985, "IDreamtIn8Bits.com", ImageFont.truetype(SANS, 34), (255, 255, 255))
    return a, o

if sys.argv[1] == "cards":
    for p, n in zip(cards(), ("title", "closing")): p.save("build/video/%s.png" % n)
    sys.exit()
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 266.0
silent, wav = "build/video/silent.mp4", "build/video/sound.wav"
def encoder(size, out, scale):
    return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", size, "-r", "50", "-i", "-",
                             "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-g", "100", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                             "-vf", scale + ",scale=out_color_matrix=bt709", out], stdin=subprocess.PIPE)
def still(p, secs, out):
    e = encoder("1920x1080", out, "null"); a = np.array(p).astype(np.float32); n = round(secs * 50); f = round(FADE * 50)
    for i in range(n): e.stdin.write((a * min(1, (i + 1) / f, (n - i) / f)).astype(np.uint8).tobytes())
    e.stdin.close(); return e
parts = ["build/video/part%d.mp4" % i for i in range(3)]
title, closing = cards(); jobs = [still(title, TITLE, parts[0]), still(closing, CLOSE, parts[2])]
enc = encoder("480x270", parts[1], "scale=1920:1080:flags=neighbor")
start = checks = shown = None; black = False; want = 1 << 30; n = lost = 0
for t, number, px, pal in frames(sys.argv[1]):
    if start is None:                   # after the reset (black) BASIC's screen: blue in a light blue border
        black |= not px.any()
        if not black: continue
        if (px[120:200, 60:320] == 6).mean() < .95 or (px[100:200, :24] == 14).mean() < .95: continue
        start, last = t, number - 1
    if checks is None and (px[120:200] == 0).mean() > .5: checks = n
    # the web address's white dots and the tower: the picture is there
    if checks is not None and shown is None and (px[110:120, 50:200] == 5).sum() > 300 and (px[100:140, 275:300] == 3).sum() > 200:
        shown = n; want = n + round(seconds * 50)
    gap = (number - last - 1) & 0xffff; lost += gap; last = number
    small = np.zeros((270, 480, 3), np.uint8); small[7:263, 48:432] = np.asarray(pal, np.uint8)[px[9:265]]
    l = min(1, (n + 1) / 25, max(0, (want - n) / 75))
    if l < 1: small = (small * l).astype(np.uint8)
    for _ in range(gap + 1): enc.stdin.write(small.tobytes()); n += 1
    if n >= want: break
enc.stdin.close()
for e in jobs + [enc]: assert e.wait() == 0
assert shown is not None, "the picture did not come"
print("after the title: start screen 0, checks %.1f, picture %.1f s; in the video + %.1f" % (checks / 50, shown / 50, TITLE))
open("build/video/parts.txt", "w").write("".join("file part%d.mp4\n" % i for i in range(3)))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-i", "build/video/parts.txt", "-c", "copy", silent], check=True)
first, s, gone = sound(sys.argv[1]); at = round((start - first) * 47983); assert at >= 0; m = round(n / PAL_HZ * 47983)
s = s[at:at + m]
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", "47983", "-ac", "2", "-i", "-", "-af",
                "asetrate=%d,aresample=48000,afade=t=out:st=%f:d=1.5,adelay=%d:all=1,apad=pad_dur=%f" % (round(47983 * 50 / PAL_HZ), n / 50 - 1.5, TITLE * 1000, CLOSE), wav], input=s.tobytes(), check=True)
r = subprocess.run(["ffmpeg", "-i", wav, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]
i = float(r.split("I:")[1].split()[0]); peak = float(r.split("Peak:")[1].split()[0]); gain = min(-15 - i, -1.2 - peak)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", silent, "-i", wav, "-af", "volume=%.2fdB" % gain, "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", sys.argv[2]], check=True)
print("card %d frames, filled %d; sound packets lost %d; loudness %.1f LUFS, peak %.1f, gain %.1f dB" % (n, lost, gone, i, peak, gain))

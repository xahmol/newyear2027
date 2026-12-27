#!/usr/bin/env python3
"""Compose assets/auldlang.mod: "Auld Lang Syne" (traditional melody) as a slow,
atmospheric four-channel ProTracker MOD. The piano, chimes and wind are
computed here; the voice and the orchestra are recordings (below).

Channels: 0 the melody, 1 and 2 the chords in turn (so that each fades out under
the next), 3 the melody's echo, chimes and wind.
Vocals: Ruth Golding singing for LibriVox (2009, public domain; assets/voice/
SOURCE.txt), at her own pitch and in her own time: the music is tuned to her
(TUNING) and the tempo follows her bar by bar. Two bars a sample, on channels 0
and 3 in turn, with a hall.
The orchestra: VSCO 2 CE's recordings (CC0). The last words: Piper's Alba.
Usage: mkmusic.py OUT.mod VOICE.wav ALIGN.json ORCHESTRA.npz WORDS.wav PIPES
PIPES: a bagpipe's notes and drones (CC0, assets/pipes/SOURCE.txt)
"""
import json
import os
import random
import struct
import subprocess
import sys
import wave

import numpy as np

PAL = 7093789.2 / 2                     # period -> bytes a second
PERIODS = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453]
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "Bb": 10, "B": 11}
rng = np.random.default_rng(2027)
rnd = random.Random(2027)
BPM = 84
# SIDE=L or R in the environment: one side of a stereo mix, the instruments at
# their places on a stage and a hall of its own; without it, everything mono.
SIDE = os.environ.get("SIDE", "")
hall = np.random.default_rng({"": 2027, "L": 71, "R": 72}[SIDE])
STAGE = {"violin": -.65, "violin2": -.3, "viola": .2, "cello": .5, "bass": .65, "horn": -.35,
         "clarinet": .3, "flute": .05, "harp": -.75, "timpani": .4}
TUNING = 2 ** ((3 + .17) / 12)           # F major here sounds as the singer's A flat


def semis(note):
    return NAMES[note[:-1]] + 12 * int(note[-1])


def period(note):
    n = semis(note) - 12
    return PERIODS[n % 12] >> (n // 12)


def hz(note):
    """Concert pitch: MOD octave 2's C is middle C here."""
    return TUNING * 261.63 * 2 ** ((semis(note) - 24) / 12)


def reverb(x, rate, seconds, wet, dark):
    """A hall: the sound with noise that dies away, darker as it goes."""
    n = int(rate * seconds)
    t = np.arange(n) / rate
    ir = hall.normal(size=n) * np.exp(-t * 6.9 / seconds)
    ir *= np.minimum(1, t / .02)
    f = np.fft.rfft(ir)
    f *= 1 / (1 + (np.fft.rfftfreq(n, 1 / rate) / dark) ** 2)
    ir = np.fft.irfft(f, n)
    ir /= np.sqrt((ir ** 2).sum())
    size = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)
    dry = np.concatenate([x, np.zeros(n)])
    return dry + wet * y


def pack(x, peak=124, fade=.25):
    n = len(x) // 2 * 2
    x = x[:n].copy()
    k = int(n * fade)
    x[-k:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, k))
    x = x / np.abs(x).max() * peak
    out = np.clip(np.round(x + rng.triangular(-.6, 0, .6, n)), -127, 127).astype(np.int8)
    out[:2] = 0
    return out.tobytes()


def piano(seconds, rate, note):
    """A felt piano: soft hammer, two strings a little apart, a long hall."""
    n = int(seconds * rate)
    t = np.arange(n) / rate
    f0, y = hz(note), np.zeros(n)
    for det in (-.6, .7):
        for h in range(1, 10):
            f = f0 * 2 ** (det / 1200) * h * np.sqrt(1 + .0004 * h * h)
            if f > rate * .45:
                break
            y += np.sin(2 * np.pi * f * t + rng.uniform(0, .4)) * h ** -1.9 * (.7 * np.exp(-t * (1.6 + .8 * h)) + .3 * np.exp(-t * (.5 + .25 * h)))
    thump = rng.normal(size=n) * np.exp(-t * 90)
    thump = np.convolve(thump, np.ones(9) / 9, "same") * .10
    return (y + thump) * np.minimum(1, t / .006)


def resample(x, a, b):
    n = int(len(x) * b / a)
    f = np.fft.rfft(x)[:n // 2 + 1]
    f = np.pad(f, (0, n // 2 + 1 - len(f)))
    return np.fft.irfft(f, n) * n / len(x)


ORCH = {}
for key, data in np.load(sys.argv[4]).items():      # real instruments: tools/getorchestra.py
    name, midi = key.split("/")
    if float(midi) > 20 and key not in ("horn/59.55", "harp/67.10") and not (name == "horn" and abs(float(midi) - 59.6) < .1) and not (name == "harp" and 67 <= float(midi) < 67.3):
        ORCH.setdefault(name, []).append((float(midi), data))


def play(name, note, seconds, rate, down=0, start=.12):
    """A note of a real instrument, from the recording nearest in pitch; start:
    the level (of its loudest) at which it begins."""
    midi = 69 + 12 * np.log2(hz(note) / 440) - down
    got, data = min(ORCH[name], key=lambda q: abs(q[0] - midi))
    env = np.sqrt(np.convolve(data ** 2, np.ones(441) / 441, "same"))
    first = int(np.argmax(env > start * env.max()))
    x = resample(data[first:].astype(float), 22050 * 2 ** ((midi - got) / 12), rate)
    n = int(seconds * rate)
    x = np.pad(x, (0, max(0, n - len(x))))[:n]
    k = int(.012 * rate)
    x[:k] *= np.linspace(0, 1, k)
    return x / (np.sqrt(np.mean(x[:int(2.5 * rate)] ** 2)) + 1e-9)


def orchestra(bass, chord, seconds, rate, full):
    """bass, then the chord from low to high, set for the orchestra; full: with
    horns, woodwinds and timpani."""
    up = lambda note, k=1: note[:-1] + str(int(note[-1]) + k)
    n = int(seconds * rate)
    late = lambda x, t: np.concatenate([np.zeros(int(t * rate)), x])[:n]
    
    def q(name, note, t=0, place=None, **k):
        """The note for both sides: a row each."""
        a = (STAGE[place or name] + 1) * np.pi / 4
        x = play(name, note, seconds, rate, **k)
        far = .0005 * STAGE[place or name]              # (the farther ear hears it later)
        return np.stack([np.cos(a) * late(x, t + max(0, far)), np.sin(a) * late(x, t + max(0, -far))]) * 2 ** .5

    y = .5 * q("bass", bass, down=12) + .6 * q("cello", bass, .01)
    y += .36 * q("cello", chord[0], .02) + .38 * q("viola", chord[1], .015) + .3 * q("viola", chord[2], .03)
    y += .34 * q("violin", chord[2], .01, "violin2") + .42 * q("violin", chord[3], .02)
    for k, note in enumerate([up(bass)] + chord + [up(c) for c in chord[1:]]):      # the harp, rolled upwards
        y += (.30 - .015 * k) * q("harp", note, k * .07)
    if full:
        y += .36 * q("violin", up(chord[1]), 0, "violin2") + .42 * q("violin", up(chord[3]), .02)
        y += .46 * q("horn", chord[0], .02) + .42 * q("horn", chord[1], .03)
        y += .22 * q("clarinet", chord[3], .04) + .24 * q("flute", up(chord[3]), .05)
        y += .42 * q("timpani", bass if semis(bass) >= 5 else up(bass), down=0)
    hold = seconds - 1.1
    t = np.arange(n) / rate
    return y * np.where(t < hold, 1, np.exp(-np.clip(t - hold, 0, None) * 2.6))


def chimes(rate):
    out = np.zeros(int(rate * 3))
    for _ in range(9):
        at, f = rng.uniform(0, 1.2), hz(rnd.choice(["C2", "F2", "G2", "A2", "C3"])) * 4
        t = np.arange(len(out)) / rate - at
        out += np.where(t > 0, np.exp(-np.clip(t, 0, None) * 3.5), 0) * (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 1.51 * t)) * rng.uniform(.3, 1) * {"": 1, "L": 1 - _ / 9, "R": (_ + 1) / 9}[SIDE]
    return out


def wind(rate, seconds):
    n = int(rate * seconds)
    f = np.fft.rfftfreq(n, 1 / rate)
    x = np.fft.irfft(np.fft.rfft(hall.normal(size=n)) * np.exp(-((f - 420) / 230) ** 2), n)
    t = np.arange(n) / rate
    return x * np.sin(np.pi * t / seconds) ** 2 * (1 + .4 * np.sin(2 * np.pi * .37 * t))


R1 = PAL / 428                          # played as C2
R2 = PAL / 254                          # played as A2
R3 = PAL / 214                          # played as C3
SMP, INDEX = [], {}


def sample(key, name, data, vol):
    assert len(name) <= 22, name
    INDEX[key] = len(SMP) + 1
    SMP.append((name, data, vol))


TEXTS = iter(["happy new year 2027", "from idi8b", "", "auld lang syne (trad.)", "all sounds computed,", "none taken", "www.idreamtin8bits.com"])
SCORE = {                               # bass; the chord from low to high
    "F": ("F0", ["F1", "A1", "C2", "F2"]),
    "Csus": ("C1", ["G1", "Bb1", "C2", "E2"]),
    "Dm": ("D1", ["F1", "A1", "D2", "F2"]),
    "Bb": ("Bb0", ["F1", "Bb1", "D2", "F2"]),
    "FA": ("A0", ["F1", "A1", "C2", "F2"]),
    "Gm": ("G0", ["G1", "Bb1", "D2", "G2"]),
    "C": ("C1", ["G1", "Bb1", "E2", "G2"]),
}
for full in (0, 1):
    for key, (bass, chord) in SCORE.items():
        seconds = 3.2 if key in ("Gm", "C") else 5
        both = orchestra(bass, chord, seconds, R3, full)
        one = both.mean(0) if not SIDE else both["LR".index(SIDE)]
        x = reverb(one, R3, 2.2, .55, 3600)
        k = np.abs(one).max() / max(np.abs(b).max() for b in both) if SIDE else 1    # (keeps the sides' balance)
        sample(key + "+" * full, next(TEXTS, ""), pack(x[:int(R3 * (seconds + .9))], (124 if full else 96) * k), 40)
PIPE = {}                               # the chanter's notes: steady part and pitch


def clip(name):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "%s/%s.mp3" % (sys.argv[6], name), "-ac", "1", "-ar", "44100", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def pitch(x, near, rate=44100):
    """The fundamental near a frequency, from its first four overtones."""
    f = np.abs(np.fft.rfft(x[:rate * 2] * np.hanning(len(x[:rate * 2])), 2 ** 20))
    c = near * 2 ** (np.arange(-150, 151) / 1200)
    score = sum(np.interp(c * h, np.arange(len(f)) * rate / 2 ** 20, f) / f.max() for h in (1, 2, 3, 4))
    return c[score.argmax()]


LOWA = 489.0
for name, ratio in (("lowG", 8 / 9), ("lowA", 1), ("B", 9 / 8), ("C", 5 / 4), ("D", 4 / 3), ("E", 3 / 2), ("F", 5 / 3), ("highG", 16 / 9), ("highA", 2)):
    x = clip(name)[int(.8 * 44100):int(3.6 * 44100)]
    PIPE[name] = (x / np.sqrt(np.mean(x ** 2)), pitch(x, LOWA * ratio))
    print("pipes %-6s %.1f Hz (%.0f cents from the scale)" % (name, PIPE[name][1], 1200 * np.log2(PIPE[name][1] / LOWA / ratio)))
# our F is the pipes' low A; the two notes below their scale come from low G
FINGER = {"C2": "lowG", "D2": "lowG", "F2": "lowA", "G2": "B", "A2": "C", "C3": "E", "D3": "F"}
PRATE = PAL / 160                       # played as F3
SHIFT = hz("F2") / LOWA


def blown(name, seconds, f=None):
    x, f0 = PIPE[name]
    n = int(seconds * PRATE) + 1
    y = resample(x, 44100 * (f / f0 if f else SHIFT), PRATE)
    at = rng.integers(0, max(1, len(y) - n)) if len(y) > n else 0
    return np.pad(y[at:at + n], (0, max(0, n - len(y))), "wrap")


def bagpipes(tune):
    """The tune as a piper plays it: no gaps, the notes parted by grace notes,
    the drones below."""
    beat = 60 / BPM
    notes = [(w[:2], float(w[2:])) for w in tune.split()]
    total = sum(b for _, b in notes)
    n = int((total * beat + 3) * PRATE)
    y, at = np.zeros(n), 0.0
    k5 = int(.004 * PRATE)

    def lay(x, t):
        x = x.copy()
        x[:k5] *= np.linspace(0, 1, k5)
        x[-k5:] *= np.linspace(1, 0, k5)
        i = int(t * PRATE)
        y[i:i + len(x)] += x

    before = None
    for i, (note, b) in enumerate(notes):
        long_ = b * beat
        grace = ["highG"] if at % 1 == 0 else ["E"] if note not in ("C3", "D3") else []
        if at % 4 == 1 and i and note != "D3":
            grace = ["highG", "D", "E"]                     # a doubling on the bar
        if note == before and not grace:
            grace = ["lowG"]
        t = at * beat
        for g in grace[:3]:
            lay(blown(g, .038), t)
            t += .034
            if len(grace) > 1:
                lay(blown(FINGER[note], .034, hz(note)) * .9, t)
                t += .03
        lay(blown(FINGER[note], at * beat + long_ - t + .004, hz(note)), t)
        at += b
        before = note
    d = clip("drones")[int({"": 3, "L": 3, "R": 6.5}[SIDE] * 44100):int(26 * 44100)]     # (wide)
    d = resample(d / np.sqrt(np.mean(d ** 2)), 44100 * SHIFT, PRATE)
    m = int(total * beat * PRATE)
    fade = int(.5 * PRATE)
    while len(d) < m:                                       # (the seam faded over)
        joint = d[-fade:] * np.linspace(1, 0, fade) + d[fade:2 * fade] * np.linspace(0, 1, fade)
        d = np.concatenate([d[:-fade], joint, d[2 * fade:]])
    d = d[:m]
    d[:fade] *= np.linspace(0, 1, fade) ** 1.5
    d[-k5 * 12:] *= np.linspace(1, 0, k5 * 12)
    y[:m] += .5 * d
    return reverb(y, PRATE, 2.2, .3, 4500)[:n], total * beat


PTUNE = "C21 F21.5 F2.5 F21 A21 G21.5 F2.5 G21 A21 F21.5 F2.5 A21 C31 D33 D31 C31.5 A2.5 A21 F21 G21.5 F2.5 G21 A2.5 G2.5 F21.5 D2.5 D21 C21 F22.5"
y, sounding = bagpipes(PTUNE)
loud = np.abs(y).max() * .72
y = np.tanh(y / loud * .8) / .8         # (evener)
for k in range(4):                      # two bars each, a beat before the bar
    a = int(k * 8 * 60 / BPM * PRATE)
    b = int((k + 1) * 8 * 60 / BPM * PRATE) if k < 3 else a + 130900
    x = y[a:b + (int(.012 * PRATE) if k < 3 else 0)].copy()
    m = int(.012 * PRATE)
    if k:
        x[:m] *= np.linspace(0, 1, m)
    if k < 3:
        x[-m:] *= np.linspace(1, 0, m)
    sample("pipes%d" % k, "", pack(x, 124 * np.abs(x).max() / np.abs(y).max(), fade=.001 if k < 3 else .12), 48)
sample("piano", "", pack(reverb(piano(2.4, R2, "A2"), R2, 2.2, .55, 2200)[:int(R2 * 3.4)], fade=.4), 52)
sample("chimes", "", pack(reverb(chimes(R3), R3, 2, .7, 5000)[:int(R3 * 3)], fade=.5), 9)
sample("wind", "", pack(wind(R1, 6)), 13)

w = wave.open(sys.argv[2])
VRATE = w.getframerate()
VOICE = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.
ALIGN = json.load(open(sys.argv[3]))
BARS = [t for b, t in zip(ALIGN["beats"], ALIGN["t"]) if (b - 1) % 4 == 0]   # 16 bars
BARS.append(BARS[-1] + 3.1)
TEMPO, CUT, now = [], [], BARS[0]
for b in range(16):                     # whole BPMs; what one bar misses the next makes up
    TEMPO.append(int(round(240 / (BARS[b + 1] - now))))
    now += 240 / TEMPO[-1]


def level_at(t):
    return np.sqrt(np.mean(VOICE[int((t - .03) * VRATE):int((t + .03) * VRATE)] ** 2))


for k in range(8):                      # a phrase begins at the quietest row before its pick-up
    row = 15 / (TEMPO[2 * k - 1] if k else BPM)
    n = min((4, 5, 6, 7), key=lambda n: level_at(BARS[2 * k] - n * row) + (.05 if BARS[2 * k] - n * row > ALIGN["t"][ALIGN["beats"].index(8 * k)] - .04 else 0))
    CUT.append((n, BARS[2 * k] - n * row))
CUT.append((0, BARS[16]))


def vocal(k):
    a, b = int(CUT[k][1] * VRATE), int((CUT[k + 1][1] + .02) * VRATE)
    x = VOICE[a:b] - VOICE[a:b].mean()
    n = int(.02 * VRATE)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    x = resample(x, VRATE, R3) / VLEVEL
    x = np.tanh(x * .5) / .5                                                # (evener)
    y = reverb(x, R3, 2.6, .38, 3200)
    return y[:min(len(x) + int(.9 * R3), 131000)]


voiced = VOICE[int(BARS[0] * VRATE):int(BARS[16] * VRATE)]
VLEVEL = np.sqrt(np.mean(voiced ** 2)) * 1.6
lines = [vocal(k) for k in range(8)]
loudest = max(np.abs(y).max() for y in lines)
for n, y in enumerate(lines):
    sample("v%d" % n, "", pack(y, 124 * np.abs(y).max() / loudest, fade=.8 * R3 / len(y)), 64)

w = wave.open(sys.argv[5])               # the last words
x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.
x = resample(x, w.getframerate(), R3)
sample("words", "", pack(reverb(x, R3, 2.4, .22, 3200)[:len(x) + int(1.6 * R3)], fade=.3), 64)

# the melody: note, beats; one bar a line; the pick-up is the last beat of the bar before
VERSE = """F2 1.5 F2 .5 F2 1 A2 1
G2 1.5 F2 .5 G2 1 A2 1
F2 1.5 F2 .5 A2 1 C3 1
D3 3 D3 1
C3 1.5 A2 .5 A2 1 F2 1
G2 1.5 F2 .5 G2 1 A2 .5 G2 .5
F2 1.5 D2 .5 D2 1 C2 1
F2 3 D3 1""".split("\n")
CHORUS = """C3 1.5 A2 .5 A2 1 F2 1
G2 1.5 F2 .5 G2 1 D3 1
C3 1.5 A2 .5 A2 1 C3 1
D3 3 F3 1
C3 1.5 A2 .5 A2 1 F2 1
G2 1.5 F2 .5 G2 1 A2 .5 G2 .5
F2 1.5 D2 .5 D2 1 C2 1
F2 3 C2 1""".split("\n")
HARMONY = ["F", "Csus", "Dm", "Bb", "FA", ("Gm", "C"), ("Bb", "C"), "F"]
side = 0


def empty():
    return [[(0, 0, 0, 0)] * 4 for _ in range(64)]


NAMES3 = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
NAMES.update({"Db": 1, "Eb": 3, "Gb": 6, "Ab": 8})


def put(p, row, ch, note, smp, vol=None):
    p[row][ch] = (period(note), INDEX[smp], *((0xC, vol) if vol is not None else (0, 0)))


def chords(p, bar, names, vol, full=0):
    global side
    names = names if isinstance(names, tuple) else (names,)
    for k, name in enumerate(names):
        put(p, bar * 16 + k * 8, 1 + side, "C3", name + "+" * full, vol)
        side ^= 1


def section(lines, smp, level, sky, full=0):
    """level: the melody's volume; the echo comes three rows later."""
    pats = [empty(), empty()]
    last = None
    for b, line in enumerate(lines):
        p, bar = pats[b // 4], b % 4
        chords(p, bar, HARMONY[b], 24 + sky, full)
        w, at = line.split(), 0.0
        for k, (note, beats) in enumerate(zip(w[::2], w[1::2])):
            row = bar * 16 + int(at * 4)
            accent = (4 if at == 0 else 2 if at == 2 else -5 if beats == ".5" else 0)
            swell = [0, 1, 4, 7, 5, 3, 1, -2][b]
            v = max(8, min(64, level + accent + swell + rnd.randint(-3, 3)))
            put(p, row, 0, note, smp, v)
            q, r = pats[b // 4], row + 3
            if r > 63:
                q, r = (pats[1], r - 64) if b < 4 else (None, 0)
            if q and float(beats) >= 1:
                put(q, r, 3, note, "piano", v * {"": 30, "L": 14, "R": 44}[SIDE] // 100)
            last = note
            at += float(beats)
    for p, row in ((pats[0], 56), (pats[1], 44)):
        put(p, row, 3, "C3", "chimes", 7 + sky // 2)
    return pats


def tempo(p, row, bpm):
    ch = next(c for c in (2, 1, 3, 0) if p[row][c][2] == 0)
    p[row][ch] = p[row][ch][:2] + (0xF, bpm)


def vocals(before, first, sky):
    """Two patterns with the phrases first ... first + 3, each from its CUT row in
    the bar before (the first one's in the pattern before)."""
    pats = [empty(), empty()]
    for b in range(8):
        full = int(first > 0 or b in (3, 4))
        chords(pats[b // 4], b % 4, HARMONY[b], 24 + (sky - 5) * full + (0, 0, 1, 2, 2, 2, 1, 0)[b], full)
        tempo(pats[b // 4], b % 4 * 16, TEMPO[2 * first + b])
    for k in range(4):
        q, end = ((before, 64), (pats[0], 32), (pats[0], 64), (pats[1], 32))[k]
        row, ch = end - CUT[first + k][0], 0 if (first + k) % 2 == 0 else 3
        for x in range(row, 64):
            if q[x][ch][2] != 0xF:
                q[x][ch] = (0, 0, 0, 0)
        put(q, row, ch, "C3", "v%d" % (first + k))
    return pats


intro = empty()
put(intro, 0, 3, "C2", "wind", 16)
for b, c in enumerate(("F", "Bb", "Dm", "Csus")):
    chords(intro, b, c, (20, 26, 30, 34)[b])
for row, note, v in ((20, "C3", 20), (28, "A2", 17), (36, "F2", 22), (46, "G2", 18)):
    put(intro, row, 0, note, "piano", v)
    put(intro, row + 3, 3, note, "piano", v * {"": 33, "L": 15, "R": 50}[SIDE] // 100)
put(intro, 56, 3, "C3", "chimes", 8)
put(intro, 60, 0, "C2", "piano", 34)
intro[0][0] = (0, 0, 0xF, BPM)

outro = empty()
for b, c in enumerate(("Bb", "FA", "Csus", "F")):
    chords(outro, b, c, (36, 32, 28, 26)[b], int(b == 0))
for row, note, v in ((4, "D3", 24), (8, "C3", 22), (20, "A2", 20), (28, "F2", 18), (36, "G2", 17), (48, "F2", 20), (52, "C3", 12), (56, "F3", 9)):
    put(outro, row, 0, note, "piano", v)
    if row + 3 < 64 and outro[row + 3][3][0] == 0:
        put(outro, row + 3, 3, note, "piano", v * {"": 33, "L": 15, "R": 50}[SIDE] // 100)
for row, bpm in ((32, BPM - 5), (40, BPM - 9), (48, BPM - 14)):
    ch = next(c for c in (3, 0) if outro[row][c][2] == 0)
    outro[row][ch] = outro[row][ch][:2] + (0xF, bpm)
put(outro, 60, 3, "C2", "wind", 12)

first = section(VERSE, "piano", 27, -4)
first[1][60][0] = (0, 0, 0, 0)          # (the pick-up is sung)
verse = vocals(first[1], 0, 0)
chorus = vocals(verse[1], 4, 3)
tempo(chorus[1], 60, BPM)               # the pipes begin on the pick-up
end = empty()                           # the last chord, the words over it, chimes
chords(end, 0, "F", 34, 1)
for row in range(3, 9):                 # (gives way to the words)
    end[row][1 + (side ^ 1)] = (0, 0, 0xC, 34 - 3 * (row - 2))
tempo(end, 0, 60)
put(end, 7, 0, "C3", "words")
put(end, 24, 3, "C3", "chimes", 9)
end[43][3] = (0, 0, 0xD, 0)
last = [empty(), empty()]
for b in range(8):
    chords(last[b // 4], b % 4, HARMONY[b], 30 + (0, 0, 1, 3, 4, 3, 1, 0)[b], 1)
for q, row, ch, k in ((chorus[1], 60, 0, 0), (last[0], 28, 3, 1), (last[0], 60, 0, 2), (last[1], 28, 3, 3)):
    for x in range(row, 64):
        if q[x][ch][2] != 0xF:
            q[x][ch] = (0, 0, 0, 0)
    q[row][ch] = (160, INDEX["pipes%d" % k], 0, 0)
patterns = [intro] + first + verse + chorus + last + [outro, end]
order = list(range(len(patterns)))
out = b"auld lang syne 2027".ljust(20, b"\0")
for i in range(31):
    name, data, vol = SMP[i] if i < len(SMP) else ("", b"", 0)
    out += name.encode().ljust(22, b"\0") + struct.pack(">HBBHH", len(data) // 2, 0, vol, 0, 1)
out += bytes([len(order), 127]) + bytes(order).ljust(128, b"\0") + b"M.K."
for p in patterns:
    for r in p:
        for per, smp, fx, par in r:
            out += bytes([smp & 0xF0 | per >> 8, per & 255, (smp & 15) << 4 | fx, par])
out += b"".join(s[1] for s in SMP)
open(sys.argv[1], "wb").write(out)
print("tempo", TEMPO, "cuts", [c[0] for c in CUT], "level at the cuts", ["%.4f" % level_at(c[1]) for c in CUT[:8]])
print("%d bytes, %d patterns, longest sample %d" % (len(out), len(patterns), max(len(s[1]) for s in SMP)))

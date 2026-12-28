"""Reads record.py's file: frames in their real colours, and the sound."""
import struct
import numpy as np
def packets(path):
    with open(path, "rb", 1 << 22) as f:
        while True:
            h = f.read(11)
            if len(h) < 11: return
            t, kind, n = struct.unpack("<dBH", h); yield t, kind, f.read(n)
def frames(path):
    """(time, frame number, 272 x 384 colour numbers, palette 16 x 3) for each whole frame"""
    pal = np.zeros((16, 3), np.uint8); now, lines, start = None, 0, 0; buf = np.zeros((272, 192), np.uint8)
    for t, kind, d in packets(path):
        if kind: continue
        if d[10] == 1: pal = np.frombuffer(d, np.uint8, 48, 12).reshape(16, 3); continue
        _, frame, line = struct.unpack_from("<HHH", d); y = line & 0x7fff
        if frame != now: now, lines, start = frame, 0, t; first = pal
        buf[y:y + 4] = np.frombuffer(d, np.uint8, 768, 12).reshape(4, 192); lines += 4
        if line & 0x8000 and lines == 272:
            px = np.empty((272, 384), np.uint8); px[:, 0::2] = buf & 15; px[:, 1::2] = buf >> 4
            yield start, frame, px, first
def sound(path):
    """the time of the first packet, 16 bit stereo at 47983 Hz, lost packets filled"""
    first, last, out, lost = None, None, [], 0
    for t, kind, d in packets(path):
        if not kind: continue
        q = struct.unpack_from("<H", d)[0]
        if first is None: first = t
        elif (q - last) & 0xffff != 1:
            gap = min(((q - last) & 0xffff) - 1, 250); lost += gap; out += [out[-1]] * gap
        last = q; out.append(d[2:])
    return first, np.frombuffer(b"".join(out), np.int16).reshape(-1, 2), lost

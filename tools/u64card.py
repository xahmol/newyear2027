#!/usr/bin/env python3
"""Run build/newyear2027.prg on the U64: its sound recorded, a picture of the VIC
stream every few seconds (colour numbers only: the stream does not show palette
changes). The card stays running. The address comes from .env (ULTIP1).
Usage: u64card.py SECONDS OUT.wav PICTURES"""
import os, socket, struct, sys, threading, time, urllib.request, wave
from u64 import HOST
def rest(m, p, data=None):
    q = urllib.request.Request("http://%s%s" % (HOST, p), data=data, method=m)
    if data: q.add_header("Content-Type", "application/octet-stream")
    return urllib.request.urlopen(q, timeout=15).read()
import png
from ultimate import Ultimate
from picture import PAL
COLOURS = PAL[:11] + [(255, 180, 50), (80, 255, 100), (80, 160, 255), (255, 70, 80)] + PAL[15:]    # the fireworks bright
probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); probe.connect((HOST, 80)); me = probe.getsockname()[0]
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)
s.bind(("", 11001)); s.settimeout(1)
got, over = [], time.time() + float(sys.argv[1])
rest("POST", "/v1/runners:run_prg", open("build/newyear2027.prg", "rb").read()); t0 = time.time()
rest("PUT", "/v1/streams/audio:start?ip=%s:11001" % me)
def pictures():
    n = 0
    while time.time() < over - 4:
        try:
            with Ultimate(HOST).video_stream(11002) as st: f = st.frames(1)[0]
            png.write("%s-%05.1f.png" % (sys.argv[3], time.time() - t0), f, COLOURS); n += 1
        except Exception as e: print("picture failed:", e, flush=True)
        time.sleep(5)
    print(n, "pictures", flush=True)
t = threading.Thread(target=pictures); t.start()
try:
    while time.time() < over:
        try: got.append(s.recv(2048))
        except socket.timeout: pass
finally: rest("PUT", "/v1/streams/audio:stop")
t.join()
q = [struct.unpack("<H", p[:2])[0] for p in got]
print("packets", len(got), "gaps", sum(((b - a) & 65535) != 1 for a, b in zip(q, q[1:])), flush=True)
w = wave.open(sys.argv[2], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(47983)
w.writeframes(b"".join(p[2:] for p in got)); w.close()

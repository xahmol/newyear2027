#!/usr/bin/env python3
"""Records the card from the U64: the VIC stream with its palettes (firmware 3.16,
palette=1) and the audio stream, every packet with its time of arrival.
The card is started from the SD card, as a user would.
Usage: record.py SECONDS OUT.raw"""
import os, socket, struct, sys, threading, time, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from u64 import HOST
def put(p): return urllib.request.urlopen(urllib.request.Request("http://%s%s" % (HOST, p), method="PUT"), timeout=15).read()
c = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); c.connect((HOST, 80)); me = c.getsockname()[0]
def listen(group, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 32 << 20)
    s.bind(("", port)); s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(group) + socket.inet_aton(me)); s.settimeout(1)
    return s
out = open(sys.argv[2], "wb", 1 << 22); lock = threading.Lock(); end = time.time() + float(sys.argv[1]); n = [0, 0]
def take(s, kind):
    while time.time() < end:
        try: d, a = s.recvfrom(2048)
        except socket.timeout: continue
        if a[0] == HOST:
            with lock: out.write(struct.pack("<dBH", time.time(), kind, len(d)) + d)
            n[kind] += 1
t = [threading.Thread(target=take, args=(listen("239.0.1.64", 11002), 0)), threading.Thread(target=take, args=(listen("239.0.1.65", 11001), 1))]
for x in t: x.start()
put("/v1/streams/video:start?ip=239.0.1.64:11002&palette=1"); put("/v1/streams/audio:start?ip=239.0.1.65:11001")
put("/v1/runners:run_prg?file=/SD/idi8b/newyear2027/newyear2027.prg")
for x in t: x.join()
for s in ("audio", "video"):
    for again in range(3):
        try: put("/v1/streams/%s:stop" % s); break
        except Exception as e: print("stopping:", e)
out.close(); print("packets: video %d, audio %d" % tuple(n))

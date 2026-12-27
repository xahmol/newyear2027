import os, subprocess, sys, time, urllib.request
from u64 import HOST
PRG = os.environ.get("PRG", "build/measure.prg")
q = urllib.request.Request("http://%s/v1/runners:run_prg" % HOST, data=open(PRG, "rb").read(), method="POST"); q.add_header("Content-Type", "application/octet-stream")
urllib.request.urlopen(q, timeout=15).read(); 
for t in map(int, sys.argv[2:]):
    time.sleep(t)
    b = urllib.request.urlopen("http://%s/v1/machine:readmem?address=%s&length=8" % (HOST, sys.argv[1]), timeout=15).read()
    print("start %d, scroller %d, steps %d, colours %d, palette %d, clean %d; frames over: %d" % tuple(b[:7]), flush=True)

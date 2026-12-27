"""The Ultimate's address and the video stream module, from .env (see .env.example)."""
import os, sys
ENV = {}
for line in open(os.path.join(os.path.dirname(__file__), "..", ".env")):
    if "=" in line and not line.startswith("#"):
        key, value = line.split("=", 1); ENV[key.strip()] = value.strip()
HOST = ENV["ULTIP1"]
sys.path.insert(0, os.path.expanduser(ENV.get("U64_E2E", "")))       # GeoUTools' tests/e2e: ultimate.py, png.py

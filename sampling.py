"""Measure Linux counter deltas rather than treating cumulative counters as rates."""
import argparse
import json
import time
from pathlib import Path

def parse_counters(text):
    return {k:int(v) for k,v in (line.split() for line in text.splitlines())}

def rates(before, after, seconds):
    if seconds <= 0:
        raise ValueError("sample duration must be positive")
    keys = ("pswpin", "pswpout", "pgmajfault", "oom_kill")
    return {k:(after[k]-before[k])/seconds if k in before and k in after
            and after[k]>=before[k] else None for k in keys}

def sample(seconds=2, root=Path("/proc")):
    if seconds <= 0:
        raise ValueError("sample duration must be positive")
    start=time.monotonic()
    before=parse_counters((root/"vmstat").read_text())
    time.sleep(seconds)
    after=parse_counters((root/"vmstat").read_text())
    elapsed=time.monotonic()-start
    return {"elapsed_seconds":elapsed,"events_per_second":rates(before,after,elapsed)}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--seconds",type=float,default=2)
    print(json.dumps(sample(p.parse_args().seconds),indent=2))

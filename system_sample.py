"""Read-only interval measurements of Linux CPU, block and network counters."""
import argparse
import json
import time
from pathlib import Path

def snapshot(root=Path("/proc")):
    cpu = {}
    for line in (root/"stat").read_text().splitlines():
        fields=line.split()
        if fields and fields[0]=="cpu":
            cpu=dict(zip(("user","nice","system","idle","iowait","irq","softirq","steal"),map(int,fields[1:9])))
            break
    disk={}
    for line in (root/"diskstats").read_text().splitlines():
        f=line.split()
        if len(f)>=14:
            disk[f[2]]={"reads":int(f[3]),"read_sectors":int(f[5]),"writes":int(f[7]),"write_sectors":int(f[9]),"io_ms":int(f[12])}
    net={}
    for line in (root/"net/dev").read_text().splitlines()[2:]:
        if ":" not in line:
            continue
        name,values=line.split(":",1)
        f=list(map(int,values.split()))
        net[name.strip()]={"rx_bytes":f[0],"rx_errors":f[2],"rx_dropped":f[3],"tx_bytes":f[8],"tx_errors":f[10],"tx_dropped":f[11]}
    return {"cpu":cpu,"disk":disk,"network":net}

def delta(a,b):
    return b-a if b>=a else None

def compare(before,after,seconds):
    if seconds<=0:
        raise ValueError("duration must be positive")
    cpu={k:delta(before["cpu"][k],v) for k,v in after["cpu"].items() if k in before["cpu"]}
    total=sum(cpu.values()) if cpu and all(v is not None for v in cpu.values()) else 0
    percentages={k:100*v/total for k,v in cpu.items()} if total else {}
    result={"seconds":seconds,"cpu_percent":percentages}
    for category in ("disk","network"):
        result[category]={}
        for name,values in after[category].items():
            if name not in before[category]:
                continue
            metrics={}
            for key,value in values.items():
                previous=before[category][name].get(key)
                d=delta(previous,value) if previous is not None else None
                metrics[key+"_per_second"]=d/seconds if d is not None else None
            result[category][name]=metrics
    return result

def sample(seconds):
    if not 0<seconds<=60:
        raise ValueError("seconds must be between 0 and 60")
    start=time.monotonic()
    before=snapshot()
    time.sleep(seconds)
    after=snapshot()
    return compare(before,after,time.monotonic()-start)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--seconds",type=float,default=2)
    print(json.dumps(sample(p.parse_args().seconds),indent=2))

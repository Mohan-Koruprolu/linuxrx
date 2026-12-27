"""Unified evidence report. No privileged writes and no causal claims."""
import argparse
import json
import math
import time
from pathlib import Path
from linuxrx import collect
from sampling import parse_counters, rates
from system_sample import snapshot, compare

def findings(memory, vm, system):
    result=[]
    avail=memory["available_fraction"]
    swap=[vm.get(k) for k in ("pswpin","pswpout")]
    if avail < .10 and any(v is not None and v>0 for v in swap):
        result.append({"signal":"memory_pressure","evidence":{"available_fraction":avail,"swap_pages_per_second":swap},
                       "next":"Inspect per-process RSS trends, cgroup limits and memory PSI."})
    cpu=system["cpu_percent"]
    if cpu.get("iowait",0)>15:
        result.append({"signal":"io_wait","evidence":{"cpu_iowait_percent":cpu["iowait"]},
                       "next":"Inspect device latency and blocked tasks; iowait is not disk saturation."})
    for interface,m in system["network"].items():
        errors={k:v for k,v in m.items() if ("errors" in k or "dropped" in k) and v is not None and v>0}
        if errors:
            result.append({"signal":"network_errors_or_drops","evidence":{"interface":interface,**errors},
                           "next":"Check driver statistics, link state and packet path."})
    return result

def diagnose(seconds):
    if not math.isfinite(seconds) or not 0<seconds<=60:
        raise ValueError("duration must be between 0 and 60 seconds")
    proc=Path("/proc")
    start=time.monotonic()
    a=snapshot()
    va=parse_counters((proc/"vmstat").read_text())
    time.sleep(seconds)
    b=snapshot()
    vb=parse_counters((proc/"vmstat").read_text())
    elapsed=time.monotonic()-start
    mem=collect()
    vm=rates(va,vb,elapsed)
    system=compare(a,b,elapsed)
    return {"schema_version":1,"sample_seconds":elapsed,"memory":mem,"vm_events_per_second":vm,
            "system":system,"findings":findings(mem,vm,system),
            "limitations":["Thresholds are heuristic, not a diagnosis of root cause.",
                           "Host counters may not represent container resource limits."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds",type=float,default=2)
    a=p.parse_args()
    try:
        print(json.dumps(diagnose(a.seconds),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError) as e:
        p.exit(2,f"diagnostics unavailable: {e}\n")

if __name__=="__main__":
    main()

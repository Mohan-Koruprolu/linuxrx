"""Read-only Linux memory and pressure snapshot."""
import json
from pathlib import Path

def parse_meminfo(text):
    return {line.split(":")[0]: int(line.split(":")[1].split()[0])
            for line in text.splitlines() if ":" in line}

def summarize(m):
    total = m["MemTotal"]
    available = m["MemAvailable"]
    return {"total_kib": total, "available_kib": available,
            "available_fraction": available / total,
            "swap_used_kib": m.get("SwapTotal", 0)-m.get("SwapFree", 0)}

def collect(root=Path("/proc")):
    report = summarize(parse_meminfo((root/"meminfo").read_text()))
    for resource in ("cpu", "memory", "io"):
        p = root/"pressure"/resource
        report[resource+"_psi"] = p.read_text().strip() if p.exists() else None
    return report

if __name__ == "__main__":
    print(json.dumps(collect(), indent=2))

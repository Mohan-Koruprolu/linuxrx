# LinuxRx | Engineering handbook

[Repository](../README.md) · [Memory experiment](experiments.md) · [CI evidence](https://github.com/Mohan-Koruprolu/linuxrx/actions)

**Purpose:** collect trustworthy Linux telemetry, identify symptoms and guide an investigation rather than automatically claim root cause. This AI-assisted lab is a read-only diagnostic CLI plus two independent fault/tracing experiments. It is not a resident agent or automated remediation system.

## 1. Learning map

| Level | Study and demonstrate |
|---|---|
| Beginner | Processes, RAM, virtual memory, swap, CPU, disk and network counters |
| Intermediate | Read procfs, interpret interval deltas, run the CLI and compare evidence |
| Advanced | Follow the Python functions, validate a C defect and interpret scheduler traces |
| Expert | Explain sampling bias, container scope, missing data, false positives and how to improve validation |

### Beginner: how Linux exposes its state

A process sees virtual addresses. The kernel maps pages to physical RAM as required; first access can cause a page fault. A successful malloc does not imply all bytes are resident. RSS is resident memory; virtual size includes mappings not resident. Anonymous pages may be swapped; file-backed cache can often be reclaimed. MemAvailable estimates memory usable without swapping, unlike MemFree. Swap space in use is a stock; swap-in/out per second are activity rates. Neither alone proves thrashing. Major page faults involve I/O, not necessarily swap.

CPU counters represent accumulated time in different execution states, not instantaneous utilization. I/O wait is CPU accounting, not a direct measure of disk latency. PSI (Pressure Stall Information) reports time tasks were stalled by contention. Its some/full values and avg10/60/300 averages provide different views of pressure. Network counters count bytes, errors and drops; retransmissions are a separate TCP metric not currently collected.

## 2. Architecture: what actually runs

```mermaid
flowchart TB
    U["Operator: linuxrx --seconds 2"] --> D["diagnose.py"]
    D --> M["linuxrx.py: memory and PSI"]
    D --> V["sampling.py: VM counter deltas"]
    D --> S["system_sample.py: CPU, disk, network"]
    M --> P["Linux procfs: meminfo and pressure"]
    V --> Q["Linux procfs: vmstat"]
    S --> R["Linux procfs: stat, diskstats, net/dev"]
    M --> F["findings: evidence and next steps"]
    V --> F
    S --> F
    F --> J["Versioned JSON report"]
    L["labs/memory.c"] --> G["Valgrind lab"]
    B["labs/scheduler.bt"] --> T["bpftrace experiment"]
```

The C and eBPF experiments are separate commands, not automatically invoked by the CLI. No data is sent to a remote service.

| File | Responsibility | Interface |
|---|---|---|
| linuxrx.py | Parse meminfo, summarize RAM/swap, read PSI | parse_meminfo, summarize, collect |
| sampling.py | Read vmstat counters and calculate rates | parse_counters, rates, sample |
| system_sample.py | Read aggregate CPU and per-device/interface counters | snapshot, delta, compare, sample |
| diagnose.py | Coordinate snapshots, apply heuristic findings, output JSON | findings, diagnose, main |
| pyproject.toml | Package four Python modules, expose linuxrx command | pip install . |
| labs/memory.c | Compare lost allocations vs free | default / --fixed |
| labs/scheduler.bt | Aggregate sched_switch by outgoing task name | bpftrace script |

### Sampling sequence

```mermaid
sequenceDiagram
    actor O as Operator
    participant D as diagnose
    participant P as procfs
    participant F as Findings
    O->>D: seconds
    D->>D: Validate finite interval
    D->>P: Read counters A and vmstat A
    D->>D: Wait; use monotonic clock
    D->>P: Read counters B and vmstat B
    D->>P: Read memory and PSI snapshot
    D->>D: Calculate rates and CPU percentages
    D->>F: Pass memory, VM and system evidence
    F-->>D: Heuristic findings and next steps
    D-->>O: JSON or diagnostic error
```

**Rate formula:** rate = (counter B - counter A) / elapsed seconds. Example: pswpin rises from 100 to 120 in 2 s = 10 pages/s. Missing or decreasing counters produce null, not a negative rate or a fabricated zero. CPU share is the selected time delta divided by the sum of valid CPU deltas, times 100. The guest CPU fields are excluded to avoid double counting time already included in user/nice. Disk sectors remain sectors; do not label them bytes. Individual disk partitions and parent disks can overlap. Samples are not atomic: proc files are read sequentially, and the memory snapshot is taken after interval collection.

## 3. Intermediate: run and read the report

Use a Linux VM or hosted Ubuntu runner, Python 3.10+. The normal CLI does not require sudo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install .
linuxrx --seconds 2 > report.json
python3 -m json.tool report.json
python3 -m unittest discover -v
```

| Report field | Meaning and units |
|---|---|
| schema_version | JSON schema revision (1) |
| sample_seconds | Measured wall-clock interval, seconds |
| memory.total_kib / available_kib | RAM in KiB |
| memory.available_fraction | Available / total, dimensionless |
| memory.swap_used_kib | SwapTotal - SwapFree, KiB |
| memory.*_psi | Raw PSI text, or null if unavailable |
| vm_events_per_second | pswpin/pswpout in pages/s; pgmajfault and oom_kill in events/s |
| system.cpu_percent | Aggregate CPU state percentages |
| system.disk | Per-device reads, writes, sectors, I/O milliseconds per second |
| system.network | Per-interface byte/error/drop rates |
| findings | Signal, supporting evidence, suggested next check |
| limitations | Caveats carried with the report |

The unified command accepts 0 < seconds <= 60 and rejects non-finite durations. On a read or parsing error it exits 2 with a message. An empty findings list means no current heuristic fired, not that the machine is healthy.

### Diagnostic decision logic

```mermaid
flowchart TD
    A["Collect interval + memory snapshot"] --> B{"Available fraction below 10% AND positive swap activity?"}
    B -->|Yes| C["Memory pressure signal"]
    B -->|No| D["No memory rule"]
    C --> E{"CPU iowait above 15%?"}
    D --> E
    E -->|Yes| F["I/O wait signal"]
    E -->|No| G["Continue"]
    F --> H{"Any interface error/drop rate above zero?"}
    G --> H
    H -->|Yes| I["Network signal"]
    H -->|No| J["No network rule"]
    I --> K["Return all findings and caveats"]
    J --> K
```

Thresholds are simple engineering heuristics, not calibrated alarms. PSI is collected but is not currently part of the memory rule. A major-fault or OOM delta is evidence to examine, not a separate finding rule. The report can emit several signals at once.

## 4. Advanced: investigations and verification

### Memory leak: causal reasoning

```mermaid
flowchart LR
    A["malloc 4 MiB"] --> B["memset touches pages"]
    B --> C{"--fixed?"}
    C -->|No| D["Pointer lost; allocation remains"]
    C -->|Yes| E["free releases allocation"]
    D --> F["Repeat 10 times; max 40 MiB"]
    E --> F
    F --> G["Valgrind checks ownership at exit"]
```

Compile with debugging symbols and no optimization to keep the lab observable. Run the leaky and fixed versions separately in a disposable VM. Valgrind's definite-leak evidence identifies unreachable allocations and their source call site. A successful fixed run does not mean glibc necessarily returns every page to the kernel immediately; allocator caching can keep RSS elevated. RSS growth alone could instead be caching or intentional retention. The OS reclaims process resources at exit; that is not a fix for a long-lived leak.

```bash
cc -O0 -g -Wall -Wextra labs/memory.c -o /tmp/linuxrx-memory
valgrind --leak-check=full --errors-for-leak-kinds=definite --error-exitcode=42 /tmp/linuxrx-memory
valgrind --leak-check=full --errors-for-leak-kinds=definite --error-exitcode=42 /tmp/linuxrx-memory --fixed
```

Expected: leak returns 42, fixed returns 0. The actual [Valgrind workflow](https://github.com/Mohan-Koruprolu/linuxrx/actions/runs/52085007683) passed. Do not use this small lab to claim it caused swap thrashing.

### eBPF scheduler experiment

```mermaid
flowchart LR
    K["Kernel scheduler tracepoint"] --> B["bpftrace attaches eBPF program"]
    B --> M["Map keyed by prev_comm; count()"]
    T["10-second interval"] --> B
    M --> O["Aggregated switch counts at exit"]
```

On a supported disposable Linux host, install bpftrace and run sudo timeout 25s bpftrace labs/scheduler.bt. The kernel verifier checks the program before attachment; aggregation avoids shipping every switch to userspace. prev_comm is a task name, not unique PID. Counts are switch events, not off-CPU duration, CPU utilization or proof of contention. Names may reveal workloads. The [hosted trace](https://github.com/Mohan-Koruprolu/linuxrx/actions/runs/52087616163) passed; portability and overhead remain unmeasured.

### Troubleshooting table

| Symptom | Evidence to inspect next | Do not infer |
|---|---|---|
| Low free RAM | MemAvailable, PSI, vmstat 1, per-process smaps_rollup | Leak from low free alone |
| Slow with low CPU | PSI, blocked tasks, storage latency, network | CPU is irrelevant |
| Swap already used | Interval si/so, memory stalls | Active thrashing |
| High iowait | iostat -xz 1, task state, device topology | Disk is saturated |
| Drops/errors | ip -s link, ss -ti, authorized packet capture | Exact cause from one counter |
| Empty/missing data | Proc mounts, namespace, permissions, counter resets | Healthy system |

### Tests and evidence

Unit tests cover parsing, deltas, resets and heuristic rules; live integration tests exercise procfs; memory lab checks deliberate and corrected behavior; eBPF and clean-install workflows test independent capabilities. [Install smoke](https://github.com/Mohan-Koruprolu/linuxrx/actions/runs/52087813811) passed. Run IDs are historical, not a promise about every future commit.

## 5. Expert: trade-offs, boundaries and interview defense

- **Why procfs instead of shelling out?** Stable textual kernel interfaces reduce dependencies, but optional fields and kernel/platform differences must be handled. This implementation is Linux-only and some required file read failures abort the report.
- **Why monotonic time?** NTP or manual wall-clock adjustments must not distort rates. Sequential reads still introduce skew; precise collectors would timestamp each sample.
- **Why not add all disk utilization?** Partitions, RAID and stacked devices double count I/O. io_ms rates approximate active time for a device, not queue latency.
- **What about containers?** Host counters and namespace-visible counters can differ from the workload's cgroup limits. An expert extension would inspect memory.current, memory.max, memory.events and cgroup PSI at the correct hierarchy.
- **How to prove a leak?** Demonstrate unbounded allocation ownership loss, repeat the same workload with a fix, control allocation/cache effects, and compare a regression test.
- **What is not implemented?** Per-PID trends, TCP retransmissions, latency histograms, OOM/deadlock/FD fault labs, automated remediation, calibrated thresholds and tracing overhead benchmarks. These are design extensions, not features.
- **How to measure overhead?** Baseline a repeatable workload; run collector at multiple intervals; measure CPU, RSS and workload latency distribution; publish kernel version, repetitions and uncertainty.

### Interview practice

1. Why can a machine have high VIRT but modest RSS? Explain lazy mapping and shared/file-backed pages.
2. Given 2 GiB swap used and no new swap I/O, what would you conclude? Historical use only; inspect stalls and interval activity.
3. How can a counter reset mislead an alert? A naive negative delta or wrap creates false rates.
4. Why use regression tests for fault reproduction? They show that the old behavior fails and the corrected behavior satisfies the same condition.
5. How would you support an unfamiliar kernel? Detect capabilities, preserve unavailable values, collect raw evidence and test across Ubuntu versions.

### Demonstrate in a 5-minute review

Run the installed CLI, explain one raw signal and its units, walk through findings, show the failed/fixed C lab, then open the eBPF run. Explain one false-positive risk and propose a test for it.

### References

- [Linux procfs](https://docs.kernel.org/filesystems/proc.html)
- [Linux PSI](https://docs.kernel.org/accounting/psi.html)
- [Linux I/O statistics](https://docs.kernel.org/admin-guide/iostats.html)
- [Valgrind Memcheck](https://valgrind.org/docs/manual/mc-manual.html)
- [bpftrace documentation](https://bpftrace.org/docs/)

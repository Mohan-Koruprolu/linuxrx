# LinuxRx

**[Engineering handbook: beginner to expert, architecture diagrams, runbooks and interview guide](docs/engineering-handbook.md)**

Linux diagnostics for incident triage: collect memory, pressure, swap, CPU, disk and network evidence, then report conservative hypotheses. AI-assisted engineering lab, not a production monitoring agent.

## Quick start (Linux, Python 3.10+)

```sh
python3 diagnose.py --seconds 2
python3 -m unittest discover -v
```

The unified CLI samples cumulative kernel counters over a monotonic interval, correlates memory availability with paging activity, and flags I/O wait and interface errors. Reports include raw evidence, next diagnostic steps, and limitations. Missing/reset counters are not interpreted as zero. Low free memory alone is not treated as a fault.

| Component | Evidence |
|---|---|
| linuxrx.py | /proc/meminfo and PSI snapshot |
| sampling.py | Swap, major faults and OOM counter deltas |
| system_sample.py | CPU time shares, block and network counters |
| diagnose.py | Unified JSON report and conservative findings |
| labs/memory.c | Bounded allocation defect and corrected implementation |
| labs/scheduler.bt | Optional 10-second scheduler trace |

## Failure and recovery

See [memory experiment](docs/experiments.md). The [Valgrind CI run](https://github.com/Mohan-Koruprolu/linuxrx/actions/runs/52085007683) passed, detecting the deliberate leak and checking the corrected program. The [eBPF scheduler trace](https://github.com/Mohan-Koruprolu/linuxrx/actions/runs/52087616163) passed on a hosted Linux runner. The [installable CLI smoke test](https://github.com/Mohan-Koruprolu/linuxrx/actions/runs/52087813811) also passed; install in a virtual environment with `python3 -m pip install .`, then run `linuxrx --seconds 2`.

## Limitations

Host-level counters are not proof of root cause; container limits, device topology and workload characteristics matter. Thresholds are heuristic. Live eBPF portability and overhead are not established. Run deliberate faults only in disposable environments.

[All verification runs](https://github.com/Mohan-Koruprolu/linuxrx/actions)

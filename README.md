# LinuxRx

Read-only Linux system diagnostics and bounded fault-reproduction experiments. AI-assisted engineering portfolio; not a production monitoring agent.

## Run on Linux

```sh
python3 linuxrx.py
python3 sampling.py --seconds 2
python3 system_sample.py --seconds 2
python3 -m unittest discover -v
```

The first command captures memory and pressure-stall information; the second measures swap and major-fault counter deltas; the third measures CPU time shares and per-device disk/network counter rates. Disk sectors are reported as sectors rather than bytes. These signals indicate symptoms, not proven causes.

## Failure lab

```sh
cc -O0 -g -Wall -Wextra labs/memory.c -o /tmp/linuxrx-memory
valgrind --leak-check=full /tmp/linuxrx-memory
valgrind --leak-check=full /tmp/linuxrx-memory --fixed
```

The C lab intentionally leaks at most 40 MiB and contrasts that with explicit release. The optional scheduler experiment is `sudo bpftrace labs/scheduler.bt` on a disposable, supported Linux host with tracing access. It counts scheduler events, not CPU utilization or per-process latency. Review task names before sharing evidence.

## Verification and limitations

[CI and evidence](https://github.com/Mohan-Koruprolu/linuxrx/actions): Python unit/integration tests and the separate Valgrind workflow. New workflows may still be running. eBPF execution and overhead measurements remain unverified. No production readiness claim.

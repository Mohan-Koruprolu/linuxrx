# Memory allocation investigation

Run only in a disposable Linux environment. The C experiment allocates at most 40 MiB.

```sh
cc -O0 -g -Wall -Wextra labs/memory.c -o /tmp/linuxrx-memory
valgrind --leak-check=full --errors-for-leak-kinds=definite --error-exitcode=42 /tmp/linuxrx-memory
valgrind --leak-check=full --errors-for-leak-kinds=definite --error-exitcode=42 /tmp/linuxrx-memory --fixed
python3 sampling.py --seconds 2
```

Expected: the first run reports definite leaks and exits 42; the fixed run exits 0. Record actual output, compiler and Valgrind versions. Swap rates are system-wide and cannot identify the leaking process by themselves. This experiment does not establish swap thrashing.

Remaining: CPU, network and storage collectors; eBPF instrumentation; measured overhead; Ubuntu VM validation.

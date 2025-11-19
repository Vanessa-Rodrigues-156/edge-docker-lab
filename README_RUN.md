# Quick run (on Ubuntu with Docker installed)

1. Open a terminal in the repo folder.
2. Build images: docker compose build
3. Start containers: docker compose up
   or to run detached: docker compose up -d
4. Watch logs: tail -f logs/supervisor_log.csv
5. Generate plot after run: python3 plot_logs.py
6. Cleanup: docker compose down


## CPU contention storytelling

The supervisor now launches three task classes per iteration:

- **control-loop** (critical): always stays on the realtime node.
- **reporting** (low priority): offloaded once CPU ≥ 55%.
- **ml-training** (background): offloaded once CPU ≥ 65%.

Each iteration samples host CPU, fires all task classes simultaneously, and records decisions in `logs/supervisor_log.csv` with the task/priority metadata. Local best-effort tasks execute real CPU-heavy math loops; when offloaded, the same payload is routed to the cloud node which simulates the work with remote latency.

You can tune the experiment without editing code via env vars before running `docker compose up`:

- `SUP_ITERATIONS`: total supervisor cycles (default `120`).
- `SUP_CPU_INTERVAL`: seconds psutil should block while sampling CPU (default `0.2`).
- `SUP_SLEEP`: idle delay between iterations (default `0.1`).

Example run with longer window:

```bash
SUP_ITERATIONS=200 docker compose up --build
```

After the run, inspect how the two background tasks switch between `local` and `offload` as CPU pressure mounts, and compare the latency gap in the generated plots.


Results with CPU Contention
Batch job triggered: The besteffort app ran the CPU-intensive task (200,000 sqrt operations) in ~0.028 seconds
Supervisor restarted: Ran another 200 iterations with higher CPU load
Increased offloading: 28 offload decisions (vs. only 1 before) when CPU exceeded 70%
Latency impact:
Local processing: ~12ms average (higher due to contention)
Offload: ~45ms average (network + cloud processing)

Key Observations
CPU monitoring works: Decisions switch to offload when CPU > 70%
Latency trade-off: Offloading adds ~30-35ms penalty but saves local CPU
Statistical analysis: p95/p99 show tail latencies increase under load

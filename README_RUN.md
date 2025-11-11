# Quick run (on Ubuntu with Docker installed)

1. Open a terminal in the repo folder.
2. Build images: docker compose build
3. Start containers: docker compose up
   or to run detached: docker compose up -d
4. Watch logs: tail -f logs/supervisor_log.csv
5. Generate plot after run: python3 plot_logs.py
6. Cleanup: docker compose down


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

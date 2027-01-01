# Protected API performance on loopback

The frozen linear-v1 service returned correct probabilities for **624 of 624 timed requests**. This local smoke benchmark tests the HTTP path and score consistency. It does not measure prediction quality. No historical outcomes or customer records were used.

| POST route | Rows/request | Concurrent clients | Median ms | P95 ms | P99 ms | Successful requests/s | Error rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| /predict | 1 | 1 | 59.19 | 102.06 | 117.48 | 15.80 | 0/104 |
| /predict | 1 | 8 | 54.80 | 77.36 | 84.10 | 141.13 | 0/104 |
| /explain | 1 | 1 | 50.61 | 68.65 | 78.82 | 18.99 | 0/104 |
| /explain | 1 | 8 | 52.85 | 93.97 | 100.49 | 134.87 | 0/104 |
| /predict/batch | 32 | 1 | 48.79 | 58.62 | 67.94 | 19.83 | 0/104 |
| /predict/batch | 32 | 8 | 57.12 | 76.66 | 95.35 | 128.22 | 0/104 |

## Reproduce

From the repository root after installation, run `python scripts/benchmark_api.py` on Linux. The script opens an ephemeral loopback port, runs one protected Uvicorn worker with a temporary in-memory key and stops it after the experiment. The script pins the artifact digest in the demo report. It raises the local quota to 10,000 requests per minute for the run. The default 120-per-minute policy deliberately limits sustained traffic below these short bursts.

- Environment reported Linux 6.18.64 x86-64, AMD EPYC 9V74, nine logical CPUs visible by affinity, Python 3.12.16, Uvicorn 0.58.0 and HTTPX 0.29.0. CPU affinity does not establish dedicated capacity.
- For each setting, discard 10 warm-ups, then run 104 requests in closed loop using a pooled asynchronous client. Repeat one synthetic input. Count network failures, bad status codes and probability mismatches as errors. Time the client POST through receipt of the response body. Throughput includes response checks. Use nearest-rank percentiles.
- One process launch to first successful readiness check took **1,600.83 ms**, including imports and polling. Server RSS was 46,280 KiB at readiness and 47,088 KiB at the end. The kernel high-water mark at the final sample was 47,088 KiB. Client memory is excluded.
- Separately, 100 warm reads of the linear JSON file with digest verification and schema checks in the client process took **0.0155 ms median**, 0.1939 ms P95 and 0.4473 ms P99. This excludes server startup and cold filesystem costs.

## Interpretation

Concurrency improved observed throughput. Short runs on shared hardware cannot establish capacity or an SLA. Another local benchmark overlapped this run. Scheduling and transport noise can outweigh score computation and explain counterintuitive rankings. For example, an exploratory 400-request run of /predict at concurrency eight observed 64.37 requests/s and 230.74 ms P95. With 104 samples the P99 reflects the second slowest request. Before sizing a service, repeat isolated runs with representative payload diversity, a sustained arrival process, memory sampling over time and the actual gateway and TLS stack.

## Repeat run · 1 January 2027

Same workload and frozen linear artifact on Linux 6.18.64, CPython 3.12.16, AMD EPYC 9V74, nine CPUs in the affinity mask. Shared runner with overlapping development work. All 624 timed requests passed. First readiness took 876.25 ms, RSS went from 46,420 to 47,192 KiB, and peak RSS was 47,192 KiB. Warm verified artifact reads took 0.0167 ms median, 0.0238 ms P95 and 0.0536 ms P99.

| Route | Clients | Median ms | P95 ms | P99 ms | Successes/s |
|---|---:|---:|---:|---:|---:|
| /predict | 1 | 48.0625 | 56.7516 | 63.3323 | 20.36 |
| /predict | 8 | 62.8858 | 87.3863 | 94.4059 | 116.48 |
| /explain | 1 | 49.4877 | 69.1862 | 86.553 | 19.48 |
| /explain | 8 | 65.9397 | 117.2861 | 152.4869 | 104.08 |
| /predict/batch | 1 | 53.8403 | 67.7663 | 72.8853 | 18.01 |
| /predict/batch | 8 | 67.3221 | 154.8787 | 169.7539 | 96.49 |

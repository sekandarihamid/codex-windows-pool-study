# Codex Desktop on Windows · kernel pool and network observations

**Single-host field report · Windows 11 x64 · December 2026**

This repository separates two questions. Did system-wide nonpaged memory tagged `Efsm` grow more slowly after a desktop rollback? Did network interruptions coincide with more error logging? Both patterns appear in these records. The data cannot establish a causal link between them.

**Evidence status** — The rollback and network observations came from a physical host. A controlled online/offline VM experiment has **not** been completed. No synthetic measurements or projected leak rates are included.

## Reproduce the numbers

Download the repository, extract it and run `python analyze.py` with Python 3.10+ on any platform. No dependencies, network access or account required. The script checks row counts and event totals, then prints endpoint changes and CPU utilization. The PNGs are static figures.

## 1 · Same-boot rollback

![Efsm grew by 15.78 MiB before rollback, then continued to rise briefly before flattening](pool.png)

| Interval | Build | Duration | Change | MiB/min |
|---|---|---:|---:|---:|
| Before, two readings | 26.1218.6710.0 | 162 s | +15.783 MiB | 5.8455 |
| Early after rollback | 26.1201.5006.0 | 253 s | +9.072 MiB | 2.1513 |
| Later, nine readings | 26.1201.5006.0 | 3,784 s | +1.009 MiB | 0.0160 |

The early rise matters. Slower growth did not immediately reclaim memory. The later window includes a 31 min 47 s gap. These endpoint rates describe unequal workloads and sampling intervals. They are unsuitable for speedup claims. Storage redirection and local configuration may confound the result.

`pool.csv` includes 37 readings across three boots. Elapsed time resets at the first available reading of each boot. VersionSwitch and SwitchAgain denote two post-rollback series. The plot uses 21 samples from boot 2, starting with new_build. Blank totals were not captured. Never subtract across boots. Efsm is a system-wide kernel pool tag. It does not identify a process, prove encryption activity or demonstrate an unbounded leak.

## 2 · Network profile transitions

![Log marker counts in nine matched ten-minute windows](network.png)

| Matching log lines | Before | After disconnect | After reconnect |
|---|---:|---:|---:|
| ENOTFOUND | 0 | 876 | 12 |
| reconnect | 2 | 585 | 26 |

`network.csv` contains three events on the older build. Match Windows NetworkProfile events 10001 and 10000 to desktop log timestamps in a common time zone. Use half-open ten-minute windows ending at disconnect, starting at disconnect and starting at reconnect. Count each matching line once per marker, ignoring case. Multiple lines may describe one request. Markers can overlap. A profile disconnect does not imply every route failed. Raw logs are private. Only the aggregate arithmetic can be independently verified here.

## 3 · Connected baseline

`baseline.csv` holds 13 samples over about 60 seconds, with a stable set of 21 ChatGPT.exe processes and eight logical CPUs. Aggregate CPU time divided by elapsed time and core count gave 2.96% of machine capacity. Efsm changed by +124,656 bytes. TCP counts exclude loopback. The CPU clock was sampled before the pool and TCP queries. These readings were collected separately from the three interruptions and provide no offline CPU comparison.

## Capture new measurements

Run `py -3 sample.py run01.csv --seconds 600 --interval 5` in a dedicated x64 Windows guest with Codex already running. Use a new filename for each run. The sampler uses the native x64 SystemPoolTagInformation layout and process CPU times. It records elapsed seconds, nonpaged bytes, cumulative tag allocation/free counters, process count and normalized CPU percentage. Counters may wrap. Missing CPU values indicate the first sample or process turnover. Other ChatGPT.exe instances would contaminate the measurement. The sampler stops on missing tag or process access errors. It does not change network settings or collect paths, process IDs, chat content or addresses.

A four-second smoke check on the host returned three samples. This validates the collection path only. The historical CSVs predate this standalone sampler.

## Proposed controlled replication

1. Use clean identical guest snapshots and a synthetic test profile for each signed build. Record OS, RAM, vCPUs, app version and initial virtual NIC state. Do not use production sessions.
2. Warm up for five minutes. Start a continuous 30-minute capture. At 10 minutes disconnect only the guest NIC in the hypervisor. Restore it at 20 minutes. Record actual transition times and verify guest reachability separately.
3. Pair each run with an always-connected control of equal length. Alternate build and control order across at least three pairs. Keep workload fixed. Stop early on memory pressure. Restore the original NIC state and power state after exporting sanitized data.
4. Compare within-run slopes and mean CPU across matched intervals. Report each run and sampling gaps. Use private WPR traces to relate file operations, retry timing and allocation stacks before assigning causality.

## Mitigation and references

A temporary rollback was followed by an automatic update. On supported managed Windows devices, the per-package Store policy **DoNotUpdate** can be set to 1 for the affected package family and restored to 0 to resume updates. Review security releases promptly. This is an update hold, not a kernel fix. No installers or policy-changing scripts are distributed.

- [Upstream discussion](https://github.com/openai/codex/issues/70788)
- [Microsoft per-package policy](https://learn.microsoft.com/en-us/windows/client-management/mdm/enterprisemodernappmanagement-csp)
- [Microsoft PoolMon guidance](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/using-poolmon-to-find-a-kernel-mode-memory-leak)


# Recovered settings

| Series | Expansion and selection | Budget and runtime |
|---|---|---|
| PL-1 | sources.m4 with -DPDK -DBASIC, one named lemma, no CLI ranking | Outer 180 s, derivation 30 s, -N2. No explicit heap limit. |
| §7.5 diagnostic | Five PL-1 theories, no --prove, Tamarin 1.12.0 | Outer 300 s, derivation 180 s, -N4. Five warnings. |
| Table 6 | A–D, diff mode, ranking s, ABCD / DCBA / CADB | 60, 120, 300, 600 s, grace 5 s, derivation 30 s, DFS, -N2 |
| P2-K | all.m4 with -DPDK -DBASIC, reconstructed using M-A1 | 4 h per run, ranking s, DFS, -N1 -M40G -c20 -s |
| P2-T | lemma.m4 with -DCOMPACT_LABELS and both wrappers | 6 h per run, otherwise like P2-K |
| M-A1 | Recovered KEMTLS security theories | 6 h per run |
| M-A2 | Same draft 21 theories as P2-T | 4 h per run |
| Table 7 | A and C, diff mode, rankings s, S, c, C and the rejected p | 300 s, derivation 30 s, DFS, -N2 |
| A2 | Two pilot targets in the baseline and jointly structured reachability theories | CLI S, 600 s outer, 30 s derivation check configured. Four verified results with derivation warnings. |
| A3 plan | 18 sources and 112 reuse targets, jointly structured theory | No CLI ranking override. 600 s per job in the first pass, -N1 -M40G -c20. |
| Table 19 | review_round2 inputs, three selected lemmas per command, five wrapper programs with a shared oracle | GNU time -v, timeout 3600s, no explicit heap override, Tamarin 1.12.0 with changes, Maude 3.4 |
| Table 8 | A and C, selected rankings with per-GC logging | 300 s, derivation 30 s, DFS, -N2 -SFILE |

All four bounded settings use --derivcheck-timeout=30. The GHC heap cap is not an RSS limit. PL-1 source annotations are s, s, unset and c for H1 to H4. Do not impute a single command-line override to those trials. Maude is 3.5.1 in the PL-1 and bounded series. The Table 19 logs report 3.4. The host and the uncommitted Tamarin changes for Table 19 are unknown. Tamarin 1.10.0 reports it as unsupported for 30 PL-1 attempts. Tamarin 1.12.0 reports an accepted version. All 118 helper or security results with a verified target also report a derivation timeout and a failed wellformedness check. The four 251 exits have empty stdout.

The 16 July Day 5.5 record identifies Intel Core i7-13700H, 20 logical CPUs, WSL2 kernel 5.15.153.1, 31 GiB visible RAM and 8 GiB swap. The 21 July battery records 32,717,168 KiB and 8 GiB swap. The 27 July matched runs record 53,465,088 KiB and 12 GiB swap. These are WSL-visible amounts. Confirm the CPU and distribution per historical session. The records do not support one fixed memory setting for every experiment.

See [benchmark audit](benchmark_audit.md) and [evidence coverage](coverage.md). The July ledger labels B1, B2 and B4 refer to P2-K, P2-T and GHC diagnostics. The December revision plan reuses B1, B2 and B4 for different tasks.

The archived PL-1 helper driver uses Python time.monotonic(). The bounded runs have GNU time reports. Treat the measured times and Tamarin's internal processing times as distinct quantities.

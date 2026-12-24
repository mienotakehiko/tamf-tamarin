# Benchmark records for FAC Tables 6, 7 and 8

The 16 July P2-a archive contains the measurements for Table 6. It is distinct from the 300 s Day 5.5 archive. This revision also recovers the individual streams of the complete July 21 battery. See [new sources](additional_inputs.tsv).

| Manuscript target | What the archived material supports |
|---|---|
| Table 6, 48 trials | All 48 trials match the reported outcomes. One RSS median changes when rounded from the original KiB. |
| Section 5.3, limited precomputation | Two command lines, models, status records and streams. Input digests identify A and D. |
| Table 7, 30 attempts | All 30 entries agree between the archived console and summary. All 30 have individual stdout, stderr and timing metadata. |
| Table 8, nine trials | All nine GHC traces, commands, metadata, stdout, stderr and timing reports are available. |

## Recalculate the cells

Run the following commands from the repository root with Python 3.8 or later. They require only the standard library. No command starts Tamarin.

```bash
python3 scripts/check_benchmark.py
python3 scripts/check_benchmark.py --tsv > /tmp/tamf-benchmark.tsv
diff -u docs/benchmark_recalculated.tsv /tmp/tamf-benchmark.tsv
python3 scripts/check_benchmark.py --strict
```

The first check validates the archived file digests, model correspondence, trial keys, reported statuses and metrics. It also parses the individual GC events. The strict check additionally returns exit status 1 while the Table 6 series or individual Table 7 streams are missing. A successful integrity check alone gives no assurance about unrecovered data.

[benchmark_sources.tsv](benchmark_sources.tsv) lists the source archive and member, original SHA-256 values, conversion, repository path and distributed digest. The entries `home` and `host` indicate replacements with `$HOME` and `HOST`. The entry `gzip` indicates compressed bytes. Empty archived stdout streams remain empty after decompression. The paths use distinct words for upper- and lower-case rankings so that Windows can extract both. Any later trial belongs in a separate session with its own hashes.

The historical models in [historical_models](../measurements/ablation/historical_models/) match the input hashes in the heuristic and GC manifests. Their first comment differs from the corresponding file under `models/`. All bytes after that line agree. The recovered logs identify Tamarin 1.12.0 and Maude 3.5.1. The manuscript's general statement about Maude 3.4 needs a session-by-session check.

## Table 6 and the separate 300 s session

[P2-a](../measurements/ablation/runs.tsv) covers all 16 combinations of A–D and 60, 120, 300 and 600 s. The program checks the sequence, original command, input digests, outcomes, RSS, elapsed time and step counts against the files in [timeout-curve](../measurements/ablation/timeout-curve/). Tamarin verified C and D nine times each. A and B timed out in all 24 trials. C and D timed out six times at 60 s. All successful C proofs took 1081 steps and all D proofs took 1129 steps. Each time limit used ABCD, DCBA, CADB. The archived launcher used the difference of two date readings and GNU time for peak RSS. Requested time limits and measured elapsed times differ.

**Correction to Table 6.** For B at 120 s, the peak RSS readings in KiB were 2,291,120, 2,458,020 and 2,146,744. The median divided by 1,048,576 is 2.1849822998046875 GiB, or **2.18 GiB** to two decimal places. The manuscript shows 2.19. All other RSS medians and all six successful time medians agree. [All recalculated cells](benchmark_recalculated.tsv) use the original precision.

[Day 5.5](../measurements/ablation/day55_300s/runs.tsv) contains a **different** session with three repetitions per variant at 300 s under ranking s. Its order is ABCD, DCBA and BADC. The comparison below shows why the 12 trials were kept separate.

| Variant | Verified | Archived median proof time (s) | Table 6 time (s) | Archived median RSS (GiB) | Table 6 RSS (GiB) |
|---|---:|---:|---:|---:|---:|
| A | 0/3 | — | — | 3.30 | 3.33 |
| B | 0/3 | — | — | 3.21 | 3.49 |
| C | 3/3 | 73.21 | 71.68 | 1.36 | 1.27 |
| D | 3/3 | 81.79 | 75.61 | 1.27 | 1.19 |

The two sessions show the same outcome pattern at 300 s. The manuscript uses P2-a. No pooled medians are reported.

The [limited diagnostic](../measurements/ablation/limited_precomputation/) used a 600 s outer timeout, a 15 s termination grace period and the following options.

```text
--diff --precompute-only --open-chains=1 --saturation=1 --derivcheck-timeout=0
+RTS -N1 -RTS
```

The outer command for A returned status 124 at 615.603 s. The [Day 6 comparison](history/README.md) shows an extended stderr capture for that same diagnostic. The exact final stop time of the worker is unknown. Its GNU time report is empty. The other input bears the historical name `state_only`, but its SHA-256 matches D, which has a priority annotation. D exited at 172.158 s. Its stderr records both limit warnings. Its stdout reports 10 refined source cases and five partial deconstructions per side. Completion here means that the diagnostic process returned. These timings cannot establish a proof or isolate the effect of state representation. Inspect the original outputs with the following commands.

```bash
cd measurements/ablation/limited_precomputation
gzip -dc precompute-state_only.stdout.gz
gzip -dc precompute-state_only.stderr.gz | grep -E 'Open Chains limits|Saturation aborted' | head
```

## Table 7

The [coverage list](../measurements/robustness-battery/recovered/coverage.tsv) distinguishes individual streams from the console record. The battery ran on 21 July 2026. The archived summary is byte-identical to the one in the December repository. The eight valid cells reproduce the published times and RSS. The six rejected `p` attempts retain the error message and stay outside the valid medians.

All 30 attempts have individual .meta, stdout and stderr entries. Their filenames distinguish upper- and lower-case rankings even on a case-insensitive filesystem. The old diagnostic package and the v3 package agree byte for byte on all 35 files present in both runs directories. The valid runs include three verifications and 21 timeouts. The timings use Battery wall_s, which can differ by 0.01 s from the GNU time display. All 24 valid logs record the start and the end of derivation checks. Only the three verified runs produced a diffLemma block on stdout. The legacy field proof_search_started records that block. It cannot establish the instant proof search started or where within precomputation or proof search a timeout took place. Use the v3 tables only.

## Table 8

The [P2-G ledger](../evidence/P2-G/runs.tsv) covers the nine full-plan runs of 25 July 2026. Each `file_stem` is relative to that ledger's directory. For each run the checker extracts the largest live-byte count across all events, the largest count in the oldest observed generation and the ratio of summed GC elapsed time to maximum recorded total elapsed time. It uses the collector columns from the same trace for both terms in the ratio. The two elapsed-time sources can differ. For example, A under `s` reports 281.34 s in GNU time and 300.006 s in the GC trace.

| Variant and rank | Repetitions | Peak RSS (GiB) | Largest observed live (GiB) | Oldest generation (GiB) | Captured GC time (%) |
|---|---:|---:|---:|---:|---:|
| A / s | 1 | 3.96 | 2.65 | 1.33 | 22.4 |
| C / s | 1 | 1.06 | 0.79 | 0.40 | 20.3 |
| C / S | 3 | 16.17 | 11.71 | 6.04 | 32.2 |
| C / c | 3 | 18.55 | 11.28 | 6.88 | 30.7 |
| C / C | 1 | 7.29 | 4.69 | 2.43 | 33.3 |

The last three rows supply the live and GC values that Table 8 omits. They are medians of per-run measurements captured up to termination. A timeout can prevent a final residency report. Keep the observed oldest-generation maximum distinct from final maximum residency. Revisit the discussion in Section 5.5 before updating the paper.

The [earlier 24 runs](../measurements/ghc-summary-20260723/runs.tsv) on 23 July used the lower-case GHC option `-s`, which requests end-of-process statistics. They remain separate from both Table 7 and the upper-case `-S` traces of Table 8. The old archive label B4 denotes a historical GC experiment. The FAC revision checklist uses B4 for a different task, the audit of four patched source trees.

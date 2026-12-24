# Heuristic experiment (robustness battery)

This directory holds the records of the heuristic experiment of the
manuscript. The experiment asks whether the separation between the raw
encoding and the carrier encoding holds under other rankings than `s`.

## Design

- Variants `A` (raw) and `C` (carrier), rankings `s`, `S`, `c`, `C` and `p`
- Three repetitions per variant and ranking, time limit 300 s, Tamarin 1.12.0
- 30 runs in total

Tamarin 1.12.0 rejected the ranking `p` in all six runs with the message
`Unknown proof method ranking 'p'`. These runs are invalid and stay in
`runs/summary.tsv`. The analysis covers the 24 remaining runs.

## Decision rule

The rule is the table of
[`../../preregistration/pre-registration.md`](../../preregistration/pre-registration.md).
[`../../preregistration/robustness_battery.md`](../../preregistration/robustness_battery.md)
repeats it.

## Outcome

| Variant | `s` | `S` | `c` | `C` |
|---|---|---|---|---|
| A, verified runs | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| A, median time (s) and peak RSS (GiB) | 297.81, 4.89 | 298.07, 5.14 | 296.43, 4.87 | 295.39, 5.09 |
| C, verified runs | 3 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| C, median time (s) and peak RSS (GiB) | 58.40, 1.02 | 297.22, 21.22 | 295.63, 22.08 | 294.96, 8.07 |

C times out in 9 of its 12 valid runs. The verdict is `SECONDARY`: the
separation appears under `s` and under no other tested ranking.

## Files

- `runs/summary.tsv`: one line per run with the outcome, the wall clock time
  and the peak resident set size
- `runs/phase_evidence_v3.tsv`: markers of the derivation checks and of the
  proof search in the logs
- `runs/battery_report_v3.md`, `runs/battery_validation_v3.txt`,
  `runs/deviation_notice_v3.md`: reports as recorded after the runs
- `runs/table_R1*.tex`, `runs/table_R2*.tex`: tables as recorded after the runs

The recorded reports use the wording of July 2026. Where their wording of the
decision rule differs from the table of the plan, the plan holds.

All 30 sets of per-trial logs are in [recovered](recovered/coverage.tsv). Each .meta file is accompanied by gzipped stdout and stderr. The legacy proof_search_started field detects output on stdout. See the [interpretation](../../docs/benchmark_audit.md). Use the v3 tables.

`tests/test_tools.py` recomputes the medians above from `runs/summary.tsv`.

# Heuristic experiment: summary of the plan

The full plan is [`pre-registration.md`](pre-registration.md). This page
repeats its design and its decision rule in short form. It states nothing
that the full plan does not state.

## Design

- Variants: `A` (raw encoding, eight state facts) and `C` (carrier encoding).
- Rankings: `s`, `S`, `c`, `C` and `p`.
- Time limit: 300 s. Repetitions: 3 per variant and ranking, with the order of
  the two variants alternating.
- Options: `--diff --prove --stop-on-trace=dfs --derivcheck-timeout=30` and
  the runtime option `-N2`.

## Decision rule

The plan covers 15 runs per variant. The least favourable verdict whose
condition holds applies.

| Verdict | Condition |
|---|---|
| `PRIMARY` | A times out in every run and C verifies in every run |
| `PARTIAL_PRIMARY` | A times out in every run and C times out in 1 or 2 runs |
| `MIXED` | A verifies in some run, or C times out in 3 or more runs |
| `SECONDARY` | A verifies in 8 or more runs, or C times out in 8 or more runs |

## Deviation

Tamarin 1.12.0 rejected the ranking `p` in all six runs with the message
`Unknown proof method ranking 'p'`. These six runs are invalid. They count
neither as verified nor as timed out, and no other ranking replaces `p`.

## Result

A times out in 12 of 12 valid runs. C verifies in the 3 runs under `s` and
times out in the 9 runs under `S`, `c` and `C`. Nine timeouts of C reach the
threshold of 8, so the verdict is `SECONDARY`.

## Note on the order of plan and data

The plan and the results entered this repository on the same day, 22 July
2026. No third party registered the plan. Earlier revisions of this page and
of the README of the measurement directory stated the decision rule in two
other forms. The table above is the form of the full plan, and
`scripts/analyse_battery.py` implements it.

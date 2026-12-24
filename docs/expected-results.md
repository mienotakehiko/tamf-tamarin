# Expected results

The tables repeat the numbers of the manuscript. `tests/test_tools.py`
compares every static number below with the files of `measurements/`.

## Static numbers (no Tamarin)

### Audit marks

| Population | Files | R1 | R2 | R3 | R4 | Any rule |
|---|---:|---:|---:|---:|---:|---:|
| KEMTLS, `src/kemtls` at 62774449 | 48 | 4 | 4 | 3 | 11 | 16 |
| TLS13Tamarin, `src` at 67262370 | 101 | 3 | 38 | 14 | 13 | 58 |
| TLS13Tamarin without the directories `proofs` | 81 | 3 | 18 | 8 | 13 | 38 |
| 5G-AKA, `examples/ccs18-5G` of Tamarin 1.12.0 without `proofs` | 7 | 0 | 1 | 7 | 7 | 7 |

KEMTLS by subsystem (files, R1, R2, R3, R4, any rule): `model` 18, 2, 0, 0, 9,
9. `lemmas` 9, 0, 1, 0, 0, 1. `lemmas/includes` 12 and no mark. `attack` 5, 2,
3, 2, 2, 5. `tests` 2, 0, 0, 1, 0, 1. Other 2 and no mark.

### Rule name detector R1_v2

| Population | Files | R1 | R1_v2, both registries |
|---|---:|---:|---:|
| KEMTLS | 48 | 4 | 4 |
| TLS13Tamarin | 101 | 3 | 4 |
| 5G-AKA | 7 | 0 | 5 |

On 5G-AKA the detector marks 0 files with the registry of the TLS family
alone and 4 files with comments removed.

### Lemma inventory

| Theory | m4 flags | Rules | Lemmas | `reuse` | `sources` |
|---|---|---:|---:|---:|---:|
| KEMTLS `lemmas/all.m4` | `-DPDK -DBASIC` | 52 | 145 | 112 | 18 |
| Draft 21 `lemmas/lemma.m4` | `-DCOMPACT_LABELS` | 54 | 63 | 57 | 0 |

`reuse` lemmas in effect: KEMTLS `secret_session_keys` 108,
`mutual_entity_authentication` 103, `injective_mutual_entity_authentication`
110, `session_key_agreement` 97. Draft 21 `secret_session_keys` 44,
`mutual_entity_authentication` 51.

### Distance between the draft 21 model and the KEMTLS model

| Layer | Files in draft 21 | Files in KEMTLS | Shared files that differ | New files | Changed lines |
|---|---:|---:|---|---:|---:|
| Model | 15 | 18 | 13 of 15 | 3 | 1036 |
| Lemmas | 10 | 32 | 7 of 7 | 25 | 837 |
| Tests | 3 | 4 | 3 of 3 | 1 | 216 |
| Attack | 4 | 6 | 1 of 4 | 2 | 4 |

The script counts every text file of a layer and ignores white space.

### Correspondence of the benchmark variants

A with C: 11 rules, no difference. B with D: 11 rules, no difference.

## Dynamic numbers (Tamarin 1.12.0)

### State ablation, ranking `s`, verified runs of 3

| Variant | 60 s | 120 s | 300 s | 600 s | Median time when verified (s) |
|---|---|---|---|---|---|
| A | 0 | 0 | 0 | 0 | none |
| B | 0 | 0 | 0 | 0 | none |
| C | 0 | 3 | 3 | 3 | 70.71, 71.68, 72.26 |
| D | 0 | 3 | 3 | 3 | 75.35, 75.61, 77.07 |

### Heuristic experiment, time limit 300 s

See `measurements/robustness-battery/README.md`.

### Helper lemmas (PL-1)

90 of 90 runs verify: four lemmas on five model variants with three
repetitions on Tamarin 1.12.0, and two lemmas on Tamarin 1.10.0.

### Bounded runs, heap limit 40 GiB

| Experiment | Model | Lemma | Time limit | Runs per variant | Baseline | Structured |
|---|---|---|---|---:|---|---|
| P2-K | KEMTLS | `secret_session_keys` | 4 h | 3 | VERIFIED | VERIFIED |
| P2-K | KEMTLS | `mutual_entity_authentication` | 4 h | 3 | VERIFIED | VERIFIED |
| P2-K | KEMTLS | `injective_mutual_entity_authentication` | 4 h | 1 | VERIFIED | VERIFIED |
| P2-K | KEMTLS | `session_key_agreement` | 4 h | 1 | HEAP_LIMIT | HEAP_LIMIT |
| P2-T | Draft 21 | `secret_session_keys` | 6 h | 3 | VERIFIED | VERIFIED |
| P2-T | Draft 21 | `mutual_entity_authentication` | 6 h | 1 | HEAP_LIMIT | HEAP_LIMIT |
| M-A1 | KEMTLS | `mutual_entity_authentication` | 6 h | 1 | VERIFIED | VERIFIED |
| M-A2 | Draft 21 | `secret_session_keys` | 4 h | 3 | VERIFIED | VERIFIED |

Every verified outcome holds relative to the earlier `reuse` lemmas of the
theory. A lemma with the outcome `HEAP_LIMIT` is open.

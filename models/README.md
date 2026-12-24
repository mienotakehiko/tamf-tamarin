# Benchmark models

The four files are the variants of the bounded benchmark of the manuscript.
All four model the same game: a challenger with one key pair, a decryption
oracle, four rounds and one challenge. Tamarin proves the observational
equivalence of the two systems with the option `--diff`.

| File | State | Priority annotation |
|---|---|---|
| `A_raw.spthy` | eight state facts | none |
| `B_raw_priority.spthy` | eight state facts | `[+]` on `RawPhase` |
| `C_state_carrier.spthy` | one fact `State_Progress` | none |
| `D_state_priority.spthy` | one fact `State_Progress` | `[+]` on the carrier |

`scripts/verify_correspondence.py` compares A with C and B with D rule by
rule. It applies the projection that maps the eight raw facts to the carrier
fact and finds no difference in all 11 rules.

The benchmark is bounded. Its schedule admits four decryption queries, and
the oracle answers only for a ciphertext of the same round. A proof of the
benchmark is no proof of indistinguishability under adaptive chosen
ciphertext attack.

## Reported outcomes under the ranking `s`

| Variant | 60 s | 120 s | 300 s | 600 s |
|---|---|---|---|---|
| A | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| B | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| C | 0 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| D | 0 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |

The cells give the verified runs. C needs about 71 s and D about 76 s.
Under the rankings `S`, `c` and `C` variant C does not finish within 300 s,
see `measurements/robustness-battery/`.

# Dynamic evidence

Each directory has a runs.tsv ledger. [Source mapping and caveats](../docs/coverage.md) explain the summary excerpts.

| Group | Attempts | Observations |
|---|---:|---|
| PL-1 | 90 | 60 on 1.12.0 and 30 on 1.10.0. Selected helper verified in each run with a derivation warning. |
| P2-G | 9 | One verified and eight timeouts with GHC per-collection traces. |
| P2-K | 16 | 14 verified with warnings, two heap limits. |
| P2-T | 8 | Six verified with warnings, two heap limits. |
| matched-config | 8 | M-A1 two and M-A2 six, all verified with warnings. |

The [five diagnostics](PL-1/derivcheck180/) use an internal 180 s budget with no proof request and are separate from the 90 PL-1 trials. See [the trial directory](../measurements/ablation/runs.tsv) for Table 6.

For the lemma runs, run_id identifies a log stem in logs/. The theory_key refers to the generated file in work/variants/generated/. Per-trial stdout summaries omit the upstream model text. PL-1 has JSON timing and command metadata. The bounded series have GNU time, .meta and stage reports. Heap exhaustion requires both exit 251 and the runtime diagnostic. Do not interpret an inconclusive resource-bound result as verification or falsification.

[Run settings](../docs/artifact-metadata.md) and [medians](../docs/lemma_medians.tsv) supplement these ledgers. The audit P2-A is static. New analyses planned in next23, next14 and next3 have separate outputs.

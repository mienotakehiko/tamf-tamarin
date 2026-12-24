# Records of the dynamic experiments

This directory is the place for the records of the runs that need Tamarin.
A record of one run consists of the command line, the standard output, the
standard error, the report of GNU time and one line of a summary table.

| Directory | Experiment | Configuration | Runs | Records in this tree |
|---|---|---|---|---|
| `PL-1/` | Four helper lemmas on five model variants | Tamarin 1.12.0 (60 runs) and 1.10.0 (30 runs), derivation check limit 30 s | 90 | not yet |
| `P2-G/` | Variants A and C with a trace of the garbage collector | time limit 300 s, runtime option `-S` | 9 | not yet |
| `P2-K/` | Four security lemmas of KEMTLS, baseline and structured variant | heuristic `s`, time limit 4 h, `-N1 -M40G -c20` | 16 | not yet |
| `P2-T/` | Two security lemmas of draft 21, baseline and structured variant | heuristic `s`, time limit 6 h, `-N1 -M40G -c20`, renaming of `sg` | 8 | not yet |
| `matched-config/` | M-A1 and M-A2 | as P2-K and P2-T with the time limits exchanged | 8 | not yet |

The static outputs of experiment P2-A are in `measurements/audit/`.

## Outcome classes

`VERIFIED`, `FALSIFIED`, `HEAP_LIMIT` and `TIMEOUT`. Earlier records use the
label `INCONCLUSIVE_RESOURCE_BOUND` for a lemma that reaches the heap limit in
every repetition. A lemma with this label is open. It is neither proved nor
refuted.

## What every record set should state

- the Tamarin version and the Maude version,
- the theory file, the m4 flags and the commit of the model,
- the selected lemma and the number of earlier `reuse` lemmas in effect
  (`scripts/lemma_inventory.py`),
- the heuristic, the limit of the derivation check, the time limit and the
  runtime options,
- the host: processor, memory and operating system.

`scripts/run_bounded.py` writes records in this form.

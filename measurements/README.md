# Measurements

| Directory | Content | How to regenerate |
|---|---|---|
| `audit/` | marks of R1 to R4 and of R1_v2 on the three populations | `bash scripts/reproduce_static.sh` |
| `inventory/` | rules, lemmas and assumed `reuse` lemmas of two theories | `bash scripts/reproduce_static.sh` |
| `adaptation/` | distance between the draft 21 model and the KEMTLS model | `bash scripts/reproduce_static.sh` |
| `ablation/` | correspondence check of the benchmark variants. The records of the 48 runs over four time limits belong here as `runs.tsv` and are not yet in this tree. | `bash scripts/reproduce_static.sh`, `python3 scripts/run_ablation.py` |
| `robustness-battery/` | heuristic experiment: one line per run and the reports | `bash scripts/run_battery.sh`, `python3 scripts/analyse_battery.py` |
| `labels/` | manual classification of the 48 KEMTLS files. Not yet in this tree. | by hand, see `preregistration/P3a_labeling_protocol.md` |
| `notions/` | five easy notions under four conditions. Not yet in this tree. | Tamarin runs |

The file names in `audit/` start with the population: `kemtls`, `tls13tamarin`
or `5g_aka`. The files `*_r1r4.json` hold one verdict per file and rule, and the
files `*_r1v2_*.json` hold the rule names that the detector matched.

# TAMF: Tamarin Attacker-Modeling Framework

Reproduction repository for the manuscript

> Takehiko Mieno. *TAMF: A Reusable Attacker-Modeling Framework for Practical
> Tamarin-Based Cryptographic Verification.* Manuscript, December 2026.

Author: Takehiko Mieno, EPSON AVASYS Corporation
([ORCID 0009-0002-1646-2333](https://orcid.org/0009-0002-1646-2333)).
License of this repository: Apache-2.0, see [`LICENSE`](LICENSE).

## What TAMF is

TAMF is a set of conventions and checks for the reuse of attacker models in the
[Tamarin Prover](https://tamarin-prover.com/). It has three parts.

1. A **state carrier** keeps the state of a security game in one fact.
2. Four **audit rules**, R1 to R4, mark source files by syntactic criteria.
   `scripts/audit_tool.py` checks them and never starts Tamarin.
3. A **bounded run** is a Tamarin run on one lemma under a declared time limit
   and a declared heap limit. Every run ends as `VERIFIED`, `FALSIFIED`,
   `HEAP_LIMIT` or `TIMEOUT`.

TAMF changes neither Tamarin nor its proof procedure, and it proves no new
security property.

## What this repository holds today

The paper names, for every experiment, the directory that holds its records.
`python3 scripts/release_check.py` prints the directories that are still empty.

| Experiment of the paper | Directory | State in this tree |
|---|---|---|
| Audit rules R1 to R4 on three repositories | `measurements/audit/` | complete, regenerates from the public sources |
| Rule name detector R1_v2 (P2-A) | `measurements/audit/` | complete, regenerates from the public sources |
| Lemma inventory | `measurements/inventory/` | complete, regenerates from the public sources |
| Distance between draft 21 and KEMTLS | `measurements/adaptation/` | complete, regenerates from the public sources |
| Correspondence of the benchmark variants | `measurements/ablation/` | complete, regenerates from `models/` |
| Heuristic experiment (30 runs) | `measurements/robustness-battery/` | summary of all runs and reports, no raw logs |
| State ablation over four time limits (48 runs) | `measurements/ablation/` | **records not yet in this tree** |
| Manual classification of 48 files | `measurements/labels/` | **records not yet in this tree** |
| Five easy notions and the oracle | `measurements/notions/` | **models and records not yet in this tree** |
| Flat and structured patches | `patches/` | **patch files not yet in this tree** |
| Helper lemma regression (PL-1) | `evidence/PL-1/` | **records not yet in this tree** |
| Trace of the garbage collector (P2-G) | `evidence/P2-G/` | **records not yet in this tree** |
| KEMTLS security lemmas (P2-K) | `evidence/P2-K/` | **records not yet in this tree** |
| Draft 21 security lemmas (P2-T) | `evidence/P2-T/` | **records not yet in this tree** |
| Matched configuration (M-A1, M-A2) | `evidence/matched-config/` | **records not yet in this tree** |

A reader can therefore check every static number of the paper today. The
dynamic numbers of the rows in bold rest on records that the author still has
to add.

## Check the static numbers (no Tamarin)

Requirements: git, m4 and Python 3.8 or later. No Python package is needed.

```bash
git clone https://github.com/mienotakehiko/tamf-tamarin.git
cd tamf-tamarin
python3 tests/test_tools.py          # 17 self tests, a few seconds
bash scripts/fetch_external.sh       # three public repositories at pinned commits
bash scripts/reproduce_static.sh     # regenerates measurements/ and reruns the tests
git status --short measurements      # prints nothing when all numbers reproduce
```

`scripts/fetch_external.sh` only clones and checks out. The pinned commits are
in [`external/frozen-commits.txt`](external/frozen-commits.txt).

| Number in the paper | Command | Output |
|---|---|---|
| Audit marks, KEMTLS 48 files: 4, 4, 3, 11, any 16 | `scripts/audit_tool.py` | `measurements/audit/kemtls_r1r4.json` |
| Audit marks, TLS13Tamarin 101 files: 3, 38, 14, 13, any 58 | `scripts/audit_tool.py` | `measurements/audit/tls13tamarin_r1r4.json` |
| The same without stored proofs, 81 files: R2 18, any 38 | `scripts/audit_tool.py --exclude-dir proofs` | `measurements/audit/tls13tamarin_r1r4_without_proofs.json` |
| Audit marks, 5G-AKA 7 files: 0, 1, 7, 7, any 7 | `scripts/audit_tool.py --exclude-dir proofs` | `measurements/audit/5g_aka_r1r4.json` |
| R1_v2: 4 of 48, 4 of 101, 5 of 7 | `scripts/audit_tool_v2.py` | `measurements/audit/*_r1v2_union.json` |
| R1_v2 on 5G-AKA with the TLS registry alone: 0 | `scripts/audit_tool_v2.py` | `measurements/audit/5g_aka_r1v2_tls_registry_only.json` |
| R1_v2 on 5G-AKA with comments removed: 4 | `scripts/audit_tool_v2.py --strip-comments` | `measurements/audit/5g_aka_r1v2_union_comments_stripped.json` |
| KEMTLS theory: 52 rules, 145 lemmas, 112 with `reuse` | `scripts/lemma_inventory.py` | `measurements/inventory/kemtls_all_PDK_BASIC.json` |
| Draft 21 theory: 54 rules, 63 lemmas, 57 with `reuse` | `scripts/lemma_inventory.py` | `measurements/inventory/tls13_rev21_lemma_COMPACT_LABELS.json` |
| Changed lines per layer: 1036, 837, 216, 4 | `scripts/adaptation_surface.py` | `measurements/adaptation/kemtls_vs_rev21.json` |
| Correspondence of A with C and of B with D, 11 rules each | `scripts/verify_correspondence.py` | `measurements/ablation/correspondence_*.json` |
| Heuristic experiment, medians of 8 cells | `tests/test_tools.py` | `measurements/robustness-battery/runs/summary.tsv` |

## Rerun the dynamic experiments (Tamarin needed)

The paper used Tamarin 1.12.0 with Maude 3.4 on one host with Linux under the
Windows Subsystem for Linux. The security lemma runs need more than 40 GiB of
memory.

```bash
python3 scripts/run_ablation.py --dry-run     # prints the 48 commands
bash scripts/run_battery.sh                   # heuristic experiment
python3 scripts/run_bounded.py --label P2-K --variant baseline \
    --theory PATH/all.spthy --lemma secret_session_keys \
    --time-limit-h 4 --heap-gib 40 --reps 3 --out-dir evidence/P2-K
```

A bounded run proves one lemma and assumes every earlier lemma with the
annotation `reuse` that the lemma does not hide. `scripts/lemma_inventory.py`
counts these lemmas. State the count next to every outcome.

## Layout

```
scripts/        audit tools, inventory, correspondence check, drivers, release check
registry/       attacker rule name patterns per protocol family (for R1_v2)
models/         the four variants A to D of the bounded benchmark
oracle/         oracle program with an optional log of its calls
measurements/   outputs of the static tools and of the heuristic experiment
evidence/       records of the bounded runs (see the table above)
patches/        flat and structured patches (see the table above)
preregistration/ plan of the heuristic experiment and labeling protocol
external/       pinned commits of the three public repositories
tests/          self tests of the static tools
docs/           expected results, external sources, settings of the runs
```

## Known limits of the audit rules

The paper reports four limits. R1 matches whole words, also in comments, and
misses a rule name such as `Reveal_Ltk`. The exception of R1 for the text
`State_{...}` applies to no audited file. R2 matches only the exact
annotations `[reuse]` and `[use_induction]`. R3 misses a lemma name that an m4
macro generates. `scripts/audit_tool_v2.py` repairs the first limit with a
registry of rule names. The other limits stay, because a repair after the
measurement would change the rules that produced the reported counts.

## Acknowledgment

The author used the generative AI tools ChatGPT and Claude to edit parts of the text and check consistency with the recorded verification evidence.
The author checked the models, the proofs, the interpretation of the experiments and the final text and takes full responsibility for the content.

## Third party sources

This repository contains no file of KEMTLS-TLS13Tamarin, TLS13Tamarin or the
Tamarin Prover. `scripts/fetch_external.sh` fetches them from their own
repositories. KEMTLS-TLS13Tamarin and TLS13Tamarin ship no licence file.

## Citation

See [`CITATION.cff`](CITATION.cff).

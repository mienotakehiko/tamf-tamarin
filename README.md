# TAMF: Tamarin Attacker-Modeling Framework

Reproduction repository for the manuscript

> Takehiko Mieno. *TAMF: A Reusable Attacker-Modeling Framework for Practical
> Tamarin-Based Cryptographic Verification.* Manuscript, December 2026.

Author: Takehiko Mieno, EPSON AVASYS Corporation.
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

## FAC candidate, 24 December 2026

**Revision 5 for review.** All 209 attempts in the trial-based series of Table 5 are documented, including six invalid ranking attempts. Table 19 has its own denominator of 20 cells. The [initial results](measurements/notions/runs.tsv) now have matching model files, lemma lists, commands, logs and times. Later repeats survive as [100 JSON observations](measurements/notions/repeats.tsv) with less detail. See [Table 19 methods](measurements/notions/README.md), [archive history](docs/history/README.md) and [pilot observations](measurements/reachability/README.md). All four pilot results have derivation warnings. The A3 plan preserves lemma rankings. This working snapshot is separate from any final tagged release. Offline checks do not start proof jobs.
 
| Experiment | Records in this tree |
|---|---|
| Static audits, inventory, correspondence and adaptation | Original fixed-source outputs under measurements/ |
| Table 6 | 48 runs under [four budgets](measurements/ablation/runs.tsv), plus a separate 12-run session |
| Tables 7 and 8 | 30 battery entries, 30 stream sets, nine complete per-GC records |
| Table 10 | 48 source-assisted labels, decision trace and kappa report |
| Tables 14–16 | Six hash-checked edit recipes in patches/, four single and two combined |
| Table 17 | 90 PL-1 results with warnings, plus five separate [diagnostics](evidence/PL-1/derivcheck180/) |
| Table 18 | 16 P2-K, eight P2-T, two M-A1 and six M-A2 records |
| A2 pilot | [Four rows](measurements/reachability/pilot.tsv), two targets in two variants. No warning-free outcomes. |
| Table 19 | [20 initial cells](measurements/notions/table19.tsv), 40 timing repeats and 60 separate memory/status observations |

Read [coverage](docs/coverage.md), [settings](docs/artifact-metadata.md) and [the evidence manifest](evidence/EVIDENCE_MANIFEST.md). The offline checks below do not run a proof.

```bash
python3 scripts/release_check.py --integrity-only
python3 scripts/release_check.py   # expected status 0 on the unmodified candidate
python3 scripts/check_notions.py   # recompute the Table 19 figures
```

Use the extracted candidate root for local checks. The public branch may be older. Keep the original private archive outside this repository.

## Check the static numbers (no Tamarin)

Requirements: git, m4 and Python 3.10 or later. No Python package is needed.

```bash
python3 tests/test_tools.py          # 17 self tests, a few seconds
bash scripts/fetch_external.sh       # three public repositories at pinned commits
bash scripts/reproduce_static.sh     # regenerates measurements/ and reruns the tests
sha256sum --quiet -c SHA256SUMS      # no output if all listed bytes match
python3 scripts/materialize_variants.py  # six edits and nine expanded theories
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

## Reproduction and follow-up

The [Japanese guide](START_HERE_JA.md) covers offline checks, the pilot and follow-up plans. A2 uses CLI S. A3 has no CLI ranking override. Table 18 repetitions keep the original s setting. No new experiment is counted in a historical ledger. Use a new directory under work/ for fresh runs. The bounded-run results are conditional on earlier reuse lemmas.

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

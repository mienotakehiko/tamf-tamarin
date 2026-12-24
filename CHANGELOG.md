## 2026-12-24 • revision 5 for review

Added the four A2 pilot summaries and checked their scope. This snapshot removes superseded staging instructions and editorial notes. The older entries below describe their respective snapshots.

### A3 correction

A3 no longer passes `--heuristic=s`. In Tamarin 1.12.0 a ranking given on the command line takes precedence over the `heuristic=` annotation of a lemma. In the pinned `all.spthy`, 86 of the 112 reuse lemmas and two of the 18 sources lemmas carry a ranking other than `s`, and four refer to an external oracle. The 130 A3 rows of `next23/targets.tsv` now record `none`, and each lemma runs under its own annotation, as in the upstream `lemmas/run_proofs.py`. The 282 A2 rows are unchanged, so A2 records taken with the previous plan remain valid. The plan hash in `next23/pins.json` changed. `next23/README_ja.md` section 5a describes the transition.

## 2026-12-24 FAC candidate v4, unreleased

Recovered the 20 initial Table 19 model and log sets, parse checks, oracle wrappers and reports from two original bundles. Three standalone files replicate existing ZIP members. Added independent recomputation of the printed values, included the checks in CI, and separated later timing and memory/status observations. Retired the search tools from this snapshot. Added a four-job A2 preparation and review workflow. No new proof results are included.

## 2026-12-24 FAC candidate v3, unreleased

Reviewed six additional archives. Added a draft comparison, 624 historical audit decisions, the earlier patch checks and a note on the two diagnostic snapshots. The 20 cell values in docs/history are search references. The release check still requires the underlying suite. The author archive holds the original drafts separately from the public candidate.

## 2026-12-24 FAC candidate v2, unreleased

Added the 48 P2-a trials, remaining 20 battery stream sets, five independent derivation-check commands and warnings, the Day 3 edit counts and the pinned KEMTLS inventory. Flagged a rounding correction in Table 6. Removed two superseded battery tables from the candidate. The input snapshot remains unchanged. Table 19 is still missing.

## 2026-12-24 FAC candidate v1, unreleased

Added selected historical records, six edit recipes, model hashes, reproducible comparison scripts and follow-up plans. Preserved current static outputs. Split private archives from review material. Release status now checks integrity and the two missing evidence series separately. See docs/coverage.md for the open items.

# Changelog

## 2026-12-22

This revision makes the repository agree with the manuscript of December 2026.

### Corrected

- `scripts/audit_tool.py` now implements the four rules exactly as the
  manuscript states them. The previous file did not reproduce the published
  counts: it reported R1 0 and R2 1 on the 48 KEMTLS files, where the
  manuscript reports 4 and 4.
- `scripts/audit_tool_v2.py` now reads rule names from the registry files and
  reproduces the published counts of R1_v2 (4 of 48, 4 of 101, 5 of 7).
- `registry/` now lists the rule name patterns that the manuscript describes.
- `external/frozen-commits.txt` and `scripts/fetch_external.sh` now pin all
  three public repositories to full commit hashes. Two of them pointed to
  branch names before.
- The audited TLS13Tamarin population is the 101 files of the upstream
  repository at commit 67262370. Earlier documents counted 149 files, a number
  that included the 48 KEMTLS files.
- `scripts/analyse_battery.py` now applies the decision rule of
  `preregistration/pre-registration.md`. Earlier documents stated three
  different rules.
- `scripts/run_ablation.py` now runs the four variants of `models/`.
- `docs/artifact-metadata.md` now describes the rankings as the Tamarin manual
  defines them.
- `.gitignore` no longer ignores run reports under `evidence/`. The earlier
  file kept these records out of the repository. Its pattern for the
  external clones carried a trailing comment and matched nothing.

### Added

- `scripts/lemma_inventory.py` counts the rules and lemmas of a theory and
  the `reuse` lemmas that a run on one lemma assumes.
- `scripts/adaptation_surface.py` measures the distance between the draft 21
  model and the KEMTLS model.
- `scripts/check_patch.py` checks the properties L1 to L3 on two patch files.
- `scripts/run_bounded.py` replaces `scripts/run_phase2.py`. It reads the
  outcome from the summary line of the selected lemma.
- `scripts/reproduce_static.sh` regenerates every static number.
- `scripts/release_check.py` lists the record directories that are empty.
- `tests/test_tools.py` holds 17 self tests, among them a comparison of the
  recorded outputs with the numbers of the manuscript.
- `measurements/audit/`, `measurements/inventory/` and
  `measurements/adaptation/` hold the outputs of the static tools.
- `oracle/tamf_oracle.py` can write a log of its calls.

### Removed

- `theories/kemtls_hotspots/`. The two files were small synthetic examples and
  not the measured patches, and their comments did not agree with the audit.
- `theories/notion_bench/`. The four files were short illustrations and not
  the measured models of `models/`.
- `tactics/heuristic_s.tactic`. The file held a note and no tactic.
- `external/tamarin-ccs18-5g/5G_AKA.spthy`. The fetch script now retrieves
  all seven model files from the Tamarin repository.
- `scripts/run_robustness_battery.py` and `scripts/reproduce_all.sh`.
  `scripts/run_battery.sh` remains the driver of the heuristic experiment.
- The directories `measurements/kemtls`, `measurements/tls13tamarin` and
  `measurements/5g-aka`, which held only notes with outdated counts.

### Still missing

`python3 scripts/release_check.py` lists the record directories that the
author has to fill before a release.

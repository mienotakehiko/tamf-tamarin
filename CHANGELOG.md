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

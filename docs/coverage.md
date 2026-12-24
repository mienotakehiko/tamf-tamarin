# Evidence status on 24 December 2026

This review uses the 22 December FAC manuscript. [Paper checklist](paper_evidence.tsv) contains targets transcribed from that manuscript. [Recalculated benchmark results](benchmark_recalculated.tsv) and [lemma medians](lemma_medians.tsv) come from the archives. The December ZIP, paper and revision brief are identified in [inputs.tsv](inputs.tsv).

## What a reviewer can check

| Target | Material in this tree | Remaining question |
|---|---|---|
| Tables 6–8 | [Full benchmark audit](benchmark_audit.md). All 48 original trials, two limited diagnostics, 30 battery records with individual streams, nine per-GC traces. | In Table 6 B at 120 s, report 2.18 GiB. Distinguish the output marker from proof start in §5.4. |
| Tables 9–13 | Static measurements and the 48-row v2 classification, decision trace and historical kappa report. | The original classification used a helper. Agreement is descriptive. Nothing here certifies the order or blindness of the labeling. |
| Tables 14–16 | Six independently recoverable edits, input and output hashes, field count, writer and event check, changed lines, hunk counts and L1–L3. | See [the pilot](../measurements/reachability/README.md). Four results have derivation warnings. The other 278 reachability jobs are outside the supplied observations. |
| Table 17 | 60 runs with Tamarin 1.12.0 and 30 with 1.10.0. Target lines report 18 verified baseline runs and 72 verified runs after a single edit. | All 90 report a derivation check timeout. The [five separate 180 s checks](../evidence/PL-1/derivcheck180/) also reached that limit. |
| Table 18 | All 32 reported runs across four settings. 28 target lines report verification, all with derivation warnings. Four have exit code 251 and a heap exhaustion message. | Results rely on earlier reuse lemmas and pending review of warnings. P2-K theory identity has indirect support. |
| Table 19 | [20 initial cells](../measurements/notions/README.md), all 60 named results, 40 timings and 60 separate RSS observations. | State the build caveat, distinguish the timing methods and retain the limited scope of the repeat labels. |

The [third intake](history/README.md) corroborates the underlying audit marks, patch checks and the P2-a series. The fourth intake contains the corresponding Table 19 models and primary logs. See [source mapping](notions_sources.tsv).

The five evidence directories contain 131 trials. Adding the 30 battery attempts and the 48 original ablation trials gives 209 of 209 recorded attempts, including six invalid rankings. Each easy-notion cell contributed one initial run, two timing repeats and three RSS/status observations, all outside this denominator. The 12 earlier ablation runs, two limited diagnostics, five derivation checks and 24 lower-case GHC statistics trials are also separate.

The [15 follow-up archives](additional_inputs.tsv) include six byte-for-byte matches with the previous source ledger and six added inputs. The July 26 P2-K package stamped 121030Z repeats the 120129Z measurements. Of 277 regular files, only PACKAGE_MANIFEST.txt and SHA256SUMS.txt changed. The original 120129Z package is retained. The combined B1 summary contributes no further trial. The Day 2 adaptive benchmark uses a different design and cannot fill Table 19. All previously recovered private inputs are retained.

## Interpretation and provenance

The [import log](imports.tsv) and [benchmark import log](benchmark_sources.tsv) map source members to distributed records. The [source ledger](source_archives.tsv) contains 34 input digests. Eight match separate original checksum files. The others permit future comparisons from this snapshot onward. Multiple outputs may come from the same member. The 1,047 original member comparisons are supplemented by the checks in scripts/check_history.py and scripts/check_notions.py. The author can run `python3 scripts/verify_private.py --archive-dir /path/to/archives` outside the public workflow. The public tree does not include the full private archives.

PL-1 and the bounded runs use summary excerpts to avoid redistributing generated upstream theories. The import records identify the full original stdout by SHA-256. The excerpt includes the generated version block, final summary and a copy of the derivation timeout message if present. The empty stdout of a heap-limited run remains empty. Local home and host identifiers are replaced. Stderr, GNU time reports where recorded, per-trial metadata and original model digests are retained. Confirm permission before releasing unabridged logs. A checksum is an integrity check, not an independent proof of authorship or time.

The P2-K pack's `work/models` contains helper theories. Its GNU time commands instead refer to `B1_KEMTLS_v3/models/*_security.spthy`. The [M-A1 preparation record](../evidence/P2-K/MA1-model-preparation.txt) links those files to the two M-A1 digests. The original P2-K v8 manifests do not bind each run to a model hash. A separate pilot supports the baseline hash. Re-expansion of the two trees gives the M-A1 digests, which supports the reported mapping without proving which bytes every P2-K process read.

P2-T applies the same wrapper to 26 terms on each side. The archived [preflight](../evidence/P2-T/preflight.txt) checks 54 rule actions and the text of the **two selected lemmas**. It also checks the full inventory of 63 lemma names. An inventory comparison alone cannot establish identical text for all 63 lemmas.

## Release decisions

The offline integrity check validates the recovered subset. The full gate additionally requires complete Table 19 files along with the archived trial series. The full gate also runs the strict benchmark audit to check coverage of Table 7 streams. Inspect the source of any new rows, diagnostic warnings, permissions, citations and revised claims before a release. Never copy printed values into a trial ledger or backdate a rerun. See the [reproduction guide](../START_HERE_JA.md).

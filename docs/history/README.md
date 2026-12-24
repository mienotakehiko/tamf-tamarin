# Evidence from the earlier drafts and kits

The [six source archives](received.tsv) were checked against the 22 December FAC manuscript and the previous candidate. ZIP and tar.gz copies of rev078 have the same 21 files. Both copies of rev082 have the same 269 files. Preserve both original containers for provenance. They add no independent measurements.

## Table 19 in the first three intakes

**Update, fourth intake.** The [original model and log sets](../../measurements/notions/README.md) have since been recovered. The following notes describe what was knowable from the drafts alone. The primary logs establish a 3,600 s limit for the 20 cells.

[Paper targets](paper_targets.tsv) and the [reported repeat summary](paper_repeat_summary.tsv) contain **manuscript transcriptions only**. Do not import them into a trial ledger. The records are outside measurements/notions. They identify the experiment to recover.

| Earliest supplied occurrence | Repeated in | What the draft says |
|---|---:|---|
| rev008, overall-results and modeling-results | 62 TeX files | All 20 times and five LOC percentages agree with Table 19. |
| rev035, notion-repeat-stability | 41 TeX files | Four aggregate repeat-time means and the averages of the per-row coefficients of variation. |
| rev036, direct-delta-results | 40 TeX files | The five changed-line counts agree with Table 19. |

[Draft hashes and coverage](paper_history.tsv) distinguish alternative files with the same basename. A revision number can occur more than once. Agreement across these drafts indicates textual continuity. The number of measured trials cannot be inferred from the number of drafts.

The fourth condition was labelled full_tamf. The old reports describe two additional timing repetitions and a separate status/memory check. Keep any recovered observations in their own series until the aggregation procedure is known. The FAC percentages 28 and 20 are consistent with rounding 27.51 and 20.12 from the earlier average row CV column. The subsequent JSON records and timing script identify the two times and population standard deviation per cell.

The earliest inspected draft mentions a 900 s limit, Tamarin 1.12.0 and a Linux cloud worker. The two rev077 files describe a 300 s limit in a six-notion section. The description of IND-CCA also changed from adaptive to non-adaptive. Check original commands, inputs and output before assigning any of these settings. The later adaptive IND-CCA2 files cannot authenticate the earlier five-notion suite.

## Cross-checks that do have underlying records

- All 245 files in the rev082 timeout-curve directory match P2-a. The four original inputs, patch identities and archived labels agree. Earlier rev078 patches do not replace the final versions.
- The rev082 [path map](audit_map.tsv) identifies 48 paths in the 149-file legacy TLS inventory that duplicate KEMTLS. Removing these leaves 101. With KEMTLS and the seven 5G-AKA files the total is 156. We normalized three 5G directory names and checked all four marks at each path. All 624 decisions agree. The historical and restored parsers need not be identical. This is distinct from an independent human classification.
- The historical client and server patch checks both report PASS and count 19 and 21 new flat fact occurrences. The distributed copies replace local paths with actual patch hashes. This is a syntactic check. A2 remains open.
- The Day 6 package contains the five PL-1 inputs and copies of the earlier sessions. The [two raw diagnostic snapshots](diagnostic_copies.tsv) have different sizes. The 34,289,563-byte stream is an exact prefix of the 95,150,784-byte stream. Treat this as one diagnostic. 615.603 s is the elapsed time recorded by the outer command with exit status 124. Neither the duration of every descendant process nor the cause of the longer stream is known. The original captures remain in the author archive.

## Rechecking

Run from the repository root. The first command compares the distributed records. The second parses the old drafts and verifies original files in the private collection. Do not upload the private collection.

```bash
python3 scripts/check_history.py
python3 scripts/check_history.py --archive-dir "$HOME/TAMF_A1_PRIVATE/archives"
```

Use scripts/check_notions.py to verify the fourth intake. A draft comparison alone cannot verify a measurement. Neither command starts Tamarin.

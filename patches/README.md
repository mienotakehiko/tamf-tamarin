# Six edits on pinned upstream trees

Run `bash scripts/fetch_external.sh` then `python3 scripts/materialize_variants.py` in a clean repository root. The script reads [edits.json](edits.json), verifies every input, applies edits to fresh copies and checks all generated hashes and [reference results](checks.json). It never modifies an upstream clone. The output is local to `work/variants/`. Pass a fresh `--out` if that path already exists.

| Variant | Target | Files | Added | Removed | U0 | U3 |
|---|---|---:|---:|---:|---:|---:|
| client_flat | PL-1 | 1 | 38 | 19 | 21 | 16 |
| client_structured | PL-1 | 2 | 5 | 0 | 5 | 5 |
| server_flat | PL-1 | 1 | 44 | 21 | 21 | 17 |
| server_structured | PL-1 | 2 | 5 | 0 | 5 | 5 |
| structured | P2-K and M-A1, both sides | 3 | 6 | 0 | 6 | 6 |
| tls_structured | P2-T and M-A2, both sides | 3 | 6 | 0 | 6 | 6 |

The flat client adds 19 fact occurrences and rewrites 19 lines with a comma. The flat server adds 21 occurrences and rewrites 21 lines. Two closing brackets move to lines of their own, so 21 + 42 + 2 gives 65. The four single edits reproduce Table 15 and Table 16. Both structured endpoints share the same four edits to the state definition. Applying the two patches in sequence would attempt those edits twice.

The baseline state has 32 fields and the combined KEMTLS state has 33. The writer is `client_recv_server_hello`. The 12-rule client file keeps the same SessionKey line. L3 covers the net counts of In, Out, !Ltk and Fr. These are syntactic checks.

The distributed edits describe original line numbers, punctuation operations and new content. They omit upstream context lines. The local .patch files are regenerated with Git and may have different headers and order from the archived patches. The immutable identifiers for the original patches and the modified files are in edits.json. Keep the local diffs, upstream trees and generated theories out of version control. Draft 21 also uses the archived normalizer for both generated theories.

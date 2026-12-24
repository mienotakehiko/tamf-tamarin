# The three public repositories

The manuscript audits three public collections of Tamarin models. This
repository does not copy them.

| Local directory | Repository | Commit | Audited path |
|---|---|---|---|
| `external/kemtls-tls13tamarin` | https://github.com/kemtls/KEMTLS-TLS13Tamarin | `627744491482c497f853f69681dc67135ffa5e30` | `src/kemtls` |
| `external/tls13tamarin` | https://github.com/tls13tamarin/TLS13Tamarin | `67262370672b2cbcc461179e9d3e87eddcfcb999` | `src` |
| `external/tamarin-prover` | https://github.com/tamarin-prover/tamarin-prover | `82780bbaf3328a45f624ddb41e51bf75425f851c` (release 1.12.0) | `examples/ccs18-5G` |

```bash
bash scripts/fetch_external.sh
```

The script clones each repository, checks out the commit and compares the
result with the pinned hash. It builds nothing and runs no file of the three
repositories. The download needs about 600 MB.

## Notes on the populations

- KEMTLS-TLS13Tamarin keeps copies of the four draft models of TLS13Tamarin
  next to its own model. The audit of the manuscript reads the TLS13Tamarin
  files from the TLS13Tamarin repository. The copies give the same marks.
- The directory `examples/ccs18-5G` holds seven model files and 46 stored
  proof files. The audit covers the seven model files. The option
  `--exclude-dir proofs` leaves out the stored proofs.
- `scripts/lemma_inventory.py` expands m4 sources. m4 can run shell commands
  through the macros `syscmd` and `esyscmd`. The script refuses to expand a
  tree that mentions these macros.

## Model variants for the dynamic runs

The bounded runs compare the baseline of each model with a structured
variant. The structured variant results from the structured patch of
`patches/`. For the draft 21 model both variants also receive the renaming of
the term `sg` of the client state to `ClientSgState(sg)`, which the manuscript
describes. Run `python3 scripts/materialize_variants.py` to apply the hash-checked edits and the historical normalization in a fresh local directory.

## Licences

KEMTLS-TLS13Tamarin and TLS13Tamarin ship no licence file. The Tamarin Prover
is under the GNU General Public License, version 3.

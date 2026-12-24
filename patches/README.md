# Patches

The manuscript measures two encodings of one change in KEMTLS-TLS13Tamarin at
commit `627744491482c497f853f69681dc67135ffa5e30`. The change adds the context
tuple `<'kdf_context', ess, nc, ns>` to the handshake.

| File | Encoding | Reported size |
|---|---|---|
| `kemtls-kdfctx-flat.patch` | new fact `KdfContext` on the rules of client and server | client 57 changed lines and 21 hunks without context, server 65 changed lines and 21 hunks |
| `kemtls-kdfctx-structured.patch` | new field `kdf_ctx` in `state.m4i` | 5 changed lines and 5 hunks without context per hotspot, 6 added lines in 3 files in total |

**The patch files are not yet in this tree.** A reader needs them to check the
reported sizes and the static check of the manuscript.

Once the files are here, the following commands regenerate the numbers.

```bash
git -C external/kemtls-tls13tamarin apply --numstat ../../patches/kemtls-kdfctx-flat.patch
git -C external/kemtls-tls13tamarin apply --numstat ../../patches/kemtls-kdfctx-structured.patch
python3 scripts/check_patch.py \
    --flat patches/kemtls-kdfctx-flat.patch \
    --structured patches/kemtls-kdfctx-structured.patch \
    --only client_basic.m4i --only state.m4i
```

A patch in unified diff format repeats lines of the upstream files.
KEMTLS-TLS13Tamarin ships no licence file. Ask its authors before you publish
patches that contain their lines.

#!/usr/bin/env bash
# Regenerate every static number of the paper from the pinned public sources.
# The script needs git, m4 and Python 3.8 or later. It never starts Tamarin.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
K=external/kemtls-tls13tamarin/src/kemtls
T=external/tls13tamarin/src
G=external/tamarin-prover/examples/ccs18-5G
A=measurements/audit
for d in "$K" "$T" "$G"; do
  [[ -d "$d" ]] || { echo "missing $d. Run scripts/fetch_external.sh first." >&2; exit 1; }
done
mkdir -p "$A" measurements/inventory measurements/adaptation measurements/ablation

echo "== audit rules R1 to R4"
$PY scripts/audit_tool.py "$K" --json $A/kemtls_r1r4.json --tsv $A/kemtls_r1r4.tsv >/dev/null
$PY scripts/audit_tool.py "$T" --json $A/tls13tamarin_r1r4.json --tsv $A/tls13tamarin_r1r4.tsv >/dev/null
$PY scripts/audit_tool.py "$T" --exclude-dir proofs --json $A/tls13tamarin_r1r4_without_proofs.json >/dev/null
$PY scripts/audit_tool.py "$G" --exclude-dir proofs --json $A/5g_aka_r1r4.json --tsv $A/5g_aka_r1r4.tsv >/dev/null

echo "== rule name detector R1_v2"
REG="--registry registry/tls_family.json --registry registry/5g_aka_family.json"
$PY scripts/audit_tool_v2.py "$K" $REG --json $A/kemtls_r1v2_union.json --tsv $A/kemtls_r1v2_union.tsv >/dev/null
$PY scripts/audit_tool_v2.py "$T" $REG --json $A/tls13tamarin_r1v2_union.json --tsv $A/tls13tamarin_r1v2_union.tsv >/dev/null
$PY scripts/audit_tool_v2.py "$G" --exclude-dir proofs $REG --json $A/5g_aka_r1v2_union.json --tsv $A/5g_aka_r1v2_union.tsv >/dev/null
$PY scripts/audit_tool_v2.py "$G" --exclude-dir proofs --registry registry/tls_family.json --json $A/5g_aka_r1v2_tls_registry_only.json >/dev/null
$PY scripts/audit_tool_v2.py "$G" --exclude-dir proofs --strip-comments $REG --json $A/5g_aka_r1v2_union_comments_stripped.json >/dev/null

echo "== lemma inventory"
( cd "$K/lemmas" && $PY "$OLDPWD/scripts/lemma_inventory.py" --m4 all.m4 --m4-flag=-DPDK --m4-flag=-DBASIC \
    -I .. -I ../model -I . \
    --lemma secret_session_keys --lemma mutual_entity_authentication \
    --lemma injective_mutual_entity_authentication --lemma session_key_agreement \
    --lemma client_finished_running --lemma server_finished_running \
    --lemma unique_running_nonces_source --lemma cert_req_origin \
    --json "$OLDPWD/measurements/inventory/kemtls_all_PDK_BASIC.json" >/dev/null )
( cd "$T/rev21/lemmas" && $PY "$OLDPWD/scripts/lemma_inventory.py" --m4 lemma.m4 --m4-flag=-DCOMPACT_LABELS \
    -I .. -I ../model -I . \
    --lemma secret_session_keys --lemma mutual_entity_authentication \
    --json "$OLDPWD/measurements/inventory/tls13_rev21_lemma_COMPACT_LABELS.json" >/dev/null )

echo "== distance between the draft 21 model and the KEMTLS model"
$PY scripts/adaptation_surface.py external/kemtls-tls13tamarin/src --json measurements/adaptation/kemtls_vs_rev21.json >/dev/null

echo "== correspondence of the benchmark variants"
$PY scripts/verify_correspondence.py --raw models/A_raw.spthy --carrier models/C_state_carrier.spthy --output measurements/ablation/correspondence_A_C.json >/dev/null
$PY scripts/verify_correspondence.py --raw models/B_raw_priority.spthy --carrier models/D_state_priority.spthy --output measurements/ablation/correspondence_B_D.json >/dev/null

echo "== self tests against the numbers of the paper"
$PY tests/test_tools.py | tail -1

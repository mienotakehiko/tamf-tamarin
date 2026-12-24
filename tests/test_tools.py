#!/usr/bin/env python3
"""Self tests for the static tools. They need Python 3.8 or later and no Tamarin.

Run them with `python3 tests/test_tools.py` or with pytest.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "oracle"))

import audit_tool            # noqa: E402
import audit_tool_v2         # noqa: E402
import check_patch           # noqa: E402
import analyse_battery       # noqa: E402
import lemma_inventory       # noqa: E402
import run_ablation          # noqa: E402
import run_bounded           # noqa: E402
import tamf_oracle           # noqa: E402
import verify_correspondence  # noqa: E402

RULE = "rule Step:\n  [ In(x) ] --[ Seen(x) ]-> [ Out(x) ]\n"


def marks(text, path="model/file.spthy"):
    v = audit_tool.audit_text(text, path)
    return (v.R1, v.R2, v.R3, v.R4)


def test_r1_matches_whole_words_and_also_comments():
    assert marks("// Reveal the key\n" + RULE)[0]
    assert marks("rule X:\n [ Attacker_Knows(k) ] --> [ ]\n")[0]


def test_r1_misses_a_rule_name_with_an_underscore():
    text = "rule Reveal_Ltk:\n  [ !Ltk(A, k) ] --> [ Out(k) ]\n"
    assert not marks(text)[0]


def test_r1_exception_needs_the_literal_carrier_form():
    assert not marks("// Reveal\nState_{a, b}\n" + RULE)[0]
    assert marks("// Reveal\nState_Client(a)\n" + RULE)[0]


def test_r2_marks_exact_annotations_outside_the_shared_directory():
    lemma = 'lemma helper [reuse]:\n  "All #i. A()@i ==> F"\n'
    assert marks(lemma, "attack/a.spthy")[1]
    assert not marks(lemma, "lemmas/includes/a.m4i")[1]
    combined = 'lemma helper [reuse, use_induction]:\n  "All #i. A()@i ==> F"\n'
    assert not marks(combined, "attack/a.spthy")[1]


def test_r3_marks_a_bare_lemma_and_misses_a_macro_name():
    assert marks('lemma plain:\n  "All #i. A()@i ==> F"\n', "tests/t.m4")[2]
    assert not marks('lemma exists_$1:\n  exists-trace "Ex #i. A()@i"\n', "tests/t.m4")[2]
    assert not marks('lemma plain:\n  "All #i. A()@i ==> F"\n', "lemmas/includes/x.m4i")[2]


def test_r4_needs_a_rule_and_neither_header_nor_include():
    assert marks(RULE)[3]
    assert not marks("// Origin: upstream model\n" + RULE)[3]
    assert not marks("include(state.m4i)\n" + RULE)[3]
    assert not marks('lemma plain [reuse]:\n  "F"\n')[3]


def test_expressions_name_no_repository():
    source = (ROOT / "scripts" / "audit_tool.py").read_text()
    for line in source.splitlines():
        if line.startswith(("R1_", "R2_", "R3_", "R4_")) and "re.compile" in line:
            assert "kemtls" not in line.lower() and "tls13" not in line.lower()


def test_r1v2_reads_rule_names_from_a_registry():
    patterns = audit_tool_v2.load_patterns([
        str(ROOT / "registry" / "tls_family.json"),
        str(ROOT / "registry" / "5g_aka_family.json")])
    tls = "rule Reveal_Ltk:\n  [ !Ltk(A, k) ] --[ RevLtk(A) ]-> [ Out(k) ]\n"
    fiveg = "rule reveal_sk_HN:\n  [ !Sk(H, k) ] --[ Rev(H) ]-> [ Out(k) ]\n"
    other = "rule Register:\n  [ Fr(k) ] --> [ !Ltk(A, k), Out(pk(k)) ]\n"
    assert audit_tool_v2.matching_rules(tls, patterns)
    assert audit_tool_v2.matching_rules(fiveg, patterns)
    assert not audit_tool_v2.matching_rules(other, patterns)
    tls_only = audit_tool_v2.load_patterns([str(ROOT / "registry" / "tls_family.json")])
    assert not audit_tool_v2.matching_rules(fiveg, tls_only)


def test_correspondence_of_the_benchmark_variants():
    for raw, carrier in (("A_raw", "C_state_carrier"), ("B_raw_priority", "D_state_priority")):
        result = verify_correspondence.compare(
            ROOT / "models" / f"{raw}.spthy", ROOT / "models" / f"{carrier}.spthy")
        assert result["overall"] == "PASS", result
        assert result["rules_compared"] == 11, result


def test_lemma_inventory_counts_reuse_lemmas_in_effect():
    theory = (
        'lemma a [sources]:\n "F"\n'
        'lemma b [reuse]:\n "F"\n'
        'lemma c [reuse, use_induction]:\n "F"\n'
        '/* lemma hidden_in_comment [reuse]: */\n'
        'lemma goal [hide_lemma=b]:\n "F"\n')
    report = lemma_inventory.inventory(theory, ["goal", "absent"])
    assert report["lemmas"] == 4
    assert report["annotation_counts"] == {"sources": 1, "reuse": 2, "use_induction": 1}
    goal = report["selected"]["goal"]
    assert goal["reuse_lemmas_before"] == 2
    assert goal["hidden_by_hide_lemma"] == 1
    assert goal["reuse_lemmas_in_effect"] == 1
    assert report["selected"]["absent"] == {"present": False}


def test_bounded_run_classification():
    summary = (
        "  helper (all-traces): analysis incomplete (1 steps)\n"
        "  secret_session_keys (all-traces): verified (372 steps)\n")
    c = run_bounded.classify
    assert c("secret_session_keys", summary, "", 0, False) == {"outcome": "VERIFIED", "steps": 372}
    assert c("helper", summary, "", 0, False)["outcome"] == "ERROR"
    falsified = "  goal (all-traces): falsified - found trace (9 steps)\n"
    assert c("goal", falsified, "", 0, False)["outcome"] == "FALSIFIED"
    assert c("goal", "", "tamarin-prover: Heap exhausted;", 251, False)["outcome"] == "HEAP_LIMIT"
    assert c("goal", "", "", -1, True)["outcome"] == "TIMEOUT"


def test_ablation_classification_needs_every_lemma_verified():
    done = "  Observational_equivalence (all-traces): verified (1081 steps)\n"
    assert run_ablation.classify(done) == "VERIFIED"
    open_ = done + "  other (all-traces): analysis incomplete (1 steps)\n"
    assert run_ablation.classify(open_) == "INCOMPLETE"
    assert run_ablation.classify("") == "ERROR"


def test_battery_decision_rule():
    d = analyse_battery.decide
    assert d(0, 0) == "PRIMARY"
    assert d(0, 2) == "PARTIAL_PRIMARY"
    assert d(0, 3) == "MIXED" and d(1, 0) == "MIXED"
    assert d(0, 9) == "SECONDARY" and d(8, 0) == "SECONDARY"


def test_recorded_battery_medians():
    import csv
    import statistics
    path = ROOT / "measurements" / "robustness-battery" / "runs" / "summary.tsv"
    cells = {}
    with path.open() as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            cells.setdefault((row["variant"], row["heuristic"]), []).append(row)
    expected = {("A", "s"): (0, 297.81, 4.89), ("A", "S"): (0, 298.07, 5.14),
                ("A", "c"): (0, 296.43, 4.87), ("A", "C"): (0, 295.39, 5.09),
                ("C", "s"): (3, 58.40, 1.02), ("C", "S"): (0, 297.22, 21.22),
                ("C", "c"): (0, 295.63, 22.08), ("C", "C"): (0, 294.96, 8.07)}
    for key, (verified, wall, rss) in expected.items():
        rows = cells[key]
        assert len(rows) == 3
        assert sum(r["outcome"] == "VERIFIED" for r in rows) == verified
        assert round(statistics.median(float(r["wall_s"]) for r in rows), 2) == wall
        assert round(statistics.median(int(r["rss_kb"]) for r in rows) / 1024 / 1024, 2) == rss
    assert all(r["outcome"] not in ("VERIFIED", "TIMEOUT") for h in "p" for v in "AC" for r in cells[(v, h)])


def test_patch_check_on_two_small_patches():
    flat = (
        "--- a/client.m4i\n+++ b/client.m4i\n"
        "@@ -1 +1,2 @@\n-    [ State(C1, tid), In(m) ]\n+    [ State(C1, tid), In(m),\n"
        "+      KdfContext(tid, <'kdf_context', ess, nc, ns>) ]\n")
    structured = (
        "--- a/state.m4i\n+++ b/state.m4i\n"
        "@@ -1,0 +2 @@\n+kdf_ctx, dnl context\n+kdf_ctx = '0'\n+prev_kdf_ctx, dnl\n"
        "+kdf_ctx = prev_kdf_ctx\n--- a/client.m4i\n+++ b/client.m4i\n"
        "@@ -5,0 +6 @@\n+    kdf_ctx = <'kdf_context', ess, nc, ns>\n")
    r = check_patch.check(flat, structured, "<'kdf_context', ess, nc, ns>", "KdfContext", "kdf_ctx")
    assert r["L1_same_tuple"]
    assert r["L2_flat_lines_with_fact"] == 1
    assert r["L2_structured_clauses_found"] == 5
    assert r["L3_net_new_interface_facts"]["flat"] == {"In": 0, "Out": 0, "!Ltk": 0, "Fr": 0}
    assert r["changed_lines"] == {"flat": 3, "structured": 5}
    leaky = flat + "+    [ Out(ess) ]\n"
    assert check_patch.check(leaky, structured, "<'kdf_context', ess, nc, ns>", "KdfContext", "kdf_ctx")[
        "L3_net_new_interface_facts"]["flat"]["Out"] == 1


def test_oracle_order_and_log():
    lines = ["0: !KU( ~k ) @ #vk", "1: State_Progress( kid, ph )", "2: Other( x )", "3: Fr( ~n )"]
    assert tamf_oracle.order(lines) == [1, 2, 0, 3]
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "calls.jsonl")
        env = dict(os.environ, TAMF_ORACLE_LOG=log)
        done = subprocess.run([sys.executable, str(ROOT / "oracle" / "tamf_oracle.py"), "goal"],
                              input="\n".join(lines) + "\n", text=True, capture_output=True, env=env)
        assert done.stdout.split() == ["1", "2", "0", "3"]
        entry = json.loads(pathlib.Path(log).read_text())
        assert entry == {"lemma": "goal", "constraints": 4, "order": [1, 2, 0, 3]}


def test_recorded_static_outputs_match_the_paper():
    audit = ROOT / "measurements" / "audit"
    expect = {"kemtls_r1r4.json": (48, 4, 4, 3, 11, 16),
              "tls13tamarin_r1r4.json": (101, 3, 38, 14, 13, 58),
              "tls13tamarin_r1r4_without_proofs.json": (81, 3, 18, 8, 13, 38),
              "5g_aka_r1r4.json": (7, 0, 1, 7, 7, 7)}
    for name, (n, r1, r2, r3, r4, any_) in expect.items():
        r = json.loads((audit / name).read_text())
        t = r["totals"]
        assert (r["n_files"], t["R1"], t["R2"], t["R3"], t["R4"], t["any"]) == (n, r1, r2, r3, r4, any_), name
    for name, count in {"kemtls_r1v2_union.json": 4, "tls13tamarin_r1v2_union.json": 4,
                        "5g_aka_r1v2_union.json": 5, "5g_aka_r1v2_tls_registry_only.json": 0,
                        "5g_aka_r1v2_union_comments_stripped.json": 4}.items():
        assert json.loads((audit / name).read_text())["R1_v2_files"] == count, name
    inv = ROOT / "measurements" / "inventory"
    k = json.loads((inv / "kemtls_all_PDK_BASIC.json").read_text())
    assert (k["rules"], k["lemmas"], k["annotation_counts"]["reuse"]) == (52, 145, 112)
    effects = sorted(k["selected"][n]["reuse_lemmas_in_effect"] for n in (
        "secret_session_keys", "mutual_entity_authentication",
        "injective_mutual_entity_authentication", "session_key_agreement"))
    assert effects == [97, 103, 108, 110]
    t = json.loads((inv / "tls13_rev21_lemma_COMPACT_LABELS.json").read_text())
    assert (t["rules"], t["lemmas"], t["annotation_counts"]["reuse"]) == (54, 63, 57)
    assert t["selected"]["secret_session_keys"]["reuse_lemmas_in_effect"] == 44
    assert t["selected"]["mutual_entity_authentication"]["reuse_lemmas_in_effect"] == 51
    s = json.loads((ROOT / "measurements" / "adaptation" / "kemtls_vs_rev21.json").read_text())
    assert [s["layers"][x]["changed_lines"] for x in ("model", "lemmas", "tests", "attack")] == [1036, 837, 216, 4]


def _run_all():
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
        print(f"  ok  {name}")
    print(f"{len(tests)} self tests passed")


if __name__ == "__main__":
    _run_all()

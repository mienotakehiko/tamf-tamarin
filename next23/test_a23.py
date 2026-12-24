"""Offline checks. No external executable, model or real run is needed."""
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import csv
import unittest
import a23

ROW = {"lemma": "exists_A", "quantifier": "exists-trace"}
LINE = "  exists_A (exists-trace): verified (1 steps)\n"
SUMMARY = "summary of summaries:\n" + LINE

class Checks(unittest.TestCase):
    def test_target_only(self):
        self.assertEqual(a23.classify(ROW, SUMMARY, "", 0, False), ("VERIFIED", ""))
        self.assertEqual(a23.classify(ROW, SUMMARY.replace("verified", "falsified - found trace"), "", 0, False)[0], "FALSIFIED")
        for bad in (LINE, SUMMARY + LINE, SUMMARY.replace("exists_A", "exists_AA"),
                    SUMMARY.replace("exists-trace", "all-traces"),
                    SUMMARY.replace("verified", "analysis incomplete")):
            self.assertEqual(a23.classify(ROW, bad, "", 0, False)[0], "ERROR")

    def test_resource_limits(self):
        self.assertEqual(a23.classify(ROW, SUMMARY, "", 1, False)[0], "ERROR")
        self.assertEqual(a23.classify(ROW, SUMMARY, "", 0, True)[0], "TIMEOUT")
        self.assertEqual(a23.classify(ROW, "", "Heap exhausted", 251, False)[0], "HEAP_LIMIT")
        self.assertEqual(a23.classify(ROW, "", "", 251, False)[0], "ERROR")
        self.assertEqual(a23.classify(ROW, "", "", 137, False)[0], "ERROR")

    def test_warning(self):
        log = "  Derivation checks timed out.\n" + SUMMARY + "WARNING: 1 wellformedness check failed!"
        self.assertEqual(a23.classify(ROW, log, "", 0, False), ("VERIFIED", "derivcheck_timeout"))
        self.assertEqual(a23.classify(ROW, log.replace("1 wellformedness check", "2 wellformedness checks"),
                                     "", 0, False)[1], "wellformedness")

    def test_sources_and_hidden(self):
        items = list(a23.read_lemmas("""/* lemma Ignore [reuse]: */
lemma X [reuse]: "..."
lemma Y [sources]: "..."
lemma Z [reuse, hide_lemma=X, heuristic=I]: "..."
lemma A: exists-trace "..."
"""))
        self.assertEqual([r["earlier_reuse"] for r in items], [[], [], [], ["X","Z"]])
        self.assertEqual(items[-1]["quantifier"], "exists-trace")
        self.assertEqual(items[2]["annotation_heuristic"], "I")

    def test_inventory(self):
        with (a23.HERE / "targets.tsv").open() as f:
            rows = list(csv.DictReader(f, dialect="excel-tab"))
        self.assertEqual(len(rows), 412)
        self.assertEqual(len({r["id"] for r in rows}), 412)
        for pair, variants in a23.PAIRS.items():
            for variant in variants:
                lemmas = {r["lemma"] for r in rows if r["variant"] == variant and r["group"] == "A2"}
                self.assertEqual(len(lemmas), 47)
                self.assertIn("exists_C3_cert", lemmas)
        for r in rows:
            src = Path("/plan") / r["theory"]
            cmd = a23.command("tamarin-prover", src, r)
            # A2 follows the upstream tests (S). A3 leaves the ranking to each lemma annotation.
            self.assertEqual([c for c in cmd if c.startswith("--heuristic")],
                             ["--heuristic=S"] if r["group"] == "A2" else [])
            self.assertEqual(r["heuristic_cli"], "S" if r["group"] == "A2" else "none")
            self.assertEqual(cmd[cmd.index("+RTS") - 1], str(src))
        for group, n in (("sources", 18), ("reuse", 112)):
            args = SimpleNamespace(pair="core", group=group, start=1, count=None)
            self.assertEqual(len(a23.subset(rows, args)), n)
            args.start = n + 1
            with self.assertRaises(ValueError):
                a23.subset(rows, args)

    def test_no_overwrite(self):
        with TemporaryDirectory() as temp:
            p = Path(temp) / "local.json"
            a23.dump(p, {})
            with self.assertRaises(FileExistsError):
                a23.dump(p, {"other": 1})
            a23.dump(Path(temp) / "plan.json", [])
            with self.assertRaises(ValueError):
                a23.load(Path(temp))

if __name__ == "__main__":
    unittest.main()

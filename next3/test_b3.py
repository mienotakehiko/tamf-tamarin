"""Offline checks. No process is launched and no study result is produced."""
import csv
import io
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
import b3


class TestB3(unittest.TestCase):
    def test_scope(self):
        jobs = b3.plan()
        self.assertEqual(len(jobs), 22)
        self.assertEqual(len(set(j["job"].lower() for j in jobs)), 22)
        self.assertEqual(sum(j["budget_s"] for j in jobs), 80.5*3600)
        self.assertEqual(len({j["cell"] for j in jobs}), 11)
        for cell in {j["cell"] for j in jobs}:
            self.assertEqual(sorted(j["rep"] for j in jobs if j["cell"] == cell), [2,3])

    def test_reference(self):
        self.assertEqual(b3.sha(b3.REF), b3.REF_SHA)
        with b3.REF.open() as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual({j["cell"] for j in b3.plan()}, {r["cell"] for r in rows})
        self.assertEqual(len(rows), 11)

    def test_flags(self):
        for j in b3.plan():
            cmd = b3.command(j, Path('input'), Path('result'), 'tamarin-prover')
            self.assertIn("--stop-on-trace=dfs", cmd)
            self.assertIn("--derivcheck-timeout=30", cmd)
            if j["experiment"] == "P2-G":
                self.assertEqual(cmd[-4:], ["+RTS", "-N2", "-Sresult/gc.log", "-RTS"])
                self.assertIn("300s", cmd)
                self.assertIn("--diff", cmd)
                self.assertNotIn("--verbose", cmd)
            else:
                self.assertEqual(cmd[-6:], ["+RTS", "-N1", "-M40G", "-c20", "-s", "-RTS"])
                self.assertIn("--prove=" + j["lemma"], cmd)
                self.assertIn("--verbose", cmd)
                self.assertIn("14400s" if j["experiment"] == "P2-K" else "21600s", cmd)

    def test_verdict(self):
        j = b3.plan()[3]
        text = "summary of summaries:\n  "+j["lemma"]+" (all-traces): verified (2 steps)\n"
        self.assertEqual(b3.classify(j, 0, text, ""), "VERIFIED")
        self.assertEqual(b3.classify(j, 0, text.replace("verified","falsified - found trace"), ""), "FALSIFIED")
        self.assertEqual(b3.classify(j, 1, text, ""), "ERROR")
        self.assertEqual(b3.classify(j, 251, "", ""), "ERROR")
        self.assertEqual(b3.classify(j, 251, "", "Heap exhausted;"), "HEAP_LIMIT")
        self.assertEqual(b3.classify(j, 137, "", "Heap exhausted;"), "ERROR")
        self.assertEqual(b3.classify(j, 124, "", ""), "TIMEOUT")
        self.assertEqual(b3.classify(j, 0, text.replace(j["lemma"],"other"), ""), "ERROR")

    def test_gc(self):
        j = b3.plan()[0]
        text = "summary of summaries:\n DiffLemma: Observational_equivalence : verified (2 steps)\n"
        self.assertEqual(b3.classify(j, 0, text, ""), "VERIFIED")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'trace'
            p.write_text("0 1 2147483648 0.1 0.2 1.0 1.5 0 0 (Gen:  0)\n"
                         "0 1 1073741824 0.2 0.4 1.6 2.0 0 0 (Gen:  1)\n")
            m = b3.gc_metrics(p)
            self.assertEqual((m['gc_events'], m['max_observed_live_gib'], m['max_oldest_gen_live_gib'],
                              m['captured_gc_elapsed_pct']), (2,2,1,30))

    def test_no_results(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            self.assertEqual(b3.summarize(Path(d)), 1)
            pending = next(Path(d).rglob('pending.tsv'))
            self.assertEqual(len(pending.read_text().splitlines()), 23)


if __name__ == "__main__":
    unittest.main()

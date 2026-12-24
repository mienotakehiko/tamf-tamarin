"""Unit tests with synthetic labels. These are separate from study results."""
import unittest
from pathlib import Path

from agreement import compare, read_table

BLANK = (Path(__file__).parent / "for_reviewer/blank.tsv").read_bytes()
PATHS = [row.split("\t")[0] for row in BLANK.decode().splitlines()[1:]]


def sheet(paths=PATHS):
    return ("path\tR1\tR2\tR3\tR4\n" +
            "".join(f"{p}\t{i%2}\t{i%2}\t{i%2}\t{i%2}\n" for i, p in enumerate(paths))).encode()


class TestAgreement(unittest.TestCase):
    def test_blank(self):
        with self.assertRaises(ValueError):
            read_table(BLANK, "reviewer")

    def test_wrong_entries(self):
        for data in (sheet(PATHS[:-1]), sheet(PATHS + PATHS[:1]),
                     sheet(PATHS[1:] + ["absent.m4"]), sheet().replace(b"\t0", b"\t2", 1)):
            with self.assertRaises(ValueError):
                read_table(data, "reviewer")

    def test_identical(self):
        a = read_table(sheet(), "reviewer")
        result = compare(a, a)
        self.assertEqual((result["decisions"], result["agreed"], result["macro_kappa"]), (192, 192, 1))

    def test_disagree(self):
        a = read_table(sheet(), "reviewer")
        b = {k: (1-v[0], v[1], v[2], v[3]) for k, v in a.items()}
        result = compare(a, b)
        self.assertEqual(result["per_rule"]["R1"]["kappa"], -1)
        self.assertEqual(result["macro_kappa"], 0.5)
        self.assertEqual(result["agreed"], 144)
        self.assertEqual(len(result["disagreements"]), 48)

    def test_unequal_margins(self):
        a = read_table(sheet(), "reviewer")
        b = dict(a)
        b[PATHS[0]] = (1, 0, 0, 0)
        result = compare(a, b)
        self.assertAlmostEqual(result["per_rule"]["R1"]["kappa"], 23/24)
        self.assertAlmostEqual(result["macro_kappa"], 95/96)
        self.assertEqual(result["agreed"], 191)

    def test_constant(self):
        a = {path: (0, 0, 0, 0) for path in PATHS}
        r = compare(a, a)
        self.assertIsNone(r["macro_kappa"])
        self.assertEqual(r["agreed"], 192)

    def test_historical_and_audit_formats(self):
        import csv
        import io
        from agreement import HEADERS
        a = read_table(sheet(), "reviewer")
        for kind in ("historical", "audit"):
            f = io.StringIO()
            w = csv.writer(f, delimiter="," if kind == "historical" else "\t")
            w.writerow(HEADERS[kind])
            for name, v in reversed(list(a.items())):
                w.writerow([name, *("Yes" if x else "No" for x in v)] if kind == "historical"
                           else [name, "group", *v, int(any(v))])
            self.assertEqual(read_table(f.getvalue().encode(), kind), a)


if __name__ == "__main__":
    unittest.main()

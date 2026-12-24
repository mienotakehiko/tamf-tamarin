"""Synthetic comparisons only. No model or study output is read."""
import unittest
from compare_audits import RULES, differences, validate_report, TOOL_HASH


def fixture():
    rows = [{"path": f"example-{i}", "R1": i == 0, "R2": False, "R3": False,
             "R4": False, "any": i == 0} for i in range(48)]
    return {"files": rows, "n_files": len(rows), "tool_sha256": TOOL_HASH,
            "excluded_dirs": [], "totals": {r: sum(row[r] for row in rows) for r in (*RULES, "any")}}


class TestComparison(unittest.TestCase):
    def test_equal_totals_different_files(self):
        a, b = fixture(), fixture()
        paths = {x["path"] for x in a["files"]}
        for r in ("R1", "any"):
            b["files"][0][r] = False
            b["files"][1][r] = True
        left, right = validate_report(a, paths), validate_report(b, paths)
        self.assertEqual(a["totals"], b["totals"])
        self.assertEqual(differences(left, right), [("example-0", "R1", 1, 0),
                                                     ("example-1", "R1", 0, 1)])
        self.assertEqual(differences(left, left), [])

    def test_missing_file(self):
        with self.assertRaises(ValueError):
            differences({"one": {}}, {"two": {}})

    def test_inconsistent_marks(self):
        a = fixture()
        a["files"][2]["any"] = True
        with self.assertRaises(ValueError):
            validate_report(a, {x["path"] for x in a["files"]})


if __name__ == "__main__":
    unittest.main()

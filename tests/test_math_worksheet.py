"""Tests for skills/math-worksheet/scripts/worksheet.py."""
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from tests.helpers import ROOT


SCRIPT = ROOT / "skills" / "math-worksheet" / "scripts" / "worksheet.py"
SPEC = importlib.util.spec_from_file_location("math_worksheet", SCRIPT)
WORKSHEET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WORKSHEET)


def make(*patterns, count=None):
    args = SimpleNamespace(count=count, remainders=False, carry=None)
    return WORKSHEET.generate([WORKSHEET.parse_pattern(p) for p in patterns], args)


class GeneratedProblemsTest(unittest.TestCase):
    def test_one_digit_addition_fills_100_different_problems(self):
        problems = make("0-9 + 0-9")

        self.assertEqual(len(problems), 100)
        self.assertEqual(len(set(problems)), 100)

    def test_swapped_problems_of_the_same_size_both_appear(self):
        problems = make("1-9 * 1-9", count=81)

        self.assertIn((5, "*", 3), problems)
        self.assertIn((3, "*", 5), problems)

    def test_number_with_more_digits_is_on_top(self):
        for op in "+*":
            problems = make(f"1-9 {op} 10-99", f"10-99 {op} 1-9", count=200)

            self.assertEqual(len(set(problems)), 200)
            for a, _, b in problems:
                self.assertGreaterEqual(len(str(a)), len(str(b)))

    def test_stops_when_no_different_problems_are_left(self):
        problems = make("12 * 2-4", "2-4 * 12", count=10)

        self.assertCountEqual(problems, [(12, "*", 2), (12, "*", 3), (12, "*", 4)])


class ProblemFileTest(unittest.TestCase):
    def test_repeated_lines_are_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "problems.txt"
            path.write_text("1/4 + 2/4\n2.5 * 4\n1/4  +  2/4\n\n2.5 * 4\n", encoding="utf-8")

            problems, repeats = WORKSHEET.read_problems(str(path))

        self.assertEqual(problems, ["1/4 + 2/4", "2.5 * 4"])
        self.assertEqual(repeats, 2)


if __name__ == "__main__":
    unittest.main()

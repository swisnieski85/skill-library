"""Tests for skills/math-worksheet/scripts/worksheet.py."""
import importlib.util
from types import SimpleNamespace
import unittest

from tests.helpers import ROOT


SCRIPT = ROOT / "skills" / "math-worksheet" / "scripts" / "worksheet.py"
SPEC = importlib.util.spec_from_file_location("math_worksheet", SCRIPT)
WORKSHEET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WORKSHEET)


class GeneratedProblemsTest(unittest.TestCase):
    def test_one_digit_addition_defaults_to_100_with_duplicates(self):
        args = SimpleNamespace(count=None, remainders=False, carry=None)
        problems = WORKSHEET.generate([WORKSHEET.parse_pattern("0-9 + 0-9")], args)

        self.assertEqual(len(problems), 100)
        self.assertLess(len(set(problems)), 100)

    def test_exact_count_allows_duplicates(self):
        args = SimpleNamespace(count=100, remainders=False, carry=None)
        problems = WORKSHEET.generate([WORKSHEET.parse_pattern("0-9 + 0-9")], args)

        self.assertEqual(len(problems), 100)


if __name__ == "__main__":
    unittest.main()

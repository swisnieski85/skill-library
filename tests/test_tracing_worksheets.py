"""Tests for skills/tracing-worksheets/scripts/tracing.py."""
import importlib.util
import re
import subprocess
import sys
import unittest

from tests.helpers import ROOT, TempFolderTest


SCRIPT = ROOT / "skills" / "tracing-worksheets" / "scripts" / "tracing.py"
SPEC = importlib.util.spec_from_file_location("tracing_worksheets", SCRIPT)
TRACING = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TRACING)


def run(*args, folder):
    out = folder / "sheet.pdf"
    result = subprocess.run([sys.executable, str(SCRIPT), "--title", "Test", *args, "--out", str(out), "--no-open"],
                            capture_output=True, text=True)
    return result, out


class ExpandTest(unittest.TestCase):
    def test_letter_ranges_give_one_row_per_letter(self):
        self.assertEqual(TRACING.expand("A-Z"), [chr(c) for c in range(ord("A"), ord("Z") + 1)])
        self.assertEqual(TRACING.expand("a-c"), ["a", "b", "c"])

    def test_pairs(self):
        self.assertEqual(TRACING.expand("Aa-Cc"), ["Aa", "Bb", "Cc"])

    def test_number_range_gives_one_row_per_number(self):
        self.assertEqual(TRACING.expand("1-12"), [str(n) for n in range(1, 13)])

    def test_other_text_is_one_row(self):
        self.assertEqual(TRACING.expand("Leo"), ["Leo"])
        self.assertEqual(TRACING.expand("A-z"), ["A-z"])


class GlyphTest(unittest.TestCase):
    def test_every_letter_and_digit_has_a_glyph(self):
        for char in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789":
            self.assertIn(char, TRACING.GLYPHS)

    def test_glyphs_stay_between_the_lines(self):
        for char, (width, strokes) in TRACING.GLYPHS.items():
            low = -0.46 if char in TRACING.DESCENDERS else -0.06
            for x, y in (point for points in strokes for point in points):
                with self.subTest(char=char, point=(x, y)):
                    self.assertTrue(-0.01 <= x <= width + 0.01)
                    self.assertTrue(low <= y <= 1.01)


class LayoutTest(unittest.TestCase):
    def test_numbers_fit_on_one_page(self):
        items = TRACING.expand("0-9")
        size = TRACING.choose_size(items)
        self.assertEqual(TRACING.page_count(items, len(items), size), 1)
        self.assertGreaterEqual(size, TRACING.MIN_SIZE)

    def test_capitals_use_the_fewest_pages_at_a_beginner_size(self):
        items = TRACING.expand("A-Z")
        size = TRACING.choose_size(items)
        self.assertEqual(TRACING.page_count(items, len(items), size), 3)
        self.assertTrue(TRACING.MIN_SIZE <= size <= TRACING.MAX_SIZE)

    def test_long_text_gets_smaller_letters(self):
        size = TRACING.choose_size(["Maximiliana Rosalind"])
        self.assertLess(size, TRACING.MIN_SIZE)
        self.assertLessEqual(TRACING.item_width("Maximiliana Rosalind") * size, TRACING.ROW_W)

    def test_fill_keeps_copies_together(self):
        self.assertEqual(TRACING.fill(["B", "b"], 7), ["B", "B", "B", "B", "b", "b", "b"])

    def test_pages_are_balanced(self):
        pages = TRACING.split_pages(list(range(26)), 9)
        self.assertEqual([len(page) for page in pages], [9, 9, 8])

    def test_each_row_starts_with_a_model(self):
        slots = TRACING.row_slots(["A"], 60, blank=1)[0]
        self.assertEqual(slots[0], "model")
        self.assertEqual(slots[-1], "blank")
        self.assertIn("trace", slots)

    def test_a_long_word_gets_a_model_row_then_traced_rows(self):
        rows = ["Alexander"] * 3
        self.assertEqual(TRACING.row_slots(rows, 64, blank=0), [["model"], ["trace"], ["trace"]])

    def test_rows_end_with_space_to_write_alone_by_default(self):
        self.assertEqual(TRACING.row_slots(["A"], 55)[0][-1], "blank")
        self.assertEqual(TRACING.row_slots(["Alexander"] * 3, 64), [["model"], ["trace"], ["blank"]])

    def test_blank_never_takes_the_only_traced_copy(self):
        slots = TRACING.row_slots(["Leo"], 64, blank=5)[0]
        self.assertEqual(slots.count("trace"), 1)


class ScriptTest(TempFolderTest):
    def page_count(self, path):
        return int(re.search(rb"/Type /Pages /Kids \[[^\]]*\] /Count (\d+)", path.read_bytes())[1])

    def test_capital_letters_make_a_three_page_pdf(self):
        result, out = run("A-Z", folder=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.page_count(out), 3)
        self.assertIn("26 rows on 3 pages", result.stdout)

    def test_one_letter_fills_the_page(self):
        result, out = run("B", "b", folder=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.page_count(out), 1)
        rows = int(re.match(r"(\d+) rows", result.stdout)[1])
        self.assertGreaterEqual(rows, 6)

    def test_no_fill_keeps_one_row_each(self):
        result, _ = run("B", "b", "--no-fill", folder=self.tmp)
        self.assertIn("2 rows on 1 page", result.stdout)

    def test_rows_that_cannot_repeat_evenly_are_not_filled(self):
        result, _ = run("A-F", folder=self.tmp)
        self.assertIn("6 rows on 1 page", result.stdout)

    def test_unknown_characters_are_refused(self):
        result, out = run("Leo@", folder=self.tmp)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("'@'", result.stderr)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

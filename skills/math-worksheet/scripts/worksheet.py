"""Make a one-page, printable PDF math worksheet. Standard library only.

  worksheet.py --title "Two-Digit Multiplication" "10-99 * 10-99"
  worksheet.py --title "Adding Fractions" --problems fractions.txt

See SKILL.md for the problem patterns.
"""
import argparse
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

PAGE_W, PAGE_H, MARGIN, HEADER = 612, 792, 36, 46  # US Letter, in points
MAX_DEFAULT = 100  # most problems on a sheet when the user gives no number
FONTS, SMALL_FONTS = range(14, 25), range(10, 14)  # small ones only when nothing else fits
WRITE = 20  # height a child needs to write one line of digits
BLANK = 40  # width of an answer blank
SYMBOLS = {"+": "+", "-": "–", "*": "×", "/": "÷"}

# Helvetica character widths, for characters 32 to 126.
WIDTHS = [int(w) for w in """
278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556
556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778
722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278
278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556
556 556 333 500 278 556 500 722 500 500 500 334 260 334 584""".split()]

# The same for Helvetica-Bold.
BOLD_WIDTHS = [int(w) for w in """
278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556
556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778
722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333
278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611
611 611 389 556 333 611 556 778 556 556 500 389 280 389 584""".split()]


def text_width(text, size, widths=WIDTHS):
    return sum(widths[ord(c) - 32] if 32 <= ord(c) < 127 else 584 for c in text) * size / 1000


# ---------- Problems ----------

def numbers(text):
    """'6,7,10-12' -> [6, 7, 10, 11, 12]"""
    result = []
    for part in text.split(","):
        low, _, high = part.partition("-")
        result += range(int(low), int(high or low) + 1)
    return result


def parse_pattern(text):
    match = re.fullmatch(r"([\d,-]+) ([-+*/]) ([\d,-]+)(?: = ([\d,-]+))?", text.strip())
    if not match:
        sys.exit(f'Cannot read the pattern "{text}". Example: "10-99 * 2-9"')
    a, op, b, answers = match.groups()
    return numbers(a), op, numbers(b), set(numbers(answers)) if answers else None


def solve(a, op, b):
    return {"+": a + b, "-": a - b, "*": a * b, "/": a // b if b else -1}[op]


def has_carry(a, op, b):
    """True if an addition carries or a subtraction borrows."""
    while a or b:
        x, y = a % 10, b % 10
        if (op == "+" and x + y > 9) or (op == "-" and x < y):
            return True
        a, b = a // 10, b // 10
    return False


def key(problem):
    """Equal for two problems that count as the same, such as 9 + 5 and 5 + 9."""
    text = problem if isinstance(problem, str) else "{} {} {}".format(*problem)
    text = " ".join(text.split())
    for op in "+*":
        terms = text.split(f" {op} ")
        if len(terms) > 1 and not any(re.search(r" [-+*/=] ", t) for t in terms):
            return op, tuple(sorted(terms))
    return text


def draw_problem(pattern, seen, same, args):
    a_values, op, b_values, answers = pattern
    for _ in range(20000):
        a, b = random.choice(a_values), random.choice(b_values)
        answer = solve(a, op, b)
        if answer < 0 or (answers and answer not in answers):
            continue
        if op == "/" and a % b and not args.remainders:
            continue
        if args.carry and op in "+-" and has_carry(a, op, b) != (args.carry == "always"):
            continue
        if same((a, op, b)) not in seen:
            return a, op, b
    return None


def generate(patterns, args):
    """Take problems from each pattern in turn, so that a mixed sheet is balanced.
    They stay in that order, so any first part of the list is balanced too."""
    problems, seen, same, live = [], set(), key, list(patterns)
    while len(problems) < (args.count or MAX_DEFAULT):
        for pattern in list(live):
            problem = draw_problem(pattern, seen, same, args)
            if problem:
                seen.add(same(problem))
                problems.append(problem)
            else:
                live.remove(pattern)
        if not live:
            # Out of different problems. Repeat some only to reach a number the user asked for:
            # swapped ones first (5 + 9 after 9 + 5), then exact repeats.
            if not args.count or not problems:
                break
            seen, same, live = set(problems) if same is key else set(), tuple, list(patterns)
    return problems


def default_total(pool, style):
    """The number of problems when the user gives none: the usual number for this
    difficulty, changed so that every row of the grid is full at the same font size."""
    wanted = min(default_count(p) for p in pool)
    if len(pool) <= wanted:
        return len(pool)  # every different problem; a shorter sheet is fine
    best = find_layout(pool[:wanted], style, FONTS)
    if not best:
        return wanted

    def fills_grid(n):
        layout = find_layout(pool[:n], style, FONTS, full_first=True)
        return layout and layout[0] * layout[1] == n and layout[2] >= best[2]

    columns, rows = best[:2]
    for n in (wanted, columns * rows):
        if n <= len(pool) and fills_grid(n):
            return n
    return next((n for n in range(wanted - 1, 0, -1) if fills_grid(n)), wanted)


def is_fact(problem):
    """True for a basic fact: both small numbers are 12 or less (12 x 12, 17 - 8)."""
    a, op, b = problem
    other = solve(a, op, b) if op in "-/" else a
    return b <= 12 and other <= 12 and not (op == "/" and a % b)


def default_count(problem):
    a, op, b = problem
    if is_fact(problem):
        return 100
    if op in "+-":
        return 60 if max(a, b) < 100 else 40
    if op == "*" and min(a, b) < 10:
        return 40
    return 25


def read_problems(path):
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
    unique = {}
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        unique.setdefault(key(line), line)
    if len(unique) < len(lines):
        repeats = [line for line in lines if unique[key(line)] is not line]
        sys.exit("Replace these repeated problems: " + "; ".join(repeats))
    return lines


# ---------- Drawing ----------

class Page:
    def __init__(self):
        self.ops = []

    def text(self, x, y, text, size, font="F1"):
        text = re.sub(r"([\\()])", r"\\\1", text)
        self.ops.append(f"BT /{font} {size:.1f} Tf {x:.1f} {y:.1f} Td ({text}) Tj ET")

    def line(self, *points):
        path = " ".join(f"{x:.1f} {y:.1f} {'l' if i else 'm'}" for i, (x, y) in enumerate(points))
        self.ops.append(f"{path} S")

    def save(self, path):
        stream = "\n".join(self.ops).encode("cp1252", "replace")
        font = "<< /Type /Font /Subtype /Type1 /BaseFont /{} /Encoding /WinAnsiEncoding >>"
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>".encode(),
            b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
            font.format("Helvetica").encode(),
            font.format("Helvetica-Bold").encode(),
        ]
        out, offsets = bytearray(b"%PDF-1.4\n"), []
        for number, body in enumerate(objects, 1):
            offsets.append(len(out))
            out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
        out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
        out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
        Path(path).write_bytes(out)


class Stacked:
    """9 over 5 with a line below, or a long-division bracket."""

    def size(self, problem, font):
        a, op, b = problem
        digit = text_width("0", font)
        if op == "/":
            return digit * len(f"{a}{b}") + 0.6 * font + 8, 1.2 * font + 3 * WRITE
        longest = max(len(str(n)) for n in (a, b, solve(a, op, b)))
        partial_products = len(str(b)) if op == "*" and b > 9 and not is_fact(problem) else 0
        return digit * longest + 0.9 * font + 6, 2.3 * font + (1 + partial_products) * WRITE + 4

    def draw(self, page, problem, left, top, width, font):
        a, op, b = problem
        right = left + width - 3
        if op == "/":
            base = top - WRITE - font
            start = right - text_width(str(a), font)
            page.text(start, base, str(a), font)
            page.text(start - 0.4 * font - text_width(str(b), font), base, str(b), font)
            bar = start - 0.2 * font
            page.line((bar, base - 0.2 * font), (bar, base + 0.95 * font), (right + 3, base + 0.95 * font))
            return
        page.text(right - text_width(str(a), font), top - font, str(a), font)
        page.text(right - text_width(str(b), font), top - 2.1 * font, str(b), font)
        page.text(left + 3, top - 2.1 * font, SYMBOLS[op], font)
        page.line((left, top - 2.3 * font), (right + 3, top - 2.3 * font))


class Inline:
    """42 / 6 = ____ on one line. Fractions such as 3/4 are drawn one number over the other."""

    def parts(self, problem):
        text = problem if isinstance(problem, str) else "{} {} {}".format(*problem)
        for op, symbol in SYMBOLS.items():
            text = text.replace(f" {op} ", f" {symbol} ")
        if "=" not in text:
            text += " = "
        return [part for part in re.split(r"(\d+/\d+)", text) if part], text.endswith("= ")

    def part_width(self, part, font):
        if re.fullmatch(r"\d+/\d+", part):
            return max(text_width(n, 0.8 * font) for n in part.split("/")) + 4
        return text_width(part, font)

    def size(self, problem, font):
        parts, blank = self.parts(problem)
        width = sum(self.part_width(part, font) for part in parts) + (BLANK if blank else 0)
        height = 2.4 * font if any(re.fullmatch(r"\d+/\d+", part) for part in parts) else 1.2 * font
        if not blank:
            height += WRITE
        return width, max(height, WRITE)

    def draw(self, page, problem, left, top, width, font):
        parts, blank = self.parts(problem)
        tall = any(re.fullmatch(r"\d+/\d+", part) for part in parts)
        if blank:  # line up the answer blanks in each column
            left += width - self.size(problem, font)[0]
        x, base = left, top - (1.4 if tall else 1) * font
        for part in parts:
            part_width = self.part_width(part, font)
            if re.fullmatch(r"\d+/\d+", part):
                top_number, bottom_number = part.split("/")
                for number, y in ((top_number, 0.48), (bottom_number, -0.42)):
                    offset = (part_width - text_width(number, 0.8 * font)) / 2
                    page.text(x + offset, base + y * font, number, 0.8 * font)
                page.line((x, base + 0.33 * font), (x + part_width, base + 0.33 * font))
            else:
                page.text(x, base, part, font)
            x += part_width
        if blank:
            page.line((x, base - 2), (x + BLANK, base - 2))


def find_layout(problems, style, fonts, full_first=False):
    """Find the columns, rows and font. A last row with at most 2 empty places comes first,
    then the largest font, then the most room around each problem. With full_first, a grid
    with no empty places wins at that font if it leaves at least 3/4 of that room, so that
    the problems are not squeezed into one long column."""
    grid_w, grid_h, count = PAGE_W - 2 * MARGIN, PAGE_H - 2 * MARGIN - HEADER, len(problems)
    layouts = []
    for font in fonts:
        sizes = [style.size(problem, font) for problem in problems]
        need_w, need_h = max(w for w, _ in sizes), max(h for _, h in sizes)
        for columns in range(1, count + 1):
            rows = -(-count // columns)
            room = min(grid_w / columns / (need_w + 12), grid_h / rows / need_h)
            if room >= 1:
                empty = columns * rows - count
                layouts.append(((empty <= 2, font, room), empty, columns, rows, font, need_w, need_h))
    if not layouts:
        return None
    best = max(layouts)
    if full_first:
        full = [layout for layout in layouts if layout[0][:2] == best[0][:2] and not layout[1]
                and layout[0][2] >= 0.75 * best[0][2]]
        best = max(full, default=best)
    return best[2:]


def choose_layout(problems, style):
    layout = find_layout(problems, style, FONTS, True) or find_layout(problems, style, SMALL_FONTS, True)
    if not layout:
        counts = range(len(problems) - 1, 0, -1)
        most = next((n for n in counts if find_layout(problems[:n], style, SMALL_FONTS)), 0)
        sys.exit(f"{len(problems)} of these problems do not fit on one page. The most that fit is {most}.")
    return layout


def draw_sheet(title, problems, style):
    columns, rows, font, need_w, need_h = choose_layout(problems, style)
    cell_w = (PAGE_W - 2 * MARGIN) / columns
    cell_h = (PAGE_H - 2 * MARGIN - HEADER) / rows
    page, top = Page(), PAGE_H - MARGIN
    grid_top = top - HEADER - min(8, cell_h - need_h)
    for label, x, end in (("Name", MARGIN, 310), ("Date", 325, 450), ("Score", 465, 535)):
        page.text(x, top - 34, label, 11)
        page.line((x + text_width(label, 11) + 5, top - 36), (end, top - 36))
    page.text(540, top - 34, f"/ {len(problems)}", 11)
    page.text((PAGE_W - text_width(title, 14, BOLD_WIDTHS)) / 2, top - 11, title, 14, "F2")
    for i, problem in enumerate(problems):
        row, column = divmod(i, columns)
        left = MARGIN + column * cell_w + (cell_w - need_w) / 2
        style.draw(page, problem, left, grid_top - row * cell_h, need_w, font)
    return page, columns, rows, font


def temporary_path(title):
    """A new path in the temp folder. Also deletes worksheets that are more than a day old."""
    folder = Path(tempfile.gettempdir()) / "math-worksheets"
    for old in folder.glob("*.pdf"):
        try:
            if time.time() - old.stat().st_mtime > 24 * 60 * 60:
                old.unlink()
        except OSError:
            pass  # still open in a PDF viewer
    name = re.sub(r"[^\w -]", "", title).strip() or "Worksheet"
    return folder / f"{name} {datetime.now():%Y-%m-%d %H%M%S}.pdf"


def open_file(path):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(path)], check=False)


def main():
    parser = argparse.ArgumentParser(description="Make a one-page PDF math worksheet.")
    parser.add_argument("patterns", nargs="*", help='for example "0-9 + 0-9" "1-144 / 1-12 = 1-12"')
    parser.add_argument("--title", required=True)
    parser.add_argument("--problems", help="text file with one problem per line, or - for stdin")
    parser.add_argument("--count", type=int, help="exact number of problems; the default depends on difficulty")
    parser.add_argument("--carry", choices=["always", "never"], help="carrying and borrowing in + and -")
    parser.add_argument("--remainders", action="store_true", help="allow remainders in division")
    parser.add_argument("--out", help="where to keep the PDF; the default is a temporary file")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()

    if bool(args.patterns) == bool(args.problems):
        parser.error("give either patterns or --problems")
    if args.count is not None and args.count < 1:
        parser.error("--count must be 1 or more")

    if args.problems:
        problems = read_problems(args.problems)[:args.count]
        style = Inline()
    else:
        problems = generate([parse_pattern(p) for p in args.patterns], args)
        if not problems:
            sys.exit("No problems match this request.")
        facts_with_division = all(map(is_fact, problems)) and any(p[1] == "/" for p in problems)
        style = Inline() if facts_with_division else Stacked()
        total = args.count or default_total(problems, style)
        problems = problems[:total]
        different = len({key(p) for p in problems})
        if different < total:
            repeats = f"; {total - different} are swapped or repeated" if args.count else ""
            print(f"Only {different} different problems exist for this request{repeats}.")
        random.shuffle(problems)
    if not problems:
        sys.exit("No problems match this request.")

    page, columns, rows, font = draw_sheet(args.title, problems, style)
    path = Path(args.out) if args.out else temporary_path(args.title)
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)
    print(f"{len(problems)} problems ({columns} columns, {rows} rows, {font} pt): {path}")
    empty = columns * rows - len(problems)
    if empty and args.problems and not args.count:
        places, problems_word = ("place", "problem") if empty == 1 else ("places", "problems")
        print(f"The last row has {empty} empty {places}. Write {empty} more {problems_word} to fill it.")
    if not args.no_open:
        open_file(path)


if __name__ == "__main__":
    main()

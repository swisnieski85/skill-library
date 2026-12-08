"""Make a printable PDF tracing worksheet of letters, numbers, or words. Standard library only.

  tracing.py --title "Numbers 0 to 9" 0-9
  tracing.py --title "Capital Letters" A-Z
  tracing.py --title "Leo" Leo

Each argument is one row: a solid model, then dotted copies to trace. A-Z, a-z, Aa-Zz
and number ranges such as 1-20 give one row per letter, pair, or number. See SKILL.md.
"""
import argparse
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

PAGE_W, PAGE_H, MARGIN, HEADER, FOOTER = 612, 792, 36, 50, 16  # US Letter, in points
ROW_W = PAGE_W - 2 * MARGIN
GRID_H = PAGE_H - 2 * MARGIN - HEADER - FOOTER
MAX_SIZE, MIN_SIZE, SMALLEST = 64, 48, 20  # letter height in points: about 7/8 inch to 2/3 inch
ABOVE = 0.2  # space above the top line, as a share of the letter height
BELOW, BELOW_DESCENDERS = 0.1, 0.45  # space below the baseline
LETTER_GAP, COPY_GAP = 0.25, 0.8  # space between letters, and between copies in a row
DESCENDERS = set("gjpqy")

# Helvetica-Bold and Helvetica character widths, for characters 32 to 126.
BOLD_WIDTHS = [int(w) for w in """
278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556
556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778
722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333
278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611
611 611 389 556 333 611 556 778 556 556 500 389 280 389 584""".split()]
WIDTHS = [int(w) for w in """
278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556
556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778
722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278
278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556
556 556 333 500 278 556 500 722 500 500 500 334 260 334 584""".split()]


def text_width(text, size, widths=WIDTHS):
    return sum(widths[ord(c) - 32] if 32 <= ord(c) < 127 else 584 for c in text) * size / 1000


# ---------- Letters ----------
# Each character is drawn with pen strokes in the order a child is taught to write them,
# in ball-and-stick manuscript print. Units: the baseline is y = 0, the midline y = 0.5,
# the top line y = 1, and descenders reach y = -0.45. A stroke with one point is a dot.

def arc(cx, cy, rx, ry, start, end):
    """Points on an ellipse from angle start to end, in degrees. end < start goes clockwise."""
    steps = max(4, round(abs(end - start) / 5))
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
            for a in (start + (end - start) * i / steps for i in range(steps + 1))]


def stroke(*parts):
    """One stroke made of points and arcs, drawn without lifting the pencil."""
    points = []
    for part in parts:
        points += part if isinstance(part, list) else [part]
    return points


def a_circle():
    return stroke(arc(0.25, 0.25, 0.25, 0.25, 40, 400))


GLYPHS = {
    # Capital letters
    "A": (0.8, [[(0.4, 1), (0, 0)], [(0.4, 1), (0.8, 0)], [(0.14, 0.35), (0.66, 0.35)]]),
    "B": (0.65, [[(0, 1), (0, 0)],
                 stroke((0, 1), (0.35, 1), arc(0.35, 0.75, 0.25, 0.25, 90, -90), (0, 0.5)),
                 stroke((0, 0.5), (0.38, 0.5), arc(0.38, 0.25, 0.27, 0.25, 90, -90), (0, 0))]),
    "C": (0.85, [arc(0.45, 0.5, 0.45, 0.5, 45, 315)]),
    "D": (0.75, [[(0, 1), (0, 0)], stroke((0, 1), (0.3, 1), arc(0.3, 0.5, 0.45, 0.5, 90, -90), (0, 0))]),
    "E": (0.6, [[(0, 1), (0, 0)], [(0, 1), (0.6, 1)], [(0, 0.5), (0.5, 0.5)], [(0, 0), (0.6, 0)]]),
    "F": (0.6, [[(0, 1), (0, 0)], [(0, 1), (0.6, 1)], [(0, 0.5), (0.5, 0.5)]]),
    "G": (0.9, [arc(0.45, 0.5, 0.45, 0.5, 45, 360), [(0.55, 0.5), (0.9, 0.5)]]),
    "H": (0.7, [[(0, 1), (0, 0)], [(0.7, 1), (0.7, 0)], [(0, 0.5), (0.7, 0.5)]]),
    "I": (0.5, [[(0.25, 1), (0.25, 0)], [(0, 1), (0.5, 1)], [(0, 0), (0.5, 0)]]),
    "J": (0.55, [stroke((0.55, 1), (0.55, 0.27), arc(0.29, 0.27, 0.26, 0.27, 0, -180))]),
    "K": (0.65, [[(0, 1), (0, 0)], [(0.65, 1), (0, 0.45), (0.65, 0)]]),
    "L": (0.55, [[(0, 1), (0, 0), (0.55, 0)]]),
    "M": (0.85, [[(0, 1), (0, 0)], [(0, 1), (0.425, 0.3), (0.85, 1), (0.85, 0)]]),
    "N": (0.7, [[(0, 1), (0, 0)], [(0, 1), (0.7, 0), (0.7, 1)]]),
    "O": (1.0, [arc(0.5, 0.5, 0.5, 0.5, 90, 450)]),
    "P": (0.6, [[(0, 1), (0, 0)], stroke((0, 1), (0.33, 1), arc(0.33, 0.75, 0.27, 0.25, 90, -90), (0, 0.5))]),
    "Q": (1.0, [arc(0.5, 0.5, 0.5, 0.5, 90, 450), [(0.62, 0.25), (0.95, -0.05)]]),
    "R": (0.65, [[(0, 1), (0, 0)], stroke((0, 1), (0.33, 1), arc(0.33, 0.75, 0.27, 0.25, 90, -90), (0, 0.5)),
                 [(0.3, 0.5), (0.65, 0)]]),
    "S": (0.6, [stroke(arc(0.3, 0.75, 0.28, 0.25, 25, 270), arc(0.3, 0.25, 0.3, 0.25, 90, -155))]),
    "T": (0.7, [[(0.35, 1), (0.35, 0)], [(0, 1), (0.7, 1)]]),
    "U": (0.7, [stroke((0, 1), (0, 0.35), arc(0.35, 0.35, 0.35, 0.35, 180, 360), (0.7, 1))]),
    "V": (0.75, [[(0, 1), (0.375, 0), (0.75, 1)]]),
    "W": (1.0, [[(0, 1), (0.25, 0), (0.5, 1), (0.75, 0), (1, 1)]]),
    "X": (0.7, [[(0, 1), (0.7, 0)], [(0.7, 1), (0, 0)]]),
    "Y": (0.7, [[(0, 1), (0.35, 0.5)], [(0.7, 1), (0.35, 0.5), (0.35, 0)]]),
    "Z": (0.65, [[(0, 1), (0.65, 1), (0, 0), (0.65, 0)]]),
    # Lowercase letters
    "a": (0.5, [a_circle(), [(0.5, 0.5), (0.5, 0)]]),
    "b": (0.5, [[(0, 1), (0, 0)], arc(0.25, 0.25, 0.25, 0.25, 180, -180)]),
    "c": (0.45, [arc(0.25, 0.25, 0.25, 0.25, 45, 315)]),
    "d": (0.5, [a_circle(), [(0.5, 1), (0.5, 0)]]),
    "e": (0.5, [stroke((0.02, 0.25), (0.5, 0.25), arc(0.25, 0.25, 0.25, 0.25, 0, 315))]),
    "f": (0.48, [stroke(arc(0.33, 0.85, 0.15, 0.15, 20, 180), (0.18, 0)), [(0, 0.5), (0.4, 0.5)]]),
    "g": (0.5, [a_circle(), stroke((0.5, 0.5), (0.5, -0.25), arc(0.27, -0.25, 0.23, 0.2, 0, -160))]),
    "h": (0.5, [[(0, 1), (0, 0)], stroke((0, 0.25), arc(0.25, 0.25, 0.25, 0.25, 180, 0), (0.5, 0))]),
    "i": (0.0, [[(0, 0.5), (0, 0)], [(0, 0.75)]]),
    "j": (0.3, [stroke((0.3, 0.5), (0.3, -0.27), arc(0.15, -0.27, 0.15, 0.18, 0, -180)), [(0.3, 0.75)]]),
    "k": (0.42, [[(0, 1), (0, 0)], [(0.42, 0.5), (0, 0.2), (0.42, 0)]]),
    "l": (0.0, [[(0, 1), (0, 0)]]),
    "m": (0.8, [[(0, 0.5), (0, 0)],
                stroke((0, 0.3), arc(0.2, 0.3, 0.2, 0.2, 180, 0), (0.4, 0)),
                stroke((0.4, 0.3), arc(0.6, 0.3, 0.2, 0.2, 180, 0), (0.8, 0))]),
    "n": (0.5, [[(0, 0.5), (0, 0)], stroke((0, 0.25), arc(0.25, 0.25, 0.25, 0.25, 180, 0), (0.5, 0))]),
    "o": (0.5, [arc(0.25, 0.25, 0.25, 0.25, 90, 450)]),
    "p": (0.5, [[(0, 0.5), (0, -0.45)], arc(0.25, 0.25, 0.25, 0.25, 180, -180)]),
    "q": (0.5, [a_circle(), [(0.5, 0.5), (0.5, -0.45)]]),
    "r": (0.38, [[(0, 0.5), (0, 0)], stroke((0, 0.3), arc(0.2, 0.3, 0.2, 0.2, 180, 35))]),
    "s": (0.4, [stroke(arc(0.2, 0.375, 0.19, 0.125, 25, 270), arc(0.2, 0.125, 0.2, 0.125, 90, -155))]),
    "t": (0.4, [[(0.2, 0.85), (0.2, 0)], [(0, 0.5), (0.4, 0.5)]]),
    "u": (0.5, [stroke((0, 0.5), (0, 0.25), arc(0.25, 0.25, 0.25, 0.25, 180, 360)), [(0.5, 0.5), (0.5, 0)]]),
    "v": (0.5, [[(0, 0.5), (0.25, 0), (0.5, 0.5)]]),
    "w": (0.8, [[(0, 0.5), (0.2, 0), (0.4, 0.5), (0.6, 0), (0.8, 0.5)]]),
    "x": (0.45, [[(0, 0.5), (0.45, 0)], [(0.45, 0.5), (0, 0)]]),
    "y": (0.52, [[(0, 0.5), (0.26, 0)], [(0.52, 0.5), (0.05, -0.45)]]),
    "z": (0.45, [[(0, 0.5), (0.45, 0.5), (0, 0), (0.45, 0)]]),
    # Numbers
    "0": (0.6, [arc(0.3, 0.5, 0.3, 0.5, 90, 450)]),
    "1": (0.3, [[(0.15, 1), (0.15, 0)]]),
    "2": (0.6, [stroke(arc(0.3, 0.7, 0.28, 0.3, 160, -35), (0, 0), (0.6, 0))]),
    "3": (0.58, [stroke(arc(0.28, 0.75, 0.26, 0.25, 155, -90), arc(0.28, 0.25, 0.3, 0.25, 90, -155))]),
    "4": (0.6, [[(0, 1), (0, 0.38), (0.6, 0.38)], [(0.45, 1), (0.45, 0)]]),
    "5": (0.6, [stroke((0.05, 1), (0.03, 0.55), arc(0.3, 0.3, 0.3, 0.3, 125, -150)), [(0.05, 1), (0.55, 1)]]),
    "6": (0.6, [stroke(arc(0.3, 0.5, 0.3, 0.5, 60, 200), arc(0.3, 0.3, 0.3, 0.3, 175, 535))]),
    "7": (0.6, [[(0, 1), (0.6, 1), (0.15, 0)]]),
    "8": (0.6, [stroke(arc(0.3, 0.75, 0.25, 0.25, 30, 270), arc(0.3, 0.25, 0.3, 0.25, 90, -270),
                       arc(0.3, 0.75, 0.25, 0.25, 270, 390))]),
    "9": (0.6, [stroke(arc(0.3, 0.7, 0.3, 0.3, 0, 360), (0.6, 0))]),
    # Spaces and a little punctuation, for names and short words
    " ": (0.45, []),
    "-": (0.35, [[(0, 0.45), (0.35, 0.45)]]),
    ".": (0.0, [[(0, 0)]]),
    "'": (0.0, [[(0, 1), (0, 0.8)]]),
    "!": (0.0, [[(0, 1), (0, 0.3)], [(0, 0)]]),
    "?": (0.5, [stroke(arc(0.25, 0.75, 0.25, 0.25, 160, -90), (0.25, 0.3)), [(0.25, 0)]]),
}


def item_width(item):
    """The width of a row's text, in letter heights."""
    return sum(GLYPHS[c][0] for c in item) + LETTER_GAP * (len(item) - 1)


def expand(argument):
    """'A-Z' -> ['A', ..., 'Z'], 'Aa-Cc' -> ['Aa', 'Bb', 'Cc'], '1-20' -> ['1', ..., '20'],
    anything else -> [argument]."""
    if match := re.fullmatch(r"(\d+)-(\d+)", argument):
        low, high = int(match[1]), int(match[2])
        step = 1 if high >= low else -1
        return [str(n) for n in range(low, high + step, step)]
    if match := re.fullmatch(r"([A-Za-z])-([A-Za-z])", argument):
        low, high = match[1], match[2]
        if low.isupper() == high.isupper() and low <= high:
            return [chr(c) for c in range(ord(low), ord(high) + 1)]
    if match := re.fullmatch(r"([A-Z])([a-z])-([A-Z])([a-z])", argument):
        low, high = match[1], match[3]
        if match[2] == low.lower() and match[4] == high.lower() and low <= high:
            return [chr(c) + chr(c).lower() for c in range(ord(low), ord(high) + 1)]
    return [argument]


def check_items(items):
    unknown = sorted({c for item in items for c in item if c not in GLYPHS})
    if unknown:
        sys.exit("These characters cannot be traced: " + " ".join(repr(c) for c in unknown)
                 + ". Use letters, numbers, spaces, and - . ' ! ?")
    if not any(item.strip() for item in items):
        sys.exit("There is nothing to trace.")


# ---------- Layout ----------

def row_height(items, size):
    below = BELOW_DESCENDERS if DESCENDERS & set("".join(items)) else BELOW
    return size * (ABOVE + 1 + below)


def rows_per_page(items, size):
    return int(GRID_H // row_height(items, size))


def page_count(items, rows, size):
    return -(-rows // rows_per_page(items, size))


def choose_size(items, size=None):
    """The letter height in points. Without a size, the largest from MAX_SIZE to MIN_SIZE
    that needs the fewest pages, and small enough that the longest row fits once."""
    width_limit = ROW_W / max(item_width(item) for item in items)
    if size:
        if size > width_limit:
            sys.exit(f"At {size} pt the longest row is too wide for the page. The largest size is {int(width_limit)}.")
        return size
    sizes = [s for s in range(MAX_SIZE, MIN_SIZE - 1, -1) if s <= width_limit]
    if not sizes:
        if width_limit < SMALLEST:
            sys.exit("The longest row is too long to trace. Split it into shorter rows.")
        return int(width_limit)
    return min(sizes, key=lambda s: (page_count(items, len(items), s), -s))


def fill(items, rows):
    """Repeat each item so that there are `rows` rows, keeping the copies of each item together."""
    share, extra = divmod(rows, len(items))
    return [item for i, item in enumerate(items) for _ in range(share + (i < extra))]


def copies_per_row(item, size):
    return max(1, int((ROW_W + COPY_GAP * size) // ((item_width(item) + COPY_GAP) * size)))


def split_pages(rows, per_page):
    """Split the rows into pages of nearly equal length."""
    pages = -(-len(rows) // per_page)
    share, extra = divmod(len(rows), pages)
    result, start = [], 0
    for page in range(pages):
        end = start + share + (page < extra)
        result.append(rows[start:end])
        start = end
    return result


def row_slots(rows, size, blank=None):
    """For each row, what goes in each place: 'model', 'trace', or 'blank'. Each row starts with
    a model and ends with `blank` empty places for writing without tracing; by default about a
    quarter of the row, and at least one place. With room for only one copy, a run of rows of
    the same text starts with a model row and, if it has 3 rows or more, ends with an empty row."""
    result = []
    for i, item in enumerate(rows):
        copies = copies_per_row(item, size)
        if copies == 1:
            start = i
            while start > 0 and rows[start - 1] == item:
                start -= 1
            end = i
            while end + 1 < len(rows) and rows[end + 1] == item:
                end += 1
            if i == start and end > start:
                result.append(["model"])
            elif i == end and end - start >= 2 and blank != 0:
                result.append(["blank"])
            else:
                result.append(["trace"])
            continue
        wanted = max(1, copies // 4) if blank is None else blank
        blanks = max(0, min(wanted, copies - 2))
        result.append(["model"] + ["trace"] * (copies - 1 - blanks) + ["blank"] * blanks)
    return result


# ---------- Drawing ----------

class Document:
    def __init__(self):
        self.pages = []

    def new_page(self):
        self.ops = []
        self.pages.append(self.ops)

    def text(self, x, y, text, size, font="F1", gray=0):
        text = re.sub(r"([\\()])", r"\\\1", text)
        self.ops.append(f"{gray} g BT /{font} {size:.1f} Tf {x:.2f} {y:.2f} Td ({text}) Tj ET")

    def path(self, points, gray, width, dash=""):
        line = " ".join(f"{x:.2f} {y:.2f} {'l' if i else 'm'}" for i, (x, y) in enumerate(points))
        self.ops.append(f"q {gray} G {width:.2f} w 1 J 1 j [{dash}] 0 d {line} S Q")

    def dot(self, x, y, r, gray):
        k = 0.5523 * r
        self.ops.append(
            f"q {gray} g {x + r:.2f} {y:.2f} m "
            f"{x + r:.2f} {y + k:.2f} {x + k:.2f} {y + r:.2f} {x:.2f} {y + r:.2f} c "
            f"{x - k:.2f} {y + r:.2f} {x - r:.2f} {y + k:.2f} {x - r:.2f} {y:.2f} c "
            f"{x - r:.2f} {y - k:.2f} {x - k:.2f} {y - r:.2f} {x:.2f} {y - r:.2f} c "
            f"{x + k:.2f} {y - r:.2f} {x + r:.2f} {y - k:.2f} {x + r:.2f} {y:.2f} c f Q")

    def save(self, path):
        font = "<< /Type /Font /Subtype /Type1 /BaseFont /{} /Encoding /WinAnsiEncoding >>"
        objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"",
                   font.format("Helvetica").encode(), font.format("Helvetica-Bold").encode()]
        kids = []
        for ops in self.pages:
            stream = "\n".join(ops).encode("cp1252", "replace")
            kids.append(f"{len(objects) + 1} 0 R")
            objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                           f"/Contents {len(objects) + 2} 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>".encode())
            objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(self.pages)} >>".encode()
        out, offsets = bytearray(b"%PDF-1.4\n"), []
        for number, body in enumerate(objects, 1):
            offsets.append(len(out))
            out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
        out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
        out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
        Path(path).write_bytes(out)


def draw_text(doc, item, left, base, size, style):
    """Draw a row's text in one style: 'model' is solid, 'trace' is dotted."""
    x = left
    for char in item:
        width, strokes = GLYPHS[char]
        for points in strokes:
            points = [(x + px * size, base + py * size) for px, py in points]
            if len(points) == 1:
                doc.dot(*points[0], 0.045 * size, 0.1 if style == "model" else 0.4)
            elif style == "model":
                doc.path(points, 0.1, 0.055 * size)
            else:
                doc.path(points, 0.4, 0.045 * size, f"0 {0.12 * size:.2f}")
        x += (width + LETTER_GAP) * size


def draw_guides(doc, top, size):
    """Handwriting lines: a solid top line, a dashed midline, and a darker baseline."""
    right = PAGE_W - MARGIN
    doc.path([(MARGIN, top), (right, top)], 0.6, 0.6)
    doc.path([(MARGIN, top - size / 2), (right, top - size / 2)], 0.6, 0.6, "4 4")
    doc.path([(MARGIN, top - size), (right, top - size)], 0.35, 0.9)


def draw_header(doc, title, page, pages):
    top = PAGE_H - MARGIN
    doc.text((PAGE_W - text_width(title, 16, BOLD_WIDTHS)) / 2, top - 14, title, 16, "F2")
    for label, x, end in (("Name", MARGIN, 380), ("Date", 400, PAGE_W - MARGIN)):
        doc.text(x, top - 38, label, 11)
        doc.path([(x + text_width(label, 11) + 5, top - 40), (end, top - 40)], 0, 0.6)
    if pages > 1:
        label = f"Page {page} of {pages}"
        doc.text((PAGE_W - text_width(label, 9)) / 2, MARGIN, label, 9)


def draw_worksheet(title, rows, size, blank=None):
    items = sorted(set(rows))
    per_page = rows_per_page(items, size)
    height = GRID_H / per_page  # spread the rows down the page
    extra = height - row_height(items, size)
    slots = dict(zip(range(len(rows)), row_slots(rows, size, blank)))
    pages = split_pages(list(range(len(rows))), per_page)
    doc = Document()
    for number, page_rows in enumerate(pages, 1):
        doc.new_page()
        draw_header(doc, title, number, len(pages))
        top = PAGE_H - MARGIN - HEADER
        for i in page_rows:
            top_line = top - ABOVE * size - extra / 2
            draw_guides(doc, top_line, size)
            places = slots[i]
            text_w = item_width(rows[i]) * size
            spacing = (ROW_W - len(places) * text_w) / len(places)
            for place, style in enumerate(places):
                if style != "blank":
                    left = MARGIN + spacing / 2 + place * (text_w + spacing)
                    draw_text(doc, rows[i], left, top_line - size, size, style)
            top -= height
    return doc, len(pages)


def temporary_path(title):
    """A new path in the temp folder. Also deletes worksheets that are more than a day old."""
    folder = Path(tempfile.gettempdir()) / "tracing-worksheets"
    for old in folder.glob("*.pdf"):
        try:
            if time.time() - old.stat().st_mtime > 24 * 60 * 60:
                old.unlink()
        except OSError:
            pass  # still open in a PDF viewer
    name = re.sub(r"[^\w -]", "", title).strip() or "Tracing"
    return folder / f"{name} {datetime.now():%Y-%m-%d %H%M%S}.pdf"


def open_file(path):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(path)], check=False)


def main():
    parser = argparse.ArgumentParser(description="Make a PDF tracing worksheet.")
    parser.add_argument("rows", nargs="+", help='one row each, or a range: A-Z, a-z, Aa-Zz, 0-9, 1-20')
    parser.add_argument("--title", required=True)
    parser.add_argument("--size", type=int, help="letter height in points (72 = 1 inch); the default is 48 to 64")
    parser.add_argument("--blank", type=int, help="empty places at the end of each row, to write without "
                        "tracing; the default is about a quarter of the row")
    parser.add_argument("--no-fill", action="store_true", help="do not repeat rows to fill a one-page sheet")
    parser.add_argument("--out", help="where to keep the PDF; the default is a temporary file")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if args.size is not None and not SMALLEST <= args.size <= 144:
        parser.error(f"--size must be from {SMALLEST} to 144")
    if args.blank is not None and args.blank < 0:
        parser.error("--blank must be 0 or more")

    items = [item for argument in args.rows for item in expand(argument)]
    check_items(items)
    size = choose_size(items, args.size)
    rows = items
    if not args.no_fill and rows_per_page(items, size) >= 2 * len(items):
        rows = fill(items, rows_per_page(items, size))

    doc, pages = draw_worksheet(args.title, rows, size, args.blank)
    path = Path(args.out) if args.out else temporary_path(args.title)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    page_word = "page" if pages == 1 else "pages"
    print(f"{len(rows)} rows on {pages} {page_word}, letters {size} pt ({size / 72:.2f} in) tall: {path}")
    if not args.no_open:
        open_file(path)


if __name__ == "__main__":
    main()

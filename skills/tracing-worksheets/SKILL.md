---
name: tracing-worksheets
description: 'Generate a printable PDF handwriting worksheet of dotted letters, numbers, or words for a young child to trace, and open it, ready to print. Use this skill whenever the user asks for a tracing worksheet or handwriting practice for a beginning writer, such as "print a number tracing worksheet", "capital letter tracing worksheet", "lowercase letters to trace", "a page for practicing the letter B", or "let him trace his name". Covers capital and lowercase letters, numbers, a child''s name, and short words, in print (manuscript) letters on handwriting lines. Do not use it for math problems (use math-worksheet), for cursive, or to grade a child''s writing.'
---

# Tracing Worksheets

Run one command for each worksheet. `scripts/tracing.py` in this skill's folder draws each row on handwriting lines (a top line, a dashed midline, and a baseline): first a solid model, then dotted copies to trace, then empty space for the child to write without tracing. The script picks a letter size for a beginning writer, adds pages when the rows do not fit on one, and opens the PDF. The PDF is a temporary file that a later run deletes; add `--out <path>` only if the user wants to keep it. The script needs only Python.

```bash
python <skill folder>/scripts/tracing.py --title "Numbers 0 to 9" 0-9
```

Make the sheet without asking questions first, unless it needs something only the user knows, such as the child's name. If the user wants changes, run the command again with different arguments.

## Rows

Each argument is one row. These ranges give one row per character, pair, or number: `A-Z`, `a-z`, `Aa-Zz` (a capital with its lowercase letter), and number ranges such as `0-9` or `1-20`. Any other argument, such as `B`, `Leo`, or `cat`, is one row as written. Letters, numbers, spaces, and `- . ' ! ?` can be traced.

| Request                              | Arguments                                   | Pages |
| ------------------------------------ | ------------------------------------------- | ----- |
| Number tracing                       | `--title "Numbers 0 to 9" 0-9`              | 1     |
| Numbers 1 to 10                      | `--title "Numbers 1 to 10" 1-10`            | 1     |
| Numbers to 20                        | `--title "Numbers 1 to 20" 1-20`            | 2     |
| Capital letters                      | `--title "Capital Letters" A-Z`             | 3     |
| Lowercase letters                    | `--title "Lowercase Letters" a-z`           | 4     |
| Capital and lowercase together       | `--title "Letters" Aa-Zz`                   | 4     |
| One letter                           | `--title "The Letter B" B b`                | 1     |
| A few letters                        | `--title "Letters A to F" A-F`              | 1     |
| The child's name                     | `--title "Leo" Leo`                         | 1     |
| Short words                          | `--title "Words" cat dog sun`               | 1     |

When all the rows fit on one page, the script repeats them to fill it, keeping each row's copies together: `B b` gives several rows of B, then several rows of b. Add `--no-fill` if the user wants each row only once.

Write a name the way the child is learning it, usually a capital letter and then lowercase letters (`Leo`, not `LEO`), unless the user writes it differently.

## Pages

The whole alphabet does not fit on one page at a size a five-year-old can trace, so `A-Z` takes 3 pages and `a-z` takes 4. Tell the user how many pages the PDF has; the script prints the count. If they want a single page, offer a part of the alphabet instead, such as `A-I`, `J-R`, and `S-Z` on three separate sheets.

## Options

- `--size <points>`: the height of a capital letter, where 72 points is one inch. By default the script uses 48 to 64 points (2/3 to 7/8 inch), the largest size that does not add a page. Use a larger size if the user asks for bigger letters, and a smaller one for an older child.
- `--blank <n>`: the number of empty places at the end of each row, for writing without tracing. By default it is about a quarter of the row, at least one place. Use `--blank 0` if the user wants every place traced, and a larger number if they want more room to write alone. When a long name fits only once per row, the last row of the name is the empty one.
- `--out <path>`: keep the PDF at this path.
- `--no-open`: do not open the PDF.

The script only writes and opens the PDF. It does not send anything to the printer; the user prints from the PDF viewer.

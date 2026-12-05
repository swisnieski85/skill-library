---
name: math-worksheet
description: 'Generate a one-page printable PDF math worksheet for kids and open it, ready to print. Use this skill whenever the user asks for a math worksheet, practice sheet, drill, or page of problems, such as "generate a worksheet of two-digit multiplication problems", "make my kid some subtraction practice", or "times tables sheet for the 7s". Covers addition, subtraction, multiplication, division, fractions, decimals, and simple equations. Do not use it to solve or grade a worksheet, or for worksheets in other subjects.'
---

# Math Worksheet

Run one command for each worksheet. `scripts/worksheet.py` in this skill's folder picks the problems, keeps them distinct, fits them on one page with room for answers, and opens the PDF. The PDF is a temporary file that a later run deletes; add `--out <path>` only if the user wants to keep it. The script needs only Python.

```bash
python <skill folder>/scripts/worksheet.py --title "Two-Digit Multiplication" "10-99 * 10-99"
```

Make the sheet without asking questions first. If the user wants changes, run the command again with different arguments.

## Patterns

A pattern is `A op B`, with `+`, `-`, `*` or `/`, and spaces around the operator. `A` and `B` are numbers, ranges, or lists such as `6,7,10-12`. Add `= range` to limit the answer. Give several patterns for a mixed sheet.

| Request                             | Arguments                                        |
| ----------------------------------- | ------------------------------------------------ |
| One-digit addition and subtraction  | `"0-9 + 0-9" "0-9 - 0-9"`                        |
| Subtraction facts                   | `"0-18 - 0-9 = 0-9"`                             |
| Addition within 20                  | `"0-20 + 0-20 = 0-20"`                           |
| Two-digit addition without carrying | `--carry never "10-99 + 10-99"`                  |
| Two-digit subtraction, borrowing    | `--carry always "10-99 - 10-99"`                 |
| Times tables                        | `"1-12 * 1-12"`                                  |
| 7 times table                       | `"7 * 0-12"`                                     |
| Division facts                      | `"1-144 / 1-12 = 1-12"`                          |
| Long division with remainders       | `--remainders "100-999 / 2-9"`                   |

When the user gives a number of problems, pass it as `--count`, and the sheet has exactly that many. Otherwise leave it out: the script picks up to 100 for basic facts and fewer for harder problems, and adjusts the number so that every row of the grid is full.

## Other problem types

For fractions, decimals, missing numbers, or equations, write one problem per line to a temporary file and pass it with `--problems <file>`. Write 30 problems unless the user gives a number, and check that each one suits the child's level and has a sensible answer.

```text
1/4 + 2/4
2.5 * 4
7 + ___ = 15
3x + 2 = 14
```

A line without `=` gets an answer blank. Write `*` for times and `/` with spaces for divided by; `3/4` without spaces is a fraction.

If the user gave no number and the script says the last row has empty places, write that many more problems and run it again.

## When there aren't enough problems

The script counts 9 + 5 and 5 + 9 as the same problem, so some requests have few different problems: one-digit addition has 55, and the 7 times table has 13. A shorter sheet is fine, so don't add other kinds of problems to fill it.

If the user asked for a specific number and there are too few different problems, the script adds swapped versions, such as 5 + 9 after 9 + 5, and then repeats problems. It prints a message when it does this; tell the user. If that many problems don't fit on one page, the script stops and prints the largest number that fits. Run it again with that number and tell the user.

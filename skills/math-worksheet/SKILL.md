---
name: math-worksheet
description: 'Generate a one-page printable PDF math worksheet for kids and open it, ready to print. Use this skill whenever the user asks for a math worksheet, practice sheet, drill, or page of problems, such as "generate a worksheet of two-digit multiplication problems", "make my kid some subtraction practice", or "times tables sheet for the 7s". Covers addition, subtraction, multiplication, division, fractions, decimals, and simple equations. Do not use it to solve or grade a worksheet, or for worksheets in other subjects.'
---

# Math Worksheet

Run one command for each worksheet. `scripts/worksheet.py` in this skill's folder picks the problems, fits them on one page with room for answers, and opens the PDF. The PDF is a temporary file that a later run deletes; add `--out <path>` only if the user wants to keep it. The script needs only Python.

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

When the user gives a number of problems, pass it as `--count`, and the sheet has exactly that many. If fewer different problems match the patterns, the script says so and uses all of them; tell the user. Otherwise leave it out: the script picks up to 100 for basic facts and fewer for harder problems, and adjusts the number so that every row of the grid is full.

## Other problem types

For fractions, decimals, missing numbers, or equations, write one problem per line to a temporary file and pass it with `--problems <file>`. Write 30 different problems unless the user gives a number, and check that each one suits the child's level and has a sensible answer. In addition and multiplication, put the number with more digits first. The script leaves out repeated lines and says how many.

```text
1/4 + 2/4
2.5 * 4
7 + ___ = 15
3x + 2 = 14
```

A line without `=` gets an answer blank. Write `*` for times and `/` with spaces for divided by; `3/4` without spaces is a fraction.

If the user gave no number and the script says the last row has empty places, write that many more problems and run it again.

## Repeats and order

No problem appears twice on a sheet. Swapped problems whose numbers have the same number of digits, such as 5 × 3 and 3 × 5, count as different, so one-digit addition (`"0-9 + 0-9"`) still fills a 100-problem page.

In addition and multiplication, the number with more digits always goes on top, so 5 × 12 is drawn as 12 over 5, and 12 × 5 and 5 × 12 count as the same problem. In subtraction the larger number is already on top.

If an exact `--count` is too large for one page, the script prints the largest number that fits. Run it again with that number and tell the user.

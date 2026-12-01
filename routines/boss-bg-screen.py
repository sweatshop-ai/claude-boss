#!/usr/bin/env python3
"""The screen a `claude logs` stream draws: stdin to plain text on stdout.

`claude logs` prints the terminal stream, not the screen. Words are placed by
cursor moves ("Do", column 5, "you"), so deleting the escape codes would glue
them together and keep every overwritten frame. This replays the sequences the
TUI emits (cursor moves, erase, insert and delete of lines and characters, scroll regions,
double-width characters) on a grid and prints what is left on it. Colours and other modes
are ignored.
"""
import re
import sys
import unicodedata

ROWS, COLS = 50, 200    # the size of a `claude --bg` terminal
LARGEST = 1000          # a larger one, from the stream itself, up to this

TOKEN = re.compile(r"\x1b(?:\[([0-?]*)[ -/]*([@-~])|\][^\x07\x1b]*(?:\x07|\x1b\\)|([()].|.))|([\x00-\x1f\x7f])|([^\x00-\x1f\x7f\x1b]+)")


def size(stream):
    """Rows and columns: the default, grown to the lowest row addressed and the longest rule drawn."""
    rows = max([ROWS] + [int(n) for n in re.findall(r"\x1b\[(\d+);\d*H", stream)])
    cols = max([COLS] + [len(run) for run in re.findall("\u2500+", stream)])
    return min(rows, LARGEST), min(cols, LARGEST)


def width(ch):
    """Cells a character takes: 0 for a combining mark, 2 for a wide one, else 1."""
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def mend(row):
    """Blank what half a wide character leaves: a lone second cell, a first with no second."""
    for i, cell in enumerate(row):
        if cell == "" and not (i and row[i - 1] and width(row[i - 1][0]) == 2):
            row[i] = " "
        elif cell and width(cell[0]) == 2 and (i + 1 == len(row) or row[i + 1] != ""):
            row[i] = " "


def render(stream):
    rows, cols = size(stream)
    grid = [[" "] * cols for _ in range(rows)]
    r = c = 0
    saved = (0, 0)
    top, bottom = 0, rows - 1   # the scroll region

    def blank(n):
        return [[" "] * cols for _ in range(n)]

    def scroll(lo, n):
        """Move rows lo..bottom up by n (down by -n), blank rows entering."""
        nonlocal grid
        n = max(min(n, bottom - lo + 1), -(bottom - lo + 1))
        if n > 0:
            grid[lo:bottom + 1] = grid[lo + n:bottom + 1] + blank(n)
        elif n < 0:
            grid[lo:bottom + 1] = blank(-n) + grid[lo:bottom + 1 + n]

    def down():
        nonlocal r
        if r == bottom:
            scroll(top, 1)
        elif r < rows - 1:
            r += 1

    for m in TOKEN.finditer(stream):
        params, final, esc, ctrl, text = m.groups()
        if text:
            for ch in text:
                w = width(ch)
                if w == 0:
                    if c > 0:
                        grid[r][c - 1] += ch
                    continue
                if c + w > cols:
                    c = 0
                    down()
                grid[r][c] = ch
                if w == 2:
                    grid[r][c + 1] = ""
                c += w
            mend(grid[r])
        elif ctrl == "\r":
            c = 0
        elif ctrl == "\n":
            down()
        elif ctrl == "\b":
            c = max(c - 1, 0)
        elif esc == "7":
            saved = (r, c)
        elif esc == "8":
            r, c = saved
        elif final and (not params or params[0].isdigit() or params[0] == ";"):
            a = [int(p) if p.isdigit() else 0 for p in params.split(";")]
            n = a[0] or 1
            if final == "A":
                r = max(r - n, 0)
            elif final == "B":
                r = min(r + n, rows - 1)
            elif final == "C":
                c = min(c + n, cols - 1)
            elif final == "D":
                c = max(min(c, cols - 1) - n, 0)
            elif final == "G":
                c = min(n, cols) - 1
            elif final in "Hf":
                r = min(n, rows) - 1
                c = min((a[1] if len(a) > 1 else 0) or 1, cols) - 1
            elif final in "ST":
                scroll(top, n if final == "S" else -n)
            elif final in "LM":
                if top <= r <= bottom:
                    scroll(r, -n if final == "L" else n)
                    c = 0
            elif final in "@PX":
                e = min(c, cols - 1)  # a full line leaves the cursor on its last cell
                n = min(n, cols - e)
                row = grid[r]
                if final == "@":
                    grid[r] = row[:e] + [" "] * n + row[e:cols - n]
                elif final == "P":
                    grid[r] = row[:e] + row[e + n:] + [" "] * n
                else:
                    row[e:e + n] = [" "] * n
                mend(grid[r])
            elif final == "r":
                lo = (a[0] or 1) - 1
                hi = ((a[1] if len(a) > 1 else 0) or rows) - 1
                top, bottom = (lo, hi) if 0 <= lo < hi < rows else (0, rows - 1)
                r = c = 0
            elif final == "J":
                if a[0] == 0:
                    grid[r][c:] = [" "] * (cols - c)
                    grid[r + 1:] = [[" "] * cols for _ in range(rows - r - 1)]
                elif a[0] == 2:
                    grid = blank(rows)
            elif final == "K":
                e = min(c, cols - 1)
                lo, hi = {0: (e, cols), 1: (0, e + 1), 2: (0, cols)}.get(a[0], (0, 0))
                grid[r][lo:hi] = [" "] * len(grid[r][lo:hi])
                mend(grid[r])
    return "\n".join("".join(row).rstrip() for row in grid).rstrip() + "\n"


if __name__ == "__main__":
    sys.stdout.write(render(sys.stdin.buffer.read().decode("utf-8", "replace")))

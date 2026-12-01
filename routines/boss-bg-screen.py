#!/usr/bin/env python3
"""The screen a `claude logs` stream draws: stdin to plain text on stdout.

`claude logs` prints the terminal stream, not the screen. Words are placed by
cursor moves ("Do", column 5, "you"), so deleting the escape codes would glue
them together and keep every overwritten frame. This replays the sequences the
TUI emits (cursor moves, erase, scroll) on a grid and prints what is left on it. Colours
and other modes are ignored.
"""
import re
import sys

ROWS, COLS = 50, 200    # the size of a `claude --bg` terminal
LARGEST = 1000          # a larger one, from the stream itself, up to this

TOKEN = re.compile(r"\x1b(?:\[([0-?]*)[ -/]*([@-~])|\][^\x07\x1b]*(?:\x07|\x1b\\)|([()].|.))|([\x00-\x1f\x7f])|([^\x00-\x1f\x7f\x1b]+)")


def size(stream):
    """Rows and columns: the default, grown to the lowest row addressed and the longest rule drawn."""
    rows = max([ROWS] + [int(n) for n in re.findall(r"\x1b\[(\d+);\d*H", stream)])
    cols = max([COLS] + [len(run) for run in re.findall("\u2500+", stream)])
    return min(rows, LARGEST), min(cols, LARGEST)


def render(stream):
    rows, cols = size(stream)
    grid = [[" "] * cols for _ in range(rows)]
    r = c = 0
    saved = (0, 0)

    def down():
        nonlocal r
        if r == rows - 1:
            grid.pop(0)
            grid.append([" "] * cols)
        else:
            r += 1

    for m in TOKEN.finditer(stream):
        params, final, esc, ctrl, text = m.groups()
        if text:
            for ch in text:
                if c >= cols:
                    c = 0
                    down()
                grid[r][c] = ch
                c += 1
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
                n = min(n, rows)
                blank = [[" "] * cols for _ in range(n)]
                grid = grid[n:] + blank if final == "S" else blank + grid[:-n]
            elif final == "J":
                if a[0] == 0:
                    grid[r][c:] = [" "] * (cols - c)
                    grid[r + 1:] = [[" "] * cols for _ in range(rows - r - 1)]
                elif a[0] == 2:
                    grid = [[" "] * cols for _ in range(rows)]
            elif final == "K":
                lo, hi = {0: (c, cols), 1: (0, c + 1), 2: (0, cols)}.get(a[0], (0, 0))
                grid[r][lo:hi] = [" "] * len(grid[r][lo:hi])
    return "\n".join("".join(row).rstrip() for row in grid).rstrip() + "\n"


if __name__ == "__main__":
    sys.stdout.write(render(sys.stdin.buffer.read().decode("utf-8", "replace")))

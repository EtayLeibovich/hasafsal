"""Read and update agents/IDEAS.md for the lab script (PowerShell 5 mangles Hebrew, Python doesn't).

    python agents/ideas_board.py show                 # one line per idea
    python agents/ideas_board.py next                 # oldest approved idea number,
                                                      # "BUSY" if one is building/in review,
                                                      # nothing if none is approved
    python agents/ideas_board.py current              # number of the idea building/in review
    python agents/ideas_board.py set 004 review [--add-file report.md] [--note "..."]
"""

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

BOARD = Path(__file__).resolve().parent / "IDEAS.md"
HEAD = re.compile(r"^## #(\d+)\s*·\s*(.*)$")


def blocks(text: str):
    """Yield (number, title, status, start_line, end_line) for each idea."""
    lines = text.splitlines()
    starts = [i for i, l in enumerate(lines) if HEAD.match(l)]
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(lines)
        num, title = HEAD.match(lines[s]).groups()
        status = next((l.split(":", 1)[1].strip() for l in lines[s:e] if l.startswith("status:")), "?")
        yield num, title, status, s, e


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["show", "next", "current", "set"])
    p.add_argument("num", nargs="?")
    p.add_argument("status", nargs="?")
    p.add_argument("--add-file")
    p.add_argument("--note")
    a = p.parse_args()

    text = BOARD.read_text(encoding="utf-8")
    ideas = list(blocks(text))

    if a.cmd == "show":
        for num, title, status, *_ in ideas:
            print(f"#{num}  [{status}]  {title}")
    elif a.cmd == "next":
        if any(st in ("building", "review") for _, _, st, *_ in ideas):
            print("BUSY")
        else:
            print(next((n for n, _, st, *_ in ideas if st == "approved"), ""))
    elif a.cmd == "current":
        print(next((n for n, _, st, *_ in ideas if st in ("building", "review")), ""))
    elif a.cmd == "set":
        lines = text.splitlines()
        for num, _, _, s, e in reversed(ideas):
            if num != a.num:
                continue
            body = [f"status: {a.status}" if l.startswith("status:") else l for l in lines[s:e]]
            while body and not body[-1].strip():
                body.pop()
            if a.add_file and Path(a.add_file).exists():
                body.append(f"built: {dt.date.today()}")
                body += [l for l in Path(a.add_file).read_text(encoding="utf-8").splitlines() if l.strip()]
            if a.note:
                body.append(f"note: {a.note}")
            lines[s:e] = body + [""]
            BOARD.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
            print(f"#{num} -> {a.status}")
            return
        sys.exit(f"idea #{a.num} not found")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Write the Daily WyoVote date line on the home page from data/daily-wyovote.json.

The daily routine can change the "line" field, for example from
"Scheduled for 1/15/27" to "Updated 1/16/27", then run:

    python3 -B tools/build_home_daily.py
"""
from __future__ import annotations

import argparse, html, json, sys
from pathlib import Path

START = "<!-- HOME-DAILY:START"
END = "<!-- HOME-DAILY:END -->"
BLOCK = """<!-- HOME-DAILY:START (built by tools/build_home_daily.py from data/daily-wyovote.json. Do not edit by hand.) -->
          <p class="daily-reports-foot">
            <a class="how-ratings-btn" href="session/daily.html">Daily WyoVote</a>
            <span class="daily-wyovote-date">{line}</span>
          </p>
          <!-- HOME-DAILY:END -->
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    args = ap.parse_args()
    root = Path(args.repo).resolve()
    data = json.loads((root / "data/daily-wyovote.json").read_text())
    line = (data.get("line") or "").strip()
    if not line:
        sys.exit("data/daily-wyovote.json is missing a non-empty \"line\"")
    index = root / "index.html"
    text = index.read_text()
    start = text.find(START)
    end = text.find(END)
    if start < 0 or end < 0 or end < start:
        sys.exit("index.html has no HOME-DAILY markers")
    end = end + len(END)
    built = BLOCK.format(line=html.escape(line, quote=True))
    index.write_text(text[:start] + built + text[end:])
    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

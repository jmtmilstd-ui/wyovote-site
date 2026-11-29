#!/usr/bin/env python3
"""Write the home-page "Last updated" stamp in Mountain Time.

Called from /workspace/cloudflare/deploy_pages.sh during prepare, on the
deploy copy ($W/site), after publish_check and after tools/ is excluded.
This does not edit the git tree. The committed home page keeps a placeholder;
the live time is written only into the payload being uploaded.

Every publish path that uses deploy_pages.sh prepare will run this once the
script is on the tree being deployed. That includes:

  - /workspace/github-exit/publish.sh start (preview and production)
  - the daily schedule refresh (t677u), which calls publish.sh start main --production
  - the daily 7-day article check (t641u), which publishes the same way
  - other routines that publish through publish.sh (Monday news, session data)

Usage:

    python3 tools/stamp_last_updated.py <site-root>
"""
from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Denver")
MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
STAMP_RE = re.compile(
    r'<p class="last-updated">\s*<time id="site-last-updated"[^>]*>.*?</time>\s*</p>',
    re.S,
)


def format_stamp(when: datetime.datetime) -> str:
    """Return 'Last updated: Nov 27, 2026, 1:06 PM MT' in America/Denver."""
    when = when.astimezone(TZ)
    hour = when.hour % 12 or 12
    ampm = "AM" if when.hour < 12 else "PM"
    return (
        f"Last updated: {MONTHS[when.month - 1]} {when.day}, {when.year}, "
        f"{hour}:{when.minute:02d} {ampm} MT"
    )


def stamp_html(text: str, when: datetime.datetime) -> str:
    label = format_stamp(when)
    iso = when.astimezone(TZ).isoformat(timespec="seconds")
    replacement = (
        f'<p class="last-updated">'
        f'<time id="site-last-updated" datetime="{iso}">{label}</time>'
        f"</p>"
    )
    updated, count = STAMP_RE.subn(replacement, text, count=1)
    if count != 1:
        raise SystemExit("index.html has no last-updated placeholder")
    return updated


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    root = Path(argv[1]).resolve()
    page = root / "index.html"
    if not page.is_file():
        print(f"no home page at {page}", file=sys.stderr)
        return 2
    when = datetime.datetime.now(TZ)
    text = page.read_text(encoding="utf-8")
    updated = stamp_html(text, when)
    if updated == text:
        print("last-updated stamp unchanged", file=sys.stderr)
        return 2
    page.write_text(updated, encoding="utf-8")
    print(f"stamped {page}: {format_stamp(when)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

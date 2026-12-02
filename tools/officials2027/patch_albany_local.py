#!/usr/bin/env python3
"""Splice the regenerated Albany 2026 general county-office results into the committed Local pages.

build_local_2026.py output is not the last step for these pages (later passes add precinct links and
Research cards), so only the general-result parts are copied from a fresh generator run (GEN dir).
"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
GEN = Path(sys.argv[1])
rel = "candidates/2026-local/albany.html"
cur = (ROOT / rel).read_text(); new = (GEN / rel).read_text()
def block(s):
    a = s.index("<p>2026 Local, November 3, 2026.")
    g = s.index('<h2 class="cand-group-title">County offices</h2>')
    b = s.index('<section class="cand-group">', g)
    return a, b
a, b = block(cur); na, nb = block(new)
cur = cur[:a] + new[na:nb] + cur[b:]
(ROOT / rel).write_text(cur)
names = set(re.findall(r'href="(c/[^"]+\.html)"', new[na:nb]))
n = 0
for h in sorted(names):
    p = ROOT / "candidates/2026-local" / h; g = GEN / "candidates/2026-local" / h
    s = p.read_text(); t = g.read_text()
    if "General result: Not posted." not in s:
        continue
    for pat in [r'<meta name="description" content="[^"]*">', r'<p class="cand-blurb">.*?</p>', r'<p class="cand-res cand-general-line">.*?</p>']:
        m1 = re.search(pat, s); m2 = re.search(pat, t)
        if m1 and m2:
            s = s[:m1.start()] + m2.group(0) + s[m1.end():]
    gv = re.search(r'<th scope="row">General votes</th><td>([^<]*)</td>', t)
    if gv:
        s = s.replace('<th scope="row">General votes</th><td>Not posted</td>', gv.group(0), 1)
    gl = re.search(r'<li><a href="([^"]+)">General results</a> <span class="ext">\(leaves WyoVote\)</span> </li>', t)
    if gl and gl.group(1) not in s:
        m = re.search(r'(<li><a href="[^"]+">Primary results</a> <span class="ext">\(leaves WyoVote\)</span> </li>)', s)
        if m:
            s = s[:m.end()] + "\n              " + gl.group(0) + s[m.end():]
    p.write_text(s); n += 1
print("albany.html spliced;", n, "candidate pages patched")

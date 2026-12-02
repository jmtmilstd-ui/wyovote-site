"""2027 Officials roster: classification of every seat and earlier WyoVote ranks (ranks and labels only).

Reads the 2026 Officials hub as it stood before the changeover (git HEAD:officials.html, or
officials/2026/index.html once the archive exists), the saved wyoleg 2026/2027 rosters, and the
certified 2026 general results. Never reads or writes rating coefficients.
"""
import html, json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
GENERAL = Path("/workspace/wyovote-data/candidates/cycles/2026/general.json")
YEARS = list(range(2015, 2027))


def norm(s):
    s = html.unescape(re.sub(r"\(.*?\)", " ", s))
    return re.sub(r"[^a-z ]", "", s.lower().replace(".", " ").replace("-", " ")).split()


def roster_2026():
    """district -> dict(slug, label, party) from the 2026 hub buttons."""
    arch = ROOT / "officials/2026/index.html"
    if arch.exists():
        text = arch.read_text(); prefix = ""
    else:
        text = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:officials.html"], capture_output=True, text=True, check=True).stdout
        prefix = "officials/"
    out = {}
    for href, label in re.findall(r'<a class="official-btn party-[a-z]+" href="([^"]+)">([^<]+)</a>', text):
        m = re.search(r"\(([RDLI])\) ([HS]\d\d)$", label)
        if not m:
            continue
        slug = href.split("/")[-1].replace(".html", "")
        out[m.group(2)] = dict(slug=slug, label=html.unescape(label), party=m.group(1))
    return out


def wyoleg():
    return json.loads((HERE / "sources/wyoleg_roster_2026_2027.json").read_text())


def general_winners():
    g = json.loads(GENERAL.read_text())
    out = {}
    for r in g["races"]:
        w = [c for c in r["candidates"] if c["winner"]]
        out[(r["office_sought"], r["district"])] = w[0] if w else None
    return out


def page_facts(path):
    s = path.read_text(errors="replace")
    h1 = re.search(r'<h1 id="h-name">(.*?)</h1>', s)
    sub = re.search(r'class="pf-sub">([^<]*)', s)
    ranks = re.findall(r'class="pf-rankline">([^<]*)', s)
    band = re.search(r'pf-band-[a-z]+">([^<]*)', s)
    if not h1:
        return None
    return dict(name=html.unescape(re.sub("<[^>]+>", "", h1.group(1))).strip(), sub=html.unescape(sub.group(1)) if sub else "",
                ranks=[html.unescape(x) for x in ranks], band=band.group(1) if band else "")


def rank_index():
    """year -> list of facts from published Officials pages (2015-2025 archives; 2026 = the session pages)."""
    idx = {}
    for y in YEARS:
        d = ROOT / "officials" / str(y)
        files = [p for p in d.glob("*.html") if p.name != "index.html" and not p.name.endswith("-deep.html")]
        rows = []
        for p in files:
            f = page_facts(p)
            if f and f["ranks"]:
                f["slug"] = p.stem; f["year"] = y; rows.append(f)
        idx[y] = rows
    return idx


ALIASES = {"taliaferro": ["laura pearson", "laura taliaferro"]}


def match_years(name, slug, idx, chamber_hint=None):
    """Published ranks for this person by year. Match on full first+last name; fall back to first initial + last
    name only when the slug also matches (keeps different people with the same surname apart)."""
    want = norm(name)
    first, last = want[0], want[-1]
    alts = {" ".join(norm(a)) for a in ALIASES.get(slug, [])}
    out = []
    for y, rows in idx.items():
        hit = None
        for f in rows:
            n = norm(f["name"])
            if not n:
                continue
            full = (n[0] == first and n[-1] == last) or " ".join(n) in alts or (n[0] + n[-1]) == (first + last)
            loose = n[-1] == last and n[0][0] == first[0] and f["slug"].split("-")[0] == slug.split("-")[0]
            if full or loose:
                hit = f; break
        if hit:
            out.append(dict(year=y, ranks=hit["ranks"], band=hit["band"], slug=hit["slug"], sub=hit["sub"]))
    return out


def roster_2026_from_base(base_fn):
    """Same as roster_2026, read from the fixed base commit (before the changeover)."""
    text = base_fn("officials.html")
    out = {}
    for href, label in re.findall(r'<a class="official-btn party-[a-z]+" href="([^"]+)">([^<]+)</a>', text):
        m = re.search(r"\(([RDLI])\) ([HS]\d\d)$", label)
        if m:
            out[m.group(2)] = dict(slug=href.split("/")[-1].replace(".html", ""), label=html.unescape(label), party=m.group(1))
    return out


def facts_from_text(s):
    h1 = re.search(r'<h1 id="h-name">(.*?)</h1>', s)
    if not h1:
        return None
    sub = re.search(r'class="pf-sub">([^<]*)', s)
    band = re.search(r'pf-band-[a-z]+">([^<]*)', s)
    return dict(name=html.unescape(re.sub("<[^>]+>", "", h1.group(1))).strip(), sub=html.unescape(sub.group(1)) if sub else "",
                ranks=[html.unescape(x) for x in re.findall(r'class="pf-rankline">([^<]*)', s)], band=band.group(1) if band else "")


def rank_index_with_base(base_fn, slugs_2026):
    idx = rank_index()
    rows = []
    for slug in slugs_2026:
        f = facts_from_text(base_fn(f"officials/{slug}.html") or "")
        if f and f["ranks"]:
            f["slug"] = slug; f["year"] = 2026; rows.append(f)
    idx[2026] = rows
    return idx

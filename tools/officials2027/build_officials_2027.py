#!/usr/bin/env python3
"""Build the January 2027 Officials changeover (preview branch officials-2027).

Writes, at live paths:
  officials.html                      current Officials hub (statewide, House, Senate, leadership, counties and towns)
  officials/<slug>.html, -deep.html   93 current legislator pages (returning, chamber switch, new)
  officials/counties/<county>.html    23 county pages: county officers and town officers who hold office on take-office day
  directory/index.html, <letter>.html Directory of current office holders, A-Z, contact cards, no scripts
  officials/2026/                     archive copy of the 2026 hub, profiles and Profiles (same layout as officials/2025/)
  archive/officials.html              lists 2026
  _redirects                          outgoing members' unversioned URLs -> 2026 archive copies
and rewrites internal links to outgoing members so they point straight at the 2026 archive.

Ranks and band labels only, copied from the published pages; coefficients are never read or written.
Rerun after editing tools/officials2027/leadership_2027.json (leadership/committee block) or the sources.
Michael's decisions: Nov 14, 2026 (t517u/t518u). Authorship: MTR Research.
"""
import html, json, re, subprocess, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools"))
import roster as R
import build_county_officials as BCO

BASE = "c421282931342141b9f3541e7eb19833abec7ed3"   # master main when the 2026 roster was archived (Nov 30, 2026)
AS_OF = date(2026, 12, 1)
AS_OF_TXT = "Dec 1, 2026"
TAKE_OFFICE = date(2027, 1, 4)
NOTE_NO_RATING = "No 2027 rating yet. Ratings begin when this member has enough 2027 session votes."
GUIDE = "/guide/WyoVote-Users-Guide-v2.0.pdf"
esc = lambda s: html.escape(str(s), quote=True)


def base(path):
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- page shell (same header/nav/footer as the site)
NAV = [("index.html", "Home", "home"), ("candidates.html", "Candidates", "candidates"), ("committees.html", "Committees", "committees"),
       ("counties.html", "Counties", "counties"), ("officials.html", "Officials", "officials"), ("people/index.html", "Name Index", "people"),
       ("research.html", "Research", "research"), ("archive.html", "Archive", "archive")]


def shell(depth, title, desc, main, current="officials", css=(), body_class="", tail=""):
    r = "../" * depth
    nav = "\n".join(f'            <li><a href="{r}{h}"{" aria-current=\"page\"" if k == current else ""}>{t}</a></li>' for h, t, k in NAV)
    links = "\n".join(f'    <link rel="stylesheet" href="{c}">' for c in css)
    bc = f' class="{body_class}"' if body_class else ""
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(desc)}">
    <link rel="icon" href="{r}assets/img/surveyor-icon.png" type="image/png">
    <link rel="stylesheet" href="{r}css/styles.css">
    <link rel="stylesheet" href="{r}assets/css/site.css">
{links}
  </head>
  <body{bc}>
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="site-header">
      <div class="wrap header-inner">
        <a class="brand" href="{r}index.html">
          <img src="{r}assets/img/surveyor-icon.png" alt="" width="135" height="152">
          <span class="site-name">WyoVote</span>
        </a>
        <nav class="site-nav" aria-label="Site">
          <ul>
{nav}
          </ul>
        </nav>
      </div>
    </header>
{main}
    <footer class="site-footer">
      <div class="wrap footer-inner">
        <nav aria-label="Footer">
          <ul class="footer-links">
            <li><a href="{r}about.html">About</a></li>
            <li><a href="{r}privacy.html">Privacy</a></li>
            <li><a href="{r}contact.html">Contact</a></li>
            <li class="footer-guide"><a href="{GUIDE}">User's Guide</a></li>
          </ul>
        </nav>
        <p>&copy; 2026 WyoVote. All rights reserved.</p>
      </div>
    </footer>
{tail}  </body>
</html>
""".replace("\n\n    <footer", "\n    <footer").replace("\n\n  </head>", "\n  </head>")


OUT_KEY = '<p class="out-key"><span class="out-swatch btn-out" aria-hidden="true"></span> Gold-ringed buttons go to other websites (leaves WyoVote); use Back to return.</p>'
PARTY = {"R": "Republican", "D": "Democrat", "L": "Libertarian", "I": "Independent", "C": "Constitution"}
CH = {"H": ("Representative", "House District", "House"), "S": ("Senator", "Senate District", "Senate")}


# ---------------------------------------------------------------- roster
def slugify(name):
    return re.sub(r"[^a-z]", "", name.lower().replace("'", ""))


def build_roster():
    r26 = R.roster_2026_from_base(base)
    W = R.wyoleg()
    leg26 = {x["legID"]: x["district"] for x in W["2026_H"] + W["2026_S"]}
    gw = R.general_winners()
    on_ballot_s = {k[1] for k in gw if k[0] == "State Senator"}
    used = {v["slug"] for v in r26.values()}
    members = []
    for x in W["2027_H"] + W["2027_S"]:
        d = x["district"]; ch = d[0]
        prev = leg26.get(x["legID"])
        if prev:
            slug = r26[prev]["slug"]
            if prev[0] != ch:
                kind = "switch"
            elif ch == "S" and d not in on_ballot_s:
                kind = "holdover"
            else:
                kind = "returning"
        else:
            slug = slugify(x["lastName"].split()[-1])
            if slug in used:
                slug = slug + "-" + slugify(x["firstName"].split()[0])
            kind = "new"
        used.add(slug)
        name = " ".join(x["name"].split())
        if slug == "taliaferro":
            name = "Laura Taliaferro (formerly Pearson)"
        members.append(dict(slug=slug, name=name, first=x["firstName"].strip(), last=x["lastName"].strip(), district=d, chamber=ch,
                            party=x["party"], legID=x["legID"], email=x.get("eMail") or "", county=x.get("county") or "",
                            kind=kind, prev_district=prev, url=f"https://www.wyoleg.gov/Legislators/2027/{ch}/{x['legID']}"))
    cur = {m["slug"] for m in members}
    outgoing = sorted(v["slug"] for v in r26.values() if v["slug"] not in cur)
    return members, r26, outgoing


# ---------------------------------------------------------------- earlier ranks (published pages only)
def earlier_ranks(m, idx):
    hits = R.match_years(m["name"], m["slug"], idx)
    rows = []
    for h in hits:
        y = h["year"]
        chamber_line = next((x for x in h["ranks"] if x.startswith(("House", "Senate"))), "")
        all_line = next((x for x in h["ranks"] if x.startswith("All")), "")
        office = "House" if chamber_line.startswith("House") else "Senate" if chamber_line.startswith("Senate") else ""
        rows.append(dict(year=y, office=office, chamber=chamber_line, all=all_line.split(": ", 1)[-1] if all_line else "",
                         band=h["band"], href=f"2026/{h['slug']}.html" if y == 2026 else f"{y}/{h['slug']}.html"))
    return sorted(rows, key=lambda r: -r["year"])


def ranks_card(rows, prefix=""):
    if not rows:
        return ""
    trs = "\n".join(
        f'                <tr><td><a href="{prefix}{esc(r["href"])}">{r["year"]}</a></td><td>{esc(r["chamber"])}</td><td>{esc(r["all"])}</td>'
        f'<td><span class="pf-band pf-band-{esc(r["band"].lower())}">{esc(r["band"])}</span></td></tr>' for r in rows)
    return f"""        <section class="pf-card" aria-labelledby="h-earlier">
          <h2 id="h-earlier">Earlier WyoVote ranks</h2>
          <p class="deep-note rank-legend">Rank: 1 = MOST Conservative. Each year is that year&rsquo;s published WyoVote rank and band. The year opens that year&rsquo;s page.</p>
          <div class="deep-scroll">
            <table class="deep-table">
              <thead><tr><th scope="col">Year</th><th scope="col">Chamber rank</th><th scope="col">All legislators</th><th scope="col">Band</th></tr></thead>
              <tbody>
{trs}
              </tbody>
            </table>
          </div>
        </section>
"""


def rating_card():
    return f"""        <section class="pf-card pf-rating" aria-labelledby="h-num">
          <h2 id="h-num">Rating</h2>
          <p class="pf-norate">{esc(NOTE_NO_RATING)}</p>
        </section>
"""


# ---------------------------------------------------------------- leadership / committees (one data file)
def leadership():
    return json.loads((HERE / "leadership_2027.json").read_text())


def lead_roles(L, m):
    if L["status"] == "tba":
        return None
    roles = [r["role"] for r in L["leadership"].get(CH[m["chamber"]][2], []) if r.get("district") == m["district"]]
    for c in L["committees"]:
        for x in c.get("members", []):
            if x.get("district") == m["district"]:
                roles.append(f'{c.get("chamber", "")} {c["name"]} Committee{", " + x["role"] if x.get("role") and x["role"] != "Member" else ""}')
    return roles


def lead_label(L):
    return L["label_preliminary"] if L["status"] == "preliminary" else "Official list"


def lead_sources(L, prefix=""):
    srcs = L.get("sources") or []
    if not srcs:
        return f' Source: {esc(L.get("source", ""))}.' if L.get("source") else ""
    links = "; ".join(f'<a href="{esc(x["url"])}">{esc(x["title"])}</a> <span class="ext">(leaves WyoVote)</span>' for x in srcs)
    return f" Sources: {links}."


def lead_card(L, m):
    roles = lead_roles(L, m)
    if roles is None:
        body = '          <p class="pf-tba">To be announced.</p>'
    else:
        items = "".join(f"<li>{esc(x)}</li>" for x in roles) or "<li>None listed.</li>"
        src = lead_sources(L)
        body = f'          <p class="pf-prelim">{esc(lead_label(L))}.{src}</p>\n          <ul class="pf-list">{items}</ul>'
    return f"""        <section class="pf-card" aria-labelledby="h-lead">
          <h2 id="h-lead">Leadership and committees</h2>
{body}
        </section>
"""


def contact_card(m):
    email = f'<a href="mailto:{esc(m["email"])}">{esc(m["email"])}</a>' if m["email"] else "Will be posted."
    return f"""        <section class="pf-card" aria-labelledby="h-contact">
          <h2 id="h-contact">Official contact</h2>
          <table class="cand-facts">
            <tr><th scope="row">E-mail</th><td>{email}</td></tr>
            <tr><th scope="row">Legislature page</th><td><a href="{esc(m["url"])}">wyoleg.gov member page</a> <span class="ext">(leaves WyoVote)</span></td></tr>
          </table>
          <p class="deep-note">Official Legislature e-mail from the wyoleg.gov member list, as of {AS_OF_TXT}. Personal phones and home addresses are not shown.</p>
        </section>
"""


def status_line(m):
    a, dist, cham = CH[m["chamber"]]
    if m["kind"] == "returning":
        return "Re-elected at the latest general election."
    if m["kind"] == "holdover":
        return "Holdover senator. This seat was not on the latest ballot; the term continues."
    if m["kind"] == "switch":
        pa, pd, pc = CH[m["prev_district"][0]]
        return f"Moved from the {pc} ({pd} {int(m['prev_district'][1:]):02d}) to the {cham}. Elected at the latest general election."
    return "New member. Elected at the latest general election."


def sub_line(m):
    a, dist, cham = CH[m["chamber"]]
    return f'{a} · {dist} {int(m["district"][1:]):02d} · {PARTY.get(m["party"], m["party"])}'


def section_by_id(text, sid):
    m = re.search(r'\s*<section class="pf-card[^"]*" aria-labelledby="%s">.*?</section>\n?' % sid, text, re.S)
    return m.group(0) if m else ""


def candidate_page(m):
    """2026 campaign Profile for a new member (candidates/2026-primary/c/<slug>.html)."""
    idx = json.loads((ROOT / "data/candidates-2026-primary.json").read_text())
    want = R.norm(m["name"])
    for c in idx["candidates"]:
        if "State" not in c.get("office", "") or c.get("result") != "Won":
            continue
        n = R.norm(c["name"])
        if n and n[-1] == want[-1] and n[0][0] == want[0][0]:
            p = ROOT / "candidates/2026-primary/c" / f'{c["slug"]}.html'
            if p.exists():
                return p
    return None


def profile_page(m, L, ranks):
    a, dist, cham = CH[m["chamber"]]
    old = base(f"officials/{m['slug']}.html") if m["kind"] != "new" else None
    news = section_by_id(old, "h-news") if old else ""
    arch = ""
    if m["kind"] != "new":
        arch = f'        <p class="pf-deeper">Last session&rsquo;s page, with ranks, bands and votes: <a href="2026/{m["slug"]}.html">{esc(m["name"])}, 2026</a>.</p>\n'
    camp = ""
    if m["kind"] == "new":
        cp = candidate_page(m)
        if cp:
            camp = f'        <p class="pf-deeper">Campaign Profile from the latest election: <a href="../{cp.relative_to(ROOT).as_posix()}">{esc(m["name"])}</a>.</p>\n'
    main = f"""    <main id="main" class="profile">
      <div class="wrap">

        <p class="back-row"><a class="back-btn" href="../officials.html">← Back to Officials</a></p>
        {OUT_KEY}
        <section class="pf-head" aria-labelledby="h-name">
          <h1 id="h-name">{esc(m["name"])}</h1>
          <p class="pf-sub">{esc(sub_line(m))}</p>
          <p class="pf-sub">{esc(status_line(m))}</p>
          <p class="pf-links"><a class="pf-btn btn-out" href="{esc(m["url"])}">Official wyoleg.gov page ↗</a> <span class="pf-asof">As of {AS_OF_TXT}</span></p>
        </section>
        <p class="pf-dive"><a class="pf-dive-btn" href="{m["slug"]}-deep.html">Profile →</a></p>
{rating_card()}{ranks_card(ranks)}{lead_card(L, m)}{contact_card(m)}{news.strip() and ("        " + news.strip() + chr(10))}{arch}{camp}        <p class="pf-foot">Ranks and bands are copied from the published WyoVote reports for each year shown. MTR Research.</p>

      </div>
    </main>"""
    return shell(1, f'{m["name"]} — Officials — WyoVote', f'{m["name"]}, {dist} {int(m["district"][1:]):02d}: current office, official contact, and earlier WyoVote ranks.',
                 main, css=("profile.css",), body_class="pf")


def deep_page(m, L, ranks):
    a, dist, cham = CH[m["chamber"]]
    head_extra = rating_card() + lead_card(L, m)
    if m["kind"] != "new":
        s = base(f"officials/{m['slug']}-deep.html")
        for sid in ("h-issue", "h-votes"):
            s = s.replace(section_by_id(s, sid), "\n")
        s = re.sub(r'<title>.*?</title>', f'<title>{esc(m["name"])} — Profile — WyoVote</title>', s, count=1)
        s = re.sub(r'(<meta name="description" content=")[^"]*', lambda x: x.group(1) + esc(f'{m["name"]}, {dist} {int(m["district"][1:]):02d}: Profile with earlier WyoVote ranks, committee record, results and research.'), s, count=1)
        s = re.sub(r'<p class="pf-sub">Profile · [^<]*</p>', f'<p class="pf-sub">Profile · {esc(dist)} {int(m["district"][1:]):02d} · {esc(PARTY.get(m["party"], m["party"]))}</p>', s, count=1)
        s = s.replace('<span class="pf-asof">Ranks and bands are copied from the published WyoVote rating reports. Nothing here is estimated.</span></p>',
                      f'<span class="pf-asof">Ranks and bands are copied from the published WyoVote rating reports. Nothing here is estimated. As of {AS_OF_TXT}.</span> '
                      f'<a class="pf-btn" href="2026/{m["slug"]}-deep.html">2026 Profile, with issue areas and votes →</a></p>', 1)
        i = s.index("</section>", s.index('aria-labelledby="h-name"')) + len("</section>")
        s = s[:i] + "\n" + head_extra.rstrip("\n") + s[i:]
        s = re.sub(r'<p class="pf-foot">Session page: <a href="[^"]+">[^<]*</a>\.</p>',
                   f'<p class="pf-foot">Officials page: <a href="{m["slug"]}.html">{esc(m["name"])}</a>. MTR Research.</p>', s)
        s = re.sub(r"\n{3,}", "\n\n", s)
        assert "coefficient" not in s.lower()
        return s
    cp = candidate_page(m)
    research = ""
    if cp:
        t = cp.read_text()
        research = section_by_id(t, "h-research")
        research = research.replace('href="../../../', 'href="../')
    arch = ""
    if ranks:
        y = ranks[0]
        arch = f'        <p class="pf-deeper">Latest earlier Profile: <a href="{y["year"]}/{ranks[0]["href"].split("/")[-1].replace(".html", "-deep.html")}">{esc(m["name"])}, {y["year"]}</a>.</p>\n'
    camp = f'        <p class="pf-deeper">Campaign Profile from the latest election: <a href="../{cp.relative_to(ROOT).as_posix()}">{esc(m["name"])}</a>.</p>\n' if cp else ""
    main = f"""    <main id="main" class="profile">
      <div class="wrap">

        <p class="back-row"><a class="back-btn" href="{m["slug"]}.html">← Back to {esc(m["name"])}</a></p>
        <section class="pf-head" aria-labelledby="h-name">
          <h1 id="h-name">{esc(m["name"])}</h1>
          <p class="pf-sub">Profile · {esc(dist)} {int(m["district"][1:]):02d} · {esc(PARTY.get(m["party"], m["party"]))}</p>
          <p class="pf-links"><span class="pf-asof">New member. Ranks and bands are copied from the published WyoVote rating reports. Nothing here is estimated. As of {AS_OF_TXT}.</span></p>
        </section>
{head_extra}{ranks_card(ranks)}{("        " + research.strip() + chr(10)) if research else ""}{arch}{camp}        <p class="pf-foot">Officials page: <a href="{m["slug"]}.html">{esc(m["name"])}</a>. MTR Research.</p>

      </div>
    </main>"""
    return shell(1, f'{m["name"]} — Profile — WyoVote', f'{m["name"]}, {dist} {int(m["district"][1:]):02d}: Profile.', main,
                 css=("profile.css",), body_class="pf")


# ---------------------------------------------------------------- 2026 archive (same layout as officials/2025/)
def deepen(s):
    s = re.sub(r'(?<=["\'])\.\./', "../../", s)
    s = s.replace('href="profile.css"', 'href="../profile.css"').replace('src="votes.js"', 'src="../votes.js"')
    return s


def archive_2026(r26, members):
    cur = {m["slug"] for m in members}
    n = 0
    for d, v in r26.items():
        slug = v["slug"]
        s = deepen(base(f"officials/{slug}.html")).replace('href="statewide/', 'href="../statewide/')
        s = s.replace('<body class="pf">', '<body class="pf pf-2026">', 1)
        s = s.replace('href="../../officials.html">← Back to Officials</a>', 'href="index.html">← Back to 2026 Officials</a>', 1)
        s = s.replace("Today’s numbers", "2026 numbers")
        s = re.sub(r" Preview page, built \d{4}-\d\d-\d\d\.", "", s)
        if slug not in cur:
            s = re.sub(r'(<p class="pf-sub">[^<]*)</p>', r"\1 · Served through 2026</p>", s, count=1)
        else:
            s = s.replace('<p class="pf-dive">', f'<p class="pf-deeper">Current page: <a href="../{slug}.html">{esc(next(m["name"] for m in members if m["slug"] == slug))}</a>.</p>\n        <p class="pf-dive">', 1)
        write(f"officials/2026/{slug}.html", s); n += 1
        t = deepen(base(f"officials/{slug}-deep.html")).replace('href="statewide/', 'href="../statewide/')
        cur_link = f' <a class="pf-btn" href="../{slug}-deep.html">Current Profile →</a>' if slug in cur else ""
        t = t.replace('<span class="pf-asof">Ranks and bands are copied from the published WyoVote rating reports. Nothing here is estimated.</span></p>',
                      f'<span class="pf-asof">This Profile runs through 2026. Ranks and bands are copied from the published WyoVote rating reports. Nothing here is estimated.</span>{cur_link}</p>', 1)
        if slug not in cur:
            t = re.sub(r'(<p class="pf-sub">[^<]*)</p>', r"\1 · Served through 2026</p>", t, count=1)
        write(f"officials/2026/{slug}-deep.html", t); n += 1
    # hub: the 2025 archive hub is the template
    tpl = (ROOT / "officials/2025/index.html").read_text()
    hub = base("officials.html")
    def grid(sec):
        m = re.search(r'aria-labelledby="%s-heading">.*?(<ul class="officials-grid">.*?</ul>)' % sec, hub, re.S)
        return m.group(1).replace('href="officials/', 'href="')
    out = tpl
    for sec in ("house", "senate"):
        out = re.sub(r'(aria-labelledby="%s-heading">.*?)<ul class="officials-grid">.*?</ul>' % sec, lambda x: x.group(1) + grid(sec), out, count=1, flags=re.S)
    out = out.replace("2025", "2026")
    write("officials/2026/index.html", out); n += 1
    return n


def update_archive_list():
    p = ROOT / "archive/officials.html"
    s = p.read_text()
    if "officials/2026/index.html" not in s:
        s = s.replace('<li class="archive-item"><a href="../officials/2025/index.html">2025</a>',
                      '<li class="archive-item"><a href="../officials/2026/index.html">2026</a> <span class="archive-meta">Session roster</span></li>\n'
                      '            <li class="archive-item"><a href="../officials/2025/index.html">2025</a>', 1)
    p.write_text(s)


def fix_archive_latest_links(cur):
    """2015-2025 archive Profiles said 'Latest Profile: 2026' and linked the unversioned page; point them at the 2026 copy."""
    n = 0
    for p in (ROOT / "officials").glob("20[12][0-9]/*-deep.html"):
        if p.parent.name == "2026":
            continue
        s = p.read_text()
        t = re.sub(r'<a class="pf-btn" href="\.\./([a-z-]+)-deep\.html">Latest Profile: 2026 →</a>',
                   lambda m: f'<a class="pf-btn" href="../2026/{m.group(1)}-deep.html">2026 Profile →</a>', s)
        if t != s:
            p.write_text(t); n += 1
    return n


def rewrite_outgoing_links(outgoing):
    """Internal links to outgoing members' unversioned pages -> the 2026 archive copies (redirects cover outside links)."""
    pat = re.compile(r'(?<![\w-])((?:\.\./)*)officials/(%s)(-deep)?\.html' % "|".join(map(re.escape, outgoing)))
    changed = 0
    for p in list(ROOT.rglob("*.html")) + list((ROOT / "data").rglob("*.json")):
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith((".git/", "tools/", "officials/2026/")):
            continue
        s = p.read_text(errors="surrogateescape")
        if "officials/" not in s:
            continue
        t = pat.sub(lambda m: f"{m.group(1)}officials/2026/{m.group(2)}{m.group(3) or ''}.html", s)
        if t != s:
            p.write_text(t, errors="surrogateescape"); changed += 1
    return changed


def redirects(outgoing):
    p = ROOT / "_redirects"
    s = p.read_text()
    start, end = "# officials-2027: outgoing 2026 members -> 2026 archive (begin)", "# officials-2027 (end)"
    s = re.sub(r"\n?%s.*?%s\n" % (re.escape(start), re.escape(end)), "\n", s, flags=re.S)
    lines = [start,
             "# Officials changeover: members who left office keep their 2026 pages in the Archive (/officials/2026/).",
             "# Old links to their current-roster URLs go to those 2026 copies. Current members keep their URLs."]
    for slug in outgoing:
        for suf in ("", "-deep"):
            lines.append(f"/officials/{slug}{suf}.html /officials/2026/{slug}{suf}.html 301")
            lines.append(f"/officials/{slug}{suf} /officials/2026/{slug}{suf}.html 301")
    lines.append(end)
    s = s.rstrip("\n") + "\n" + "\n".join(lines) + "\n"
    # Older rules that pointed at an outgoing member's unversioned page go straight to the 2026 copy (no chain).
    tgt = re.compile(r"^(\S+ )/officials/(%s)(-deep)?\.html( \d{3})$" % "|".join(map(re.escape, outgoing)), re.M)
    s = tgt.sub(lambda m: f"{m.group(1)}/officials/2026/{m.group(2)}{m.group(3) or ''}.html{m.group(4)}", s)
    # Cloudflare Pages counts every rule after the first dynamic (splat/placeholder) rule against the
    # 100-dynamic limit and drops the rest, so static rules must all come first. Order within each kind is kept.
    note = "# Dynamic rules (splats) go last: Cloudflare counts every rule after the first dynamic rule as dynamic (limit 100)."
    body = [l for l in s.split("\n") if l != note]
    is_dyn = lambda l: bool(l.strip()) and not l.startswith("#") and ("*" in l.split()[0] or re.search(r":[A-Za-z]", l.split()[0]))
    dyn = [l for l in body if is_dyn(l)]
    stat = [l for l in body if not is_dyn(l)]
    s = "\n".join(stat).rstrip("\n") + "\n\n" + note + "\n" + "\n".join(dyn) + "\n"
    s = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", s).replace("\n\n# officials-2027: outgoing", "\n# officials-2027: outgoing")
    p.write_text(s)
    return len(lines) - 4


# ---------------------------------------------------------------- counties and towns (2027 holders)
def county_2027(path):
    d = BCO.apply_term_switch(BCO.load_county(path), TAKE_OFFICE)
    out = {"county": d["county"], "slug": path.stem, "groups": {}, "sources": d.get("sources") or {}}
    for g in d["groups"]:
        if g["id"] not in ("county", "municipal"):
            continue
        offices = []
        for o in g.get("offices") or []:
            keep = [h for h in o.get("holders") or [] if not re.search(r"January( \d+,)? 2027", str(h.get("term_end") or ""))]
            seen = set(); hs = []
            for h in keep:
                k = (h["name"], h.get("party"))
                if k not in seen:
                    seen.add(k); hs.append(h)
            offices.append(dict(o, holders=hs))
        out["groups"][g["id"]] = dict(g, offices=offices)
    return out


def holder_li(h, depth):
    name = h["name"]
    blank = bool(re.match(r"(not yet|vacant)", name, re.I))
    party = {"REP": "R", "DEM": "D", "R": "R", "D": "D", "LIB": "L", "IND": "I", "CON": "C"}.get((h.get("party") or "").upper(), "")
    ptxt = f" ({party})" if party else ""
    role = f", {esc(h['role'])}" if h.get("role") and h["role"] not in ("interim",) else ""
    href = h.get("href")
    if href and not blank and (ROOT / href.split("#")[0]).exists():
        nm = f'<a href="{"../" * depth}{esc(href)}">{esc(name)}</a>'
    else:
        nm = esc(name)
    return f"<li>{nm}{ptxt}{role}</li>"


def boxes(group, depth):
    out = []
    for o in group["offices"]:
        hs = o["holders"]
        lis = "".join(holder_li(h, depth) for h in hs) if hs else '<li class="co-blank">Not yet confirmed (no official source posted)</li>'
        out.append(f'<div class="co-box"><h4 class="co-box-title">{esc(o["office"])}</h4><ul class="co-names">{lis}</ul></div>')
    return '<div class="co-boxes">' + "\n".join(out) + "</div>"


def county_page(c, contacts):
    cc = contacts["counties"][c["county"]]
    cg = c["groups"].get("county"); mg = c["groups"].get("municipal")
    county_html = boxes(cg, 2) if cg else '<p>Not yet confirmed.</p>'
    if mg and mg["offices"]:
        towns = boxes(mg, 2)
    else:
        towns = '<p class="co-blank">Town officers are not yet confirmed from an official source.</p>'
    main = f"""    <main id="main">
      <div class="wrap back-wrap">
        <p class="back-row"><a class="back-btn" href="../../officials.html#counties-heading">← Back to Officials</a></p>
      </div>
      <section class="page-hero">
        <div class="wrap">
          <h1>{esc(c["county"])} County officials</h1>
          <p class="officials-asof">As of {AS_OF_TXT}</p>
        </div>
      </section>
      <section class="page-body">
        <div class="wrap">
          <p class="intro">Office holders when the new terms begin: winners of the latest general election plus officers whose seats were not on the ballot. Names come from official county and town results and rosters. A seat with no official source is shown as not yet confirmed rather than guessed. Party letter: (R) Republican, (D) Democrat; town offices are nonpartisan.</p>
          <p class="year-choice">Legislators and statewide officers for this county are on the <a href="../../officials.html">Officials</a> page. The county report and precinct people are on <a href="../../counties/{esc(c["slug"])}.html">Counties</a>.</p>
          <section class="officials-section co-group" aria-labelledby="co-county">
            <h2 id="co-county">County offices</h2>
            {county_html}
          </section>
          <section class="officials-section co-group" aria-labelledby="co-towns">
            <h2 id="co-towns">City and town offices</h2>
            {towns}
          </section>
          <section class="officials-section" aria-labelledby="co-contact">
            <h2 id="co-contact">Official county contact</h2>
            <p>{esc(c["county"])} County Clerk&rsquo;s office: {esc(cc["address"])}. Phone {esc(cc["phone"])}. E-mail <a href="mailto:{esc(cc["email"])}">{esc(cc["email"])}</a>. County website: <a href="{esc(cc["website"])}">{esc(cc["website"].replace("https://", ""))}</a> <span class="ext">(leaves WyoVote)</span>.</p>
            <p class="deep-note">From the Secretary of State&rsquo;s Wyoming County Clerks list. Town office contacts will be posted.</p>
          </section>
        </div>
      </section>
    </main>"""
    return shell(2, f'{c["county"]} County officials — WyoVote', f'County and town office holders in {c["county"]} County, Wyoming, with the official county contact.', main)


# ---------------------------------------------------------------- hub
STATE = [("Governor", "Eric Barlow", "R", "barlow"), ("Secretary of State", "Robert Short", "R", "short"), ("State Auditor", "Kristi Racines", "R", "racines"),
         ("State Treasurer", "Curt Meier", "R", "meier"), ("Superintendent of Public Instruction", "Steve Harshman", "R", "harshman")]


def check_statewide():
    gw = R.general_winners()
    for office, name, party, slug in STATE:
        w = gw[(office, None)]
        assert R.norm(w["name_on_ballot"])[-1] == R.norm(name)[-1], (office, w["name_on_ballot"])


def btn(m):
    last, first = m["last"], m["first"]
    label = f'{last}, {first}'
    if m["slug"] == "taliaferro":
        label = "Taliaferro, Laura (formerly Pearson)"
    return f'            <li><a class="official-btn party-{m["party"].lower()}" href="officials/{m["slug"]}.html">{esc(label)} ({m["party"]}) {m["district"]}</a></li>'


def lead_hub(L, members):
    if L["status"] == "tba":
        return '          <p class="pf-tba">House and Senate leadership and committee assignments: to be announced. Each house elects its presiding officer when the session convenes.</p>'
    by = {m["district"]: m for m in members}
    parts = [f'          <p class="pf-prelim">{esc(lead_label(L))}.{lead_sources(L)}</p>']
    lb = []
    for cham in ("Senate", "House"):
        rows = "".join(f'<li>{esc(r["role"])}: <a href="officials/{by[r["district"]]["slug"]}.html">{esc(by[r["district"]]["name"])}</a></li>' for r in L["leadership"].get(cham, []) if r.get("district") in by)
        if rows:
            lb.append(f'<div class="co-box"><h3 class="co-box-title">{cham} leadership</h3><ul class="co-names">{rows}</ul></div>')
    if lb:
        parts.append('          <div class="co-boxes">' + "\n".join(lb) + "</div>")
    for cham in ("Senate", "House"):
        bx = []
        for c in [c for c in L["committees"] if c.get("chamber") == cham]:
            rows = "".join(f'<li><a href="officials/{by[x["district"]]["slug"]}.html">{esc(by[x["district"]]["name"])}</a>{(", " + esc(x["role"])) if x.get("role") and x["role"] != "Member" else ""}</li>' for x in c.get("members", []) if x.get("district") in by)
            bx.append(f'<div class="co-box"><h4 class="co-box-title">{esc(c["name"])}</h4><ul class="co-names">{rows}</ul></div>')
        if bx:
            parts.append(f'          <h3>{cham} standing committees</h3>\n          <div class="co-boxes">' + "\n".join(bx) + "</div>")
    return "\n".join(parts)


def hub(members, L, counties):
    house = sorted([m for m in members if m["chamber"] == "H"], key=lambda m: (m["last"].lower(), m["first"].lower()))
    senate = sorted([m for m in members if m["chamber"] == "S"], key=lambda m: (m["last"].lower(), m["first"].lower()))
    contacts = json.loads((HERE / "sources/contacts.json").read_text())
    st = "\n".join(f'            <li><a class="official-btn party-{p.lower()} btn-out" href="{esc(contacts["statewide"][o]["website"])}">{esc(o)} — {esc(n)} ({p})</a></li>' for o, n, p, s in STATE)
    stp = " · ".join(f'<a href="officials/statewide/{s}.html">{esc(n)}</a>' for o, n, p, s in STATE)
    cbtn = "\n".join(f'            <li><a class="official-btn general" href="officials/counties/{c["slug"]}.html">{esc(c["county"])}</a></li>' for c in counties)
    main = f"""    <main id="main">
      <div class="wrap back-wrap">
        <p class="back-row"><a class="back-btn" href="index.html">← Back to Home</a></p>
      </div>
      <section class="page-hero">
        <div class="wrap">
          <h1>Officials</h1>
          <p class="officials-asof">As of {AS_OF_TXT}</p>
        </div>
      </section>
      <section class="page-body">
        <div class="wrap">
          <p class="intro">Wyoming&rsquo;s current statewide officers, legislators, and county and town officers. House and Senate buttons open each legislator&rsquo;s WyoVote page. Party letter: (R) Republican, (D) Democrat.</p>
          <p class="year-choice">Current office holders. Earlier years are available in the <a href="archive/officials.html">Archive</a>.</p>
          <!-- Officials changeover: these pages show the officials serving in the 2027-2028 Legislature and current county and town officers. The 2026 hub and every 2026 legislator page, including members who left office, are kept in the Archive at officials/2026/. Old links to a departed member's page redirect (301) to that member's 2026 copy; see _redirects. -->
          <p class="year-choice">The Officials pages show the 2027&ndash;2028 Legislature. For the 2026 legislators and their pages, including members who left office, go to the <a href="officials/2026/index.html">2026 Officials Archive</a>. Old links to a departed member&rsquo;s page open that member&rsquo;s 2026 page.</p>

          <nav class="officials-jump" aria-label="On this page">
            <a class="jump-btn" href="#state-heading">State</a>
            <a class="jump-btn" href="#house-heading">House</a>
            <a class="jump-btn" href="#senate-heading">Senate</a>
            <a class="jump-btn" href="#counties-heading">Counties and towns</a>
            <a class="jump-btn jump-directory" href="directory/index.html">Directory</a>
            <a class="jump-link" href="#lead-heading">Leadership and committees</a>
            <a class="jump-link" href="#general-heading">General links</a>
          </nav>

          {OUT_KEY}

          <p class="officials-rating-note">Ratings: each legislator&rsquo;s page shows the rating once there are enough session votes in the new session. Earlier WyoVote ranks are shown with their year.</p>

        <section class="officials-section" aria-labelledby="state-heading">
          <h2 id="state-heading">State</h2>
          <ul class="officials-grid">
{st}
          </ul>
          <p class="year-choice">Statewide Profiles: {stp}. All terms since 2007: <a href="statewide-profiles.html">Statewide Profiles</a>.</p>
        </section>

        <section class="officials-section" aria-labelledby="house-heading">
          <h2 id="house-heading">House</h2>
          <ul class="officials-grid">
{chr(10).join(btn(m) for m in house)}
          </ul>
        </section>

        <section class="officials-section" aria-labelledby="senate-heading">
          <h2 id="senate-heading">Senate</h2>
          <ul class="officials-grid">
{chr(10).join(btn(m) for m in senate)}
          </ul>
        </section>

        <section class="officials-section" aria-labelledby="lead-heading">
          <h2 id="lead-heading">Leadership and committees</h2>
{lead_hub(L, members)}
        </section>

        <section class="officials-section" aria-labelledby="counties-heading">
          <h2 id="counties-heading">Counties and towns</h2>
          <p class="intro">County officers and city and town officers, one page per county.</p>
          <ul class="officials-grid">
{cbtn}
          </ul>
        </section>

        <section class="officials-section" aria-labelledby="general-heading">
          <h2 id="general-heading">General links</h2>
          <ul class="officials-grid officials-grid-general">
            <li><a class="official-btn general btn-out" href="https://www.wyoleg.gov/">Wyoming Legislature</a></li>
            <li><a class="official-btn general btn-out" href="https://www.wyoleg.gov/Legislators">Legislators (wyoleg.gov)</a></li>
            <li><a class="official-btn general btn-out" href="https://governor.wyo.gov/">Governor&#x27;s Office</a></li>
            <li><a class="official-btn general btn-out" href="https://sos.wyo.gov/Elections/Default.aspx">Secretary of State — Elections</a></li>
            <li><a class="official-btn general btn-out" href="https://www.wyo.gov/state-government/elected-officials">Statewide Elected Officials (wyo.gov)</a></li>
          </ul>
        </section>
        </div>
      </section>
    </main>"""
    return shell(0, "Officials — WyoVote", "Current Wyoming statewide officers, legislators, and county and town officers, with links to official pages and a Directory.", main)


# ---------------------------------------------------------------- Directory (no scripts)
LETTERS = [chr(c) for c in range(ord("A"), ord("Z") + 1)]


def last_name_key(name):
    n = re.sub(r"\(.*?\)|\".*?\"", " ", name)
    n = re.sub(r",? (Jr\.?|Sr\.?|II|III|IV)$", "", n.strip())
    parts = n.split()
    return (parts[-1] if parts else name).strip(",.").lower(), name.lower()


TOWN_ALIAS = {"La Grange": "Lagrange"}


def town_contacts():
    return json.loads((HERE / "sources/town_contacts_wam_2026.json").read_text())


def town_of(office, names):
    o = re.sub(r"^(City|Town) of ", "", office)
    for a, b in TOWN_ALIAS.items():
        if o.startswith(a):
            o = b + o[len(a):]
    for n in sorted(names, key=len, reverse=True):
        if o.lower() == n.lower() or o.lower().startswith(n.lower() + " "):
            return n, n + o[len(n):]
    raise SystemExit(f"town not found for office {office!r}")


def town_slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")


def town_lines(t):
    return [("Town hall", t.get("phone", ""), "tel"), ("E-mail", t.get("email", ""), "mail"),
            ("Website", ("https://" + t["website"]) if t.get("website") else "", "url")]


TOWN_NOTE = "Town or city hall contact from the Wyoming Association of Municipalities directory."


def towns_index(counties):
    TC = town_contacts()["towns"]
    T = {n: dict(contact=TC[n], counties=set(), offices=[]) for n in TC}
    for c in counties:
        mg = c["groups"].get("municipal")
        for o in (mg["offices"] if mg else []):
            n, office = town_of(o["office"], TC)
            T[n]["counties"].add(c["county"])
            T[n]["county_slug"] = c["slug"]
            T[n]["offices"].append(dict(o, office=office))
    return T


def directory_entries(members, counties, contacts):
    E = []
    for o, n, p, s in STATE:
        c = contacts["statewide"][o]
        E.append(dict(name=n, office=o, where="State of Wyoming", party=p, href=f"officials/statewide/{s}.html",
                      lines=[("Website", c["website"], "url"), ("Phone", c["phone"], "tel"), ("E-mail", c["email"], "mail"), ("Office", c["address"], "")],
                      note=c.get("note") or "Office contact from the office&rsquo;s official website."))
    for m in members:
        a, dist, cham = CH[m["chamber"]]
        E.append(dict(name=m["name"], office=f"State {a}, {dist} {int(m['district'][1:]):02d}", where=(m["county"] + " County" if "," not in m["county"] else m["county"] + " counties") if m["county"] else "", party=m["party"],
                      href=f"officials/{m['slug']}.html", lines=[("E-mail", m["email"], "mail"), ("Legislature page", m["url"], "url")],
                      note="Official Legislature e-mail from the wyoleg.gov member list."))
    for c in counties:
        cc = contacts["counties"][c["county"]]
        g = c["groups"].get("county")
        for o in (g["offices"] if g else []):
            for h in o["holders"]:
                if re.match(r"(not yet|vacant)", h["name"], re.I):
                    continue
                party = {"REP": "R", "DEM": "D", "R": "R", "D": "D"}.get((h.get("party") or "").upper(), "")
                href = h.get("href") if h.get("href") and (ROOT / h["href"]).exists() else ""
                office = re.sub(r"s$", "", o["office"]) if o["office"].endswith("Commissioners") else o["office"]
                E.append(dict(name=h["name"], office=office, where=f'{c["county"]} County', party=party, href=href,
                              lines=[("County Clerk&rsquo;s office", cc["phone"], "tel"), ("E-mail", cc["email"], "mail"), ("County website", cc["website"], "url")],
                              note="County office contact from the Secretary of State&rsquo;s county clerk list. A direct office line will be posted."))
    for n, t in towns_index(counties).items():
        where = f"{n}, " + " and ".join(sorted(t["counties"] or {t["contact"].get("county", "")})) + " County"
        for o in t["offices"]:
            for h in o["holders"]:
                if re.match(r"(not yet|vacant)", h["name"], re.I):
                    continue
                href = h.get("href") if h.get("href") and (ROOT / h["href"].split("#")[0]).exists() else ""
                office = o["office"] + (f", {h['role']}" if h.get("role") and h["role"] != "interim" else "")
                E.append(dict(name=h["name"], office=office, where=where, party="", href=href, town=n,
                              lines=town_lines(t["contact"]), note=TOWN_NOTE + f' <a href="towns.html#{town_slug(n)}">All {esc(n)} officers</a>.'))
    return E


def towns_page(counties):
    T = towns_index(counties)
    nav = " ".join(f'<a class="dir-letter" href="#{town_slug(n)}">{esc(n)}</a>' for n in sorted(T))
    blocks = []
    n_off = 0
    for n in sorted(T):
        t = T[n]; c = t["contact"]
        cty = " and ".join(sorted(t["counties"])) or c.get("county", "")
        addr = ", ".join(c.get("address") or [])
        rows = []
        for label, val, kind in town_lines(c) + [("Address", addr, "")]:
            if not val:
                rows.append(f"<dt>{label}</dt><dd>Not listed.</dd>")
            elif kind == "mail":
                rows.append(f'<dt>{label}</dt><dd><a href="mailto:{esc(val)}">{esc(val)}</a></dd>')
            elif kind == "url":
                rows.append(f'<dt>{label}</dt><dd><a href="{esc(val)}">{esc(val.replace("https://", "").replace("www.", "").rstrip("/"))}</a> <span class="ext">(leaves WyoVote)</span></dd>')
            elif kind == "tel":
                rows.append(f'<dt>{label}</dt><dd><a href="tel:+1{re.sub(r"[^0-9]", "", val)}">{esc(val)}</a></dd>')
            else:
                rows.append(f"<dt>{label}</dt><dd>{esc(val)}</dd>")
        offs = []
        for o in t["offices"]:
            hs = [h for h in o["holders"] if not re.match(r"(not yet|vacant)", h["name"], re.I)]
            n_off += len(hs)
            names = ", ".join(holder_li(h, 1)[4:-5] for h in hs) if hs else "Not yet confirmed (no official source posted)"
            offs.append(f"<li><strong>{esc(o['office'])}:</strong> {names}</li>")
        offl = "".join(offs) if offs else "<li>Officers not yet confirmed from an official source.</li>"
        county_link = f' <a href="../officials/counties/{t["county_slug"]}.html">{esc(cty)} County page</a>.' if t.get("county_slug") else ""
        blocks.append(f"""          <li class="dir-card dir-town" id="{town_slug(n)}" aria-labelledby="t-{town_slug(n)}">
            <h2 id="t-{town_slug(n)}" class="dir-name dir-town-name">{esc(n)}</h2>
            <p class="dir-where">{esc(cty)} County.{county_link}</p>
            <dl class="dir-contact">{"".join(rows)}</dl>
            <ul class="dir-town-officers">{offl}</ul>
          </li>""")
    main = f"""    <main id="main">
      <div class="wrap back-wrap">
        <p class="back-row"><a class="back-btn" href="index.html">← Back to Directory</a></p>
      </div>
      <section class="page-hero">
        <div class="wrap">
          <h1>Directory: Cities and towns</h1>
          <p class="officials-asof">As of {AS_OF_TXT}</p>
        </div>
      </section>
      <section class="page-body">
        <div class="wrap">
          <p class="intro">Wyoming&rsquo;s {len(T)} incorporated cities and towns, A to Z, with the town or city hall contact and the officers who hold office when the new terms begin. Contacts are from the <a href="{esc(town_contacts()["source_url"])}">Wyoming Association of Municipalities directory</a> <span class="ext">(leaves WyoVote)</span>. Officers come from official county and town results and rosters; a seat with no official source is shown as not yet confirmed rather than guessed. Town offices are nonpartisan.</p>
          <nav class="dir-letters dir-towns-nav" aria-label="Cities and towns">{nav}</nav>
          <ul class="dir-cards">
{chr(10).join(blocks)}
          </ul>
        </div>
      </section>
    </main>"""
    return shell(1, "Directory: Cities and towns — WyoVote", "Wyoming cities and towns with town or city hall contacts and current town officers.", main), len(T), n_off


def card(e, depth):
    r = "../" * depth
    nm = f'<a href="{r}{esc(e["href"])}">{esc(e["name"])}</a>' if e["href"] else esc(e["name"])
    p = f' ({e["party"]})' if e["party"] else ""
    rows = []
    for label, val, kind in e["lines"]:
        if not val:
            rows.append(f"<dt>{label}</dt><dd>Will be posted.</dd>")
        elif kind == "mail":
            rows.append(f'<dt>{label}</dt><dd><a href="mailto:{esc(val)}">{esc(val)}</a></dd>')
        elif kind == "url":
            rows.append(f'<dt>{label}</dt><dd><a href="{esc(val)}">{esc(val.replace("https://", "").replace("www.", "").rstrip("/"))}</a> <span class="ext">(leaves WyoVote)</span></dd>')
        elif kind == "tel":
            rows.append(f'<dt>{label}</dt><dd><a href="tel:+1{re.sub(r"[^0-9]", "", val)}">{esc(val)}</a></dd>')
        else:
            rows.append(f"<dt>{label}</dt><dd>{esc(val)}</dd>")
    return f"""            <li class="dir-card">
              <h3 class="dir-name">{nm}{p}</h3>
              <p class="dir-office">{esc(e["office"])}</p>
              <p class="dir-where">{esc(e["where"])}</p>
              <dl class="dir-contact">{"".join(rows)}</dl>
              <p class="dir-note">{e["note"]}</p>
            </li>"""


def letter_nav(have, depth, current=None):
    out = []
    for L in LETTERS:
        if L == current:
            out.append(f'<span class="dir-letter dir-current" aria-current="page">{L}</span>')
        elif L in have:
            out.append(f'<a class="dir-letter" href="{L.lower()}.html">{L}</a>')
        else:
            out.append(f'<span class="dir-letter dir-empty">{L}</span>')
    return '<nav class="dir-letters" aria-label="Directory letters">' + " ".join(out) + "</nav>"


def directory(entries):
    by = {}
    for e in entries:
        by.setdefault(last_name_key(e["name"])[0][0].upper(), []).append(e)
    have = set(by)
    intro = (f'<p class="intro">Current Wyoming statewide officers, legislators, county officers, and city and town officers, A to Z by last name. Official office contacts only; '
             f'personal phones and home addresses are not listed. Where an official contact is not posted yet, the card says it will be posted. City and town officers are included, and every city and town is on the <a href="towns.html">Cities and towns</a> page.</p>')
    pages = {}
    for L in LETTERS:
        if L not in have:
            continue
        cards = "\n".join(card(e, 1) for e in sorted(by[L], key=lambda e: last_name_key(e["name"])))
        main = f"""    <main id="main">
      <div class="wrap back-wrap">
        <p class="back-row"><a class="back-btn" href="../officials.html">← Back to Officials</a></p>
      </div>
      <section class="page-hero">
        <div class="wrap">
          <h1>Directory: {L}</h1>
          <p class="officials-asof">As of {AS_OF_TXT}</p>
        </div>
      </section>
      <section class="page-body">
        <div class="wrap">
          {letter_nav(have, 1, L)}
          <p class="dir-count">{len(by[L])} office holders under {L}. <a href="index.html">Directory home</a>. <a href="towns.html">Cities and towns</a>.</p>
          <ul class="dir-cards">
{cards}
          </ul>
          {letter_nav(have, 1, L)}
        </div>
      </section>
    </main>"""
        pages[f"directory/{L.lower()}.html"] = shell(1, f"Directory: {L} — WyoVote", f"Wyoming office holders whose last names begin with {L}, with official office contacts.", main)
    counts = " ".join(f"{L} {len(by[L])}" for L in LETTERS if L in have)
    main = f"""    <main id="main">
      <div class="wrap back-wrap">
        <p class="back-row"><a class="back-btn" href="../officials.html">← Back to Officials</a></p>
      </div>
      <section class="page-hero">
        <div class="wrap">
          <h1>Directory</h1>
          <p class="officials-asof">As of {AS_OF_TXT}</p>
        </div>
      </section>
      <section class="page-body">
        <div class="wrap">
          {intro}
          {letter_nav(have, 1)}
          <p class="dir-count">{len(entries)} office holders: 5 statewide officers, {sum(1 for e in entries if e["office"].startswith("State Senator") or e["office"].startswith("State Representative"))} legislators, and {sum(1 for e in entries if e["where"].endswith(" County") and not e["office"].startswith("State ") and not e.get("town"))} county officers, and {sum(1 for e in entries if e.get("town"))} city and town officers. <a href="towns.html">Cities and towns, with town hall contacts</a>.</p>
        </div>
      </section>
    </main>"""
    pages["directory/index.html"] = shell(1, "Directory — WyoVote", "Directory of current Wyoming office holders with official office contacts, A to Z.", main)
    return pages, by


# ---------------------------------------------------------------- main
def main():
    check_statewide()
    members, r26, outgoing = build_roster()
    assert len(members) == 93 and sum(m["chamber"] == "H" for m in members) == 62
    idx = R.rank_index_with_base(base, [v["slug"] for v in r26.values()])
    L = leadership()
    report = {"members": {}, "counts": {}}
    for m in members:
        ranks = earlier_ranks(m, idx)
        m["ranks"] = ranks
        write(f"officials/{m['slug']}.html", profile_page(m, L, ranks))
        write(f"officials/{m['slug']}-deep.html", deep_page(m, L, ranks))
    n_arch = archive_2026(r26, members)
    # outgoing members' current pages are replaced by the archive copies
    for slug in outgoing:
        for suf in ("", "-deep"):
            p = ROOT / f"officials/{slug}{suf}.html"
            if p.exists():
                p.unlink()
    update_archive_list()
    n_latest = fix_archive_latest_links({m["slug"] for m in members})
    n_rew = rewrite_outgoing_links(outgoing)
    n_red = redirects(outgoing)
    contacts = json.loads((HERE / "sources/contacts.json").read_text())
    counties = [county_2027(p) for p in sorted((ROOT / "data/county_officials").glob("*.json"))]
    for c in counties:
        write(f"officials/counties/{c['slug']}.html", county_page(c, contacts))
    write("officials.html", hub(members, L, counties))
    entries = directory_entries(members, counties, contacts)
    pages, by = directory(entries)
    pages["directory/towns.html"], n_towns, n_town_entries = towns_page(counties)
    for rel, text in pages.items():
        write(rel, text)
    kinds = {}
    for m in members:
        kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
    cofs = sum(len(o["holders"]) for c in counties for o in (c["groups"].get("county") or {"offices": []})["offices"])
    towns = sum(len(o["holders"]) for c in counties for o in (c["groups"].get("municipal") or {"offices": []})["offices"])
    blanks = [(c["county"], g, o["office"]) for c in counties for g in ("county", "municipal") for o in (c["groups"].get(g) or {"offices": []})["offices"] if not o["holders"]]
    summary = dict(as_of=AS_OF.isoformat(), members=len(members), kinds=kinds, outgoing=outgoing, archive_pages=n_arch,
                   archive_latest_links_fixed=n_latest, files_with_rewritten_links=n_rew, redirect_rules=n_red,
                   county_pages=len(counties), county_officers=cofs, town_officers=towns, blank_seats=blanks,
                   directory_pages=len(pages), directory_entries=len(entries), directory_towns=n_towns, directory_town_officers=sum(1 for e in entries if e.get("town")), directory_letters={k: len(v) for k, v in sorted(by.items())},
                   earlier_ranks_new=[(m["name"], [r["year"] for r in m["ranks"]]) for m in members if m["kind"] == "new" and m["ranks"]],
                   leadership_status=L["status"],
                   roster=[{k: m[k] for k in ("district", "name", "slug", "kind", "legID")} for m in sorted(members, key=lambda m: m["district"])])
    (HERE / "build_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("roster", "blank_seats", "outgoing")}, indent=1))
    print("outgoing", len(outgoing), outgoing)
    print("blank seats", len(blanks))


if __name__ == "__main__":
    main()

# Officials changeover, January 2027 (branch officials-2027) — working notes

Published on Michael's OK t889u (Dec 1, 2026): leadership/committees preliminary, redirect order fix, towns in the Directory, archive labels removed.

## Rebuild
    python3 tools/officials2027/albany_general_2026.py      # Albany official general into local CSVs (idempotent)
    python3 tools/officials2027/patch_albany_local.py       # splice Albany Local page + 20 candidate pages
    python3 tools/officials2027/build_officials_2027.py     # hub, profiles, deep pages, 2026 archive, counties, Directory, _redirects
    python3 tools/publish_check.py                          # must say Result: PASS
The builder reads the 2026 pages from git BASE (c4212829…), so it is safe to re-run. The _redirects block
between "# officials-2027: outgoing 2026 members -> 2026 archive (begin)" and "# officials-2027 (end)" is replaced on each run.

## Leadership and committees (one data-file change)
Edit tools/officials2027/leadership_2027.json: set "status" to "preliminary" (shows the
"Preliminary – final after Jan 4 swearing-in" block) or "final", fill "leadership"/"committees", re-run the builder.

## Sources (as of Dec 1, 2026)
- wyoleg: api.wyoleg.gov/v1/Legislator/2027/{H,S} (93 members; 2027 leadership 0, committees 0 posted).
  Sanitized copy: sources/wyoleg_roster_2026_2027.json (official e-mail only; no home address or phone).
- Contacts: sources/contacts.json (statewide offices' official pages; county clerk offices from SOS WYCountyClerks.pdf v1.8).
- Albany official general 2026 (commissioner = second recount, clerk memo Nov 11, 2026).
- Raw downloads kept outside the repo: /workspace/wyovote-officials-2027-src/.

## Rules applied
Official office contacts only; rating spot text is fixed (NOTE_NO_RATING); earlier ranks = rank + band labels only, no
coefficients; blank rather than guess; timeless standing text; dark text on light backgrounds; MTR Research authorship.

## Dec 1, 2026 additions (t889u)
- Leadership and committees: status "preliminary" from the wyoleg.gov news release of Nov 18, 2026 (caucus selections Nov 14).
  Leadership is confirmed and members sworn in Jan 12, 2027 per that release, so the label reads "final after the Jan 12, 2027 swearing-in".
  Parse helper and the PDF: /workspace/wyovote-officials-2027-src/leadership/.
- Directory: city and town officers added to A-Z, plus directory/towns.html (99 cities and towns, town hall contacts from
  sources/town_contacts_wam_2026.json = WAM Directory 2026, parsed by /workspace/wyovote-officials-2027-src/parse_wam.py).
- Hub note (visible + HTML comment) about the changeover and the 2026 Officials Archive; _redirects comment.
- tools/gen.py and 1,000 archive pages (2015-2025): "Preview page, built ..." label removed.

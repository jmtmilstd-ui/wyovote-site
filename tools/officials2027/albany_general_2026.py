#!/usr/bin/env python3
"""Add Albany County's official 2026 general county-office results to tools/local-data/2026.

Source: Albany County Clerk official 2026 general election summary with certification
(canvass Nov 6, 2026) and the official second commissioner recount (clerk memo Nov 11, 2026).
Read from the scanned official PDFs (OCR, then each figure checked on the page image and
against Total Votes Cast and Contest Totals). Idempotent.
"""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "tools/local-data/2026"
GEN = "https://www.albanycountywy.gov/DocumentCenter/View/8518/2026-General-Election-Summary-Official-Results-with-Certification"
REC = "https://www.albanycountywy.gov/DocumentCenter/View/8519/Commissioner-Recount-Official-Results---2026-General-Election"
RET = "2026-12-01"
# office_normalized: (general office label, vote_for, {ballot name: votes}, write-ins, overvotes, undervotes, contest totals, source)
G = {
 "County Commissioner": ("COUNTY COMMISSIONER", 2, {"PETE GOSAR": 6885, "TERRI JONES": 5415, "MERAV BEN DAVID": 5388, "CHRIS CLEVEN": 4979}, 66, 146, 3937, 26816, REC),
 "County Clerk": ("COUNTY CLERK", 1, {"KAYLA WHITE": 8599, "R. MARK ARMSTRONG": 4247}, 20, 7, 535, 13408, GEN),
 "County Treasurer": ("COUNTY TREASURER", 1, {"TRACY FLETCHER": 8067, "MERISSA MARTINEZ": 4659}, 24, 3, 655, 13408, GEN),
 "County Assessor": ("COUNTY ASSESSOR", 1, {"CHELSIE MATHEWS": 9395}, 268, 3, 3742, 13408, GEN),
 "Clerk of District Court": ("CLERK OF THE DISTRICT COURT", 1, {"KAYLA MARROQUIN": 6481, "DWAIN STREETER": 6005}, 22, 7, 893, 13408, GEN),
 "County Coroner": ("COUNTY CORONER", 1, {"SALLY KING": 7260, "RYAN HERSHEY": 5313}, 36, 3, 796, 13408, GEN),
 "County Attorney": ("COUNTY ATTORNEY", 1, {"EDWARD KURT BRITZIUS": 6641, "JOEL H. DEFEBAUGH": 6007}, 33, 0, 727, 13408, GEN),
 "County Sheriff": ("COUNTY SHERIFF", 1, {"AARON APPELHANS": 7429, "DARON L. WYATT": 5672}, 39, 0, 268, 13408, GEN),
}
NOTE_GEN = "Official general summary with certification (canvass Nov 6, 2026; scanned). Figures read by OCR and checked on the page image; named + write-ins = Total Votes Cast; Total Votes Cast + over + under = Contest Totals."
NOTE_REC = "Official result is the Nov 9-10, 2026 second recount (clerk memorandum Nov 11, 2026, W.S. 22-16-112(b)); supersedes the Nov 4 recount. The certified general summary does not list this contest."

def main():
    p = D / "county_offices_2026.csv"
    rows = list(csv.DictReader(p.open()))
    fields = list(rows[0].keys())
    rows = [r for r in rows if not (r["county"] == "Albany" and r["office"] in {g[0] for g in G.values()} and r["candidate_ballot_name"] == "Write-In Totals" and not r["party"])]
    for r in rows:
        if r["county"] != "Albany" or r["office_normalized"] not in G:
            continue
        lab, vf, votes, wi, ov, un, ct, src = G[r["office_normalized"]]
        cast = sum(votes.values()) + wi
        assert cast + ov + un == ct, r["office_normalized"]
        name = r["candidate_ballot_name"]
        r.update(general_status="official", source_general_results_url=src, retrieved_date=RET,
                 writein_total_general=str(wi), votes_named_plus_writeins_general=str(cast),
                 pdf_total_votes_cast_general=str(cast), check_ok_general="Y")
        if name in votes and r["primary_result"] == "nominated":
            v = votes[name]
            ranked = sorted(votes, key=votes.get, reverse=True)
            won = ranked.index(name) < vf
            r.update(office=lab, general_votes=str(v), general_vote_pct=f"{100*v/cast:.2f}%",
                     general_result="elected" if won else "defeated", winner="Y" if won else "")
        elif name == "Write-In Totals":
            r.update(general_result="n/a")
        else:
            r.update(general_result="not_on_ballot")
    for norm, (lab, vf, votes, wi, ov, un, ct, src) in G.items():
        cast = sum(votes.values()) + wi
        base = next(r for r in rows if r["county"] == "Albany" and r["office_normalized"] == norm)
        w = {k: "" for k in fields}
        w.update(cycle="2026", county="Albany", office=lab, office_normalized=norm, seat_or_term=base["seat_or_term"],
                 vote_for=str(vf), candidate_ballot_name="Write-In Totals", primary_result="n/a", primary_status="official",
                 general_votes=str(wi), general_result="n/a", general_status="official", writein_total_general=str(wi),
                 source_primary_results_url=base["source_primary_results_url"], source_general_results_url=src,
                 retrieved_date=RET, votes_named_plus_writeins_general=str(cast), pdf_total_votes_cast_general=str(cast), check_ok_general="Y")
        last = max(i for i, r in enumerate(rows) if r["county"] == "Albany")
        rows.insert(last + 1, w)
    with p.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n"); wr.writeheader(); wr.writerows(rows)

    p = D / "races_2026.csv"
    rr = list(csv.DictReader(p.open()))
    rf = list(rr[0].keys())
    rr = [r for r in rr if not (r["county"] == "Albany" and r["election"] == "general")]
    for norm, (lab, vf, votes, wi, ov, un, ct, src) in G.items():
        named = sum(votes.values())
        base = next(r for r in rr if r["county"] == "Albany" and r["office_normalized"] == norm)
        w = {k: "" for k in rf}
        w.update(cycle="2026", county="Albany", office=lab, office_normalized=norm, seat_or_term=base["seat_or_term"], vote_for=str(vf),
                 election="general", status="official", writein_total=str(wi), named_votes_sum=str(named),
                 votes_named_plus_writeins=str(named + wi), pdf_total_votes_cast=str(named + wi), overvotes=str(ov),
                 undervotes=str(un), contest_totals=str(ct), check_ok="Y", source_url=src, retrieved_date=RET,
                 notes=NOTE_REC if src == REC else NOTE_GEN)
        last = max(i for i, r in enumerate(rr) if r["county"] == "Albany")
        rr.insert(last + 1, w)
    with p.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=rf, lineterminator="\r\n"); wr.writeheader(); wr.writerows(rr)

    p = D / "status/albany.json"
    s = json.loads(p.read_text())
    n = sum(1 for r in csv.DictReader((D / "county_offices_2026.csv").open()) if r["county"] == "Albany")
    s.update(status="complete", retrieved_date=RET, general_status="official", races_general=len(G), rows=n,
             checks_ok=16 + len(G), issues=[],
             notes="Official 2026 primary keyed from the scanned official summary after 300-dpi visual verification. Official 2026 general (summary with certification, canvass Nov 6, 2026) and the official second commissioner recount (clerk memorandum Nov 11, 2026) keyed Dec 1, 2026 from the scanned official PDFs; every contest reconciles.")
    s["sources"].update(results_page="https://www.albanycountywy.gov/176/Results-of-Election", general=GEN, commissioner_recount=REC, general_status="official", notes=s["notes"])
    p.write_text(json.dumps(s, indent=2) + "\n")

if __name__ == "__main__":
    main()

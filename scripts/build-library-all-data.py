#!/usr/bin/env python3
"""Build the ALL-BOOKS library union snapshot (library-nav-ia decision 2026-11-29).
Union of book/work entries across KBs, alphabetical by author surname.
Sources (repo snapshots): skyfi-vN.json BOOKS, refs-v1.json REFS, archrep-v1.json when present.
Philosophy thinker pages are not books and stay out of the union.
Usage: python3 scripts/build-library-all-data.py [out.json]"""
import os, re, json, glob, sys

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = f"{PROJ}/public/assets/data"
OUT = sys.argv[1] if len(sys.argv) > 1 else f"{DATA}/library-all-v1.json"

def _latest(paths):
    import re as _re
    def n(f):
        m = _re.search(r"-v(\d+)\.json$", f)
        return int(m.group(1)) if m else 0
    return sorted(paths, key=n)[-1] if paths else None

def surname(a):
    a = (a or "").strip()
    if not a: return "zzz"
    parts = a.split(",")
    if len(parts) >= 2: return parts[0].strip().lower()
    return a.split()[-1].lower()

entries = []

# design-research kept-keys decide where a refs entry deep-links
dr_keys=set()
try:
    drs = _latest(glob.glob(f"{DATA}/design-research-v*.json"))
    dr = json.load(open(drs)) if drs else {}
    de=dr.get("ENTRIES") or dr.get("entries") or dr.get("DESIGN_RESEARCH") or []
    dr_keys={e.get("key") for e in de if e.get("source")=="refs"}
except FileNotFoundError:
    pass

# --- skyfi books ---
sky = _latest(glob.glob(f"{DATA}/skyfi-v*.json"))
for b in json.load(open(sky)).get("BOOKS", []):
    entries.append({
        "author": b.get("author", ""), "title": b.get("title", ""),
        "year": str(b.get("year", "")), "section": "scifi",
        "href": b.get("href") or f"/books/{b['key']}/",
    })

# --- refs (zotero exports) ---
try:
    refs = json.load(open(f"{DATA}/refs-v1.json")).get("REFS", [])
    for r in refs:
        if str(r.get("type", "")).lower() not in ("", "book", "editedbook", "section"):
            # keep book-ish records only; auto rule, extend as schema known
            pass
        au = r.get("author") or r.get("authors") or ""
        if isinstance(au, list): au = ", ".join(au)
        k=r.get('key', r.get('id', ''))
        entries.append({
            "author": au, "title": r.get("title", ""),
            "year": str(r.get("year") or r.get("date", ""))[:4],
            "section": "refs",
            "href": f"/design-research/?open={k}" if k in dr_keys else f"/refs/?open={k}",
        })
except FileNotFoundError:
    print("warn: refs-v1.json missing, skipped")

# --- arch rep (built by build-archrep-data.py) ---
try:
    ars = _latest(glob.glob(f"{DATA}/archrep-v*.json"))
    ar = json.load(open(ars)) if ars else {}
    for a in (ar.get("ARCHREP") or ar.get("entries", [])):
        au = a.get("authors") or ""
        if isinstance(au, list): au = "; ".join(au)
        entries.append({
            "author": au, "title": a.get("title", ""),
            "year": str(a.get("year", "")), "section": "archrep",
            "href": f"/architecture-representation/?open={a.get('key', '')}",
        })
except FileNotFoundError:
    print("warn: archrep-v1.json missing, skipped")

entries.sort(key=lambda e: (surname(e["author"]), (e["title"] or "").lower()))
seen=set(); ded=[]
for e in entries:
    k=(e["section"], e["author"].lower(), e["title"].lower())
    if k in seen: continue
    seen.add(k); ded.append(e)
entries=ded
out = {"generated": __import__("datetime").date.today().isoformat(), "count": len(entries), "entries": entries}
json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
print(f"wrote {OUT}: {len(entries)} entries ({sum(1 for e in entries if e['section']=='scifi')} scifi / "
      f"{sum(1 for e in entries if e['section']=='refs')} refs / {sum(1 for e in entries if e['section']=='archrep')} archrep)")

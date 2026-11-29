#!/usr/bin/env python3
"""Build design-research-vN.json: auto-filtered Design Research route data.

Sources (vault is truth):
  1. public/assets/data/refs-v1.json  — DRA seminar refs corpus (build-refs-data.py output)
  2. /root/obsidian-vault/knowledge/dra-lab/design-methodology-kb/**.md — ALL pages included unconditionally.

Filter: keep refs whose subject (title + tags) matches the EDITABLE rules below;
weak hits in note/abstract text are kept but flagged `borderline` for human review.

Usage:  python3 scripts/build-design-research-data.py [out.json]   (default /tmp/design-research-v1.json)
The run prints pass/fail counts and a borderline list (kept + near-miss dropped).
"""
import os, re, sys, json, glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kbcommon import clean_md, split_bib, md_html, key_of

HERE = os.path.dirname(os.path.abspath(__file__))
REFS_JSON = os.path.join(HERE, "..", "public", "assets", "data", "refs-v1.json")
KB_DIR = "/root/obsidian-vault/knowledge/dra-lab/design-methodology-kb"
DEFAULT_OUT = "/tmp/design-research-v1.json"

# ============================================================================
# EDITABLE FILTER RULES — regexes, case-insensitive, one line per rule.
# ----------------------------------------------------------------------------
# TITLE_TAG_RULES: matched against entry TITLE + subject TAGS. A hit keeps the
# entry. Third field = borderline? (True when the subject is adjacent to, not
# squarely inside, design-research/pedagogy — shown with a flag on the page.)
TITLE_TAG_RULES = [
    (r"method",              "method/methodology",   False),
    (r"research",            "research",             False),
    (r"pedagog",             "pedagogy",             False),
    (r"teach",               "teaching",             True),   # teaching may be non-design
    (r"educat",              "education",            True),   # education may be non-design
    (r"technique",           "technique",            True),   # fabrication technique != research method
    (r"heuristic",           "heuristics",           False),
    (r"studio",              "studio",               True),   # "studio" appears in many titles
    (r"critique",            "critique",             False),
    (r"drawing",             "drawing",              True),   # drawing instruction, but also drawing-as-artifact
    (r"instruction",         "instruction",          False),
    (r"representation",      "representation",       True),   # representation method vs. mere depiction
    (r"design thesis",       "design thesis",        False),
    (r"epistemic|epistemolog", "epistemology of design", True),
    (r"reflective|speculative|transdisciplin", "design theory/method (recovered 2026-11-29)", True),
]

# NOTE_WEAK_RULES: matched against note/abstract + bib text only. A hit keeps
# the entry but always flags it borderline (weaker evidence).
NOTE_WEAK_RULES = [
    r"design research",
    r"design education",
    r"research method",
]

# EXCLUDE_TITLE_RULES: checked FIRST; structural/index pages and known traps.
EXCLUDE_TITLE_RULES = [
    r"^references\b.*bibliography",   # the Zotero bibliography MOC page
]

# NEAR_MISS_DROP_RULES: report-only. Dropped entries whose title matches one of
# these are listed as "could be wrong calls" so a human can adjust rules above.
NEAR_MISS_DROP_RULES = [
    r"speculative", r"reflective", r"transdisciplin", r"framework",
    r"practice", r"morphogenesis", r"paradigm",
]
# ============================================================================

def strip_html(s):
    return re.sub(r"<[^>]+>", " ", s or "")

def parse_fm_yaml(text):
    """Minimal YAML frontmatter (pyyaml optional; falls back to title/tags scan)."""
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}, text
    raw, body = m.group(1), re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
    try:
        import yaml
        fm = yaml.safe_load(raw) or {}
        if not isinstance(fm, dict):
            fm = {}
    except Exception:
        fm = {}
        t = re.search(r"^title:\s*(.+)$", raw, re.M)
        if t:
            fm["title"] = t.group(1).strip().strip("'\"")
    return fm, body

def filter_ref(r):
    """Return (keep, borderline, reasons) for one refs-corpus entry."""
    title = r.get("title", "")
    if any(re.search(p, title, re.I) for p in EXCLUDE_TITLE_RULES):
        return False, False, ["excluded: structural page"]
    hay_t = (title + " " + " ".join(r.get("tags", []))).lower()
    reasons, borderline = [], False
    for pat, label, bl in TITLE_TAG_RULES:
        if re.search(pat, hay_t):
            reasons.append(f"title/tags:{label}")
            borderline = borderline or bl
    if not reasons:
        hay_n = strip_html((r.get("note_html") or "") + " " + (r.get("bib") or "")).lower()
        for pat in NOTE_WEAK_RULES:
            if re.search(pat, hay_n):
                reasons.append(f"note:{pat}")
                borderline = True
    return bool(reasons), borderline, reasons

def build(refs_data):
    entries, dropped_near = [], []
    kept = dropped = 0
    for r in refs_data.get("REFS", []):
        keep, bl, reasons = filter_ref(r)
        if keep:
            kept += 1
            e = dict(r)
            e["source"] = "refs"
            e["body_html"] = ""          # refs corpus carries note_html/bib only
            e["borderline"] = bl
            e["match"] = reasons
            entries.append(e)
        else:
            dropped += 1
            if any(re.search(p, r.get("title", ""), re.I) for p in NEAR_MISS_DROP_RULES):
                dropped_near.append(r.get("title", ""))

    kb_pages = 0
    for f in sorted(glob.glob(os.path.join(KB_DIR, "**", "*.md"), recursive=True)):
        text = open(f, encoding="utf-8", errors="ignore").read()
        fm, body = parse_fm_yaml(text)
        name = os.path.splitext(os.path.basename(f))[0]
        title = fm.get("title") or re.sub(r"^\d+[-\s]*", "", name)
        body = clean_md(body)
        body, bib_html = split_bib(body)
        tags = fm.get("tags") or []
        key = key_of(name)
        if any(e["key"] == key for e in entries):
            key = "kb-" + key
        entries.append({
            "key": key,
            "title": title,
            "authors": [],
            "year": str(fm.get("created", ""))[:4],
            "type": str(fm.get("node_type") or "methodology"),
            "venue": "DRA Lab design-methodology-kb",
            "tags": [str(t) for t in tags],
            "status": "",
            "verified": "",
            "verified_via": "",
            "provenance": f"vault {os.path.relpath(f, KB_DIR)}",
            "links": [],
            "note_html": "",
            "bib": bib_html,
            "source": "methodology-kb",
            "body_html": md_html(body.strip()),
            "borderline": False,
            "match": ["rule: include ALL design-methodology-kb pages"],
        })
        kb_pages += 1

    # methodology-kb first (alphabetical), then refs newest-first like the /refs/ corpus
    kb = sorted([e for e in entries if e["source"] == "methodology-kb"], key=lambda e: e["title"].lower())
    rf = [e for e in entries if e["source"] == "refs"]
    rf.sort(key=lambda r: (-(int(r["year"]) if re.match(r"^\d{4}", r["year"]) else 0), r["title"].lower()))
    entries = kb + rf

    stats = {
        "refs_total": kept + dropped,
        "refs_kept": kept,
        "refs_dropped": dropped,
        "methodology_kb_pages": kb_pages,
        "borderline_kept": sum(1 for e in entries if e["borderline"]),
    }
    return entries, stats, dropped_near

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    refs_data = json.load(open(REFS_JSON, encoding="utf-8"))
    entries, stats, dropped_near = build(refs_data)

    n = 1
    while os.path.exists(out.replace("-v1.", f"-v{n}.")) and n < 20:
        p = out.replace("-v1.", f"-v{n}.")
        try:
            if json.load(open(p)).get("ENTRIES") == entries:
                print(f"unchanged: {p}")
                return p
        except Exception:
            pass
        n += 1
    out = out.replace("-v1.", f"-v{n}.") if n > 1 else out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump({"ENTRIES": entries, "STATS": stats}, open(out, "w"), ensure_ascii=False)

    print(f"wrote: {out}")
    print(f"PASS/FAIL: refs kept {stats['refs_kept']} / {stats['refs_total']} "
          f"(dropped {stats['refs_dropped']}); methodology-kb pages: {stats['methodology_kb_pages']} "
          f"(all included); total entries: {len(entries)}; borderline kept: {stats['borderline_kept']}")
    print("BORDERLINE KEPT (verify by eye):")
    for e in entries:
        if e["borderline"]:
            print(f"  + {e['title'][:70]}  <- {', '.join(e['match'])}")
    print("BORDERLINE DROPPED (near-miss, could be wrong calls):")
    for t in dropped_near[:10]:
        print(f"  - {t[:80]}")
    return out

if __name__ == "__main__":
    main()

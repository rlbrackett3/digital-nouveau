#!/usr/bin/env python3
"""Build public/assets/data/research-vN.json from vault knowledge/dra-lab/arch-rep-kb (reference reading notes)."""
import os, re, json, glob, yaml, sys
sys.path.insert(0, os.path.dirname(__file__))
from kbcommon import md_html, lines_of, key_of, clean_md, split_bib, plain

SRC = "/root/obsidian-vault/knowledge/dra-lab/arch-rep-kb"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "assets", "data")
TIERS = {"01-Foundations": "foundations", "02-Adjacent": "adjacent", "03-Contemporary": "contemporary"}
BODY_CAP = 9000

def parse(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    try: fm = yaml.safe_load(m.group(1)) if m else {}
    except Exception: fm = {}
    if not isinstance(fm, dict): fm = {}
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()
    return fm, body

def clip(body):
    if len(body) <= BODY_CAP: return body
    cut = body.rfind("\n\n", 0, BODY_CAP)
    return body[:cut if cut > 2000 else BODY_CAP] + "\n\n… [note clipped — full text in vault]"

def as_list(v):
    if isinstance(v, list): return [str(x) for x in v]
    if isinstance(v, str) and v.strip(): return [v.strip().strip('"\'')]
    return []

def note(path, tier):
    fm, body = parse(path)
    body = clean_md(body)
    body, bib_html = split_bib(body)   # extract BEFORE clipping so bibliographies always survive
    im = fm.get("implicit") or {}
    if not isinstance(im, dict): im = {}
    contribs = lines_of(im.get("contributions"))
    status = str(fm.get("status", "")) or ("verified" if fm.get("verified") else "")
    venue = next((str(fm[k]) for k in ("venue", "journal", "publisher") if fm.get(k)), "")
    return {
        "key": key_of(os.path.basename(path)[:-3]),
        "title": str(fm.get("title") or key_of(os.path.basename(path)[:-3]).replace("-", " ")),
        "authors": as_list(fm.get("authors")),
        "year": str(fm.get("year") or ""),
        "type": str(fm.get("type") or ""),
        "venue": venue,
        "doi": str(fm.get("doi") or ""),
        "status": status,
        "tier": tier,
        "tags": [t for t in as_list(fm.get("tags")) if "/" not in t][:8],
        "thesis": plain(im.get("core_thesis")),
        "problem": plain(im.get("problem_definition")),
        "contribs": contribs,
        "bib": bib_html,
        "body_html": md_html(clip(body)),
    }

def build():
    notes, used = [], {}
    for folder, tier in TIERS.items():
        for f in sorted(glob.glob(os.path.join(SRC, folder, "*.md"))):
            n = note(f, tier)
            k0, i = n["key"], 2
            while n["key"] in used:
                n["key"] = f"{k0}-{tier[:4]}{'' if i==2 else i}"; i += 1
            used[n["key"]] = 1
            notes.append(n)
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"research-v{n}.json")):
        p = os.path.join(OUT_DIR, f"research-v{n}.json")
        if json.load(open(p)).get("RESEARCH") == notes:
            print(f"unchanged: {p}"); return
        n += 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"research-v{n}.json")
    json.dump({"RESEARCH": notes}, open(out, "w"), ensure_ascii=False)
    size = os.path.getsize(out) // 1024
    print(f"wrote: {out} | notes={len(notes)} verified={sum(1 for x in notes if x['status']=='verified')} size={size}KB")

if __name__ == "__main__":
    build()

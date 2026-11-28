#!/usr/bin/env python3
"""Build public/assets/data/philosophy-vN.json from vault knowledge/dra-lab/arch-philosophy-kb."""
import os, re, json, glob, yaml, sys
sys.path.insert(0, os.path.dirname(__file__))
from kbcommon import md_html, lines_of, esc, inline, clean_md, split_bib, plain

SRC = "/root/obsidian-vault/knowledge/dra-lab/arch-philosophy-kb"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "assets", "data")

def parse(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    fm = yaml.safe_load(m.group(1)) if m else {}
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()
    return fm or {}, body

def slug(s):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))

def key_of(path):
    return slug(re.sub(r"^\d+[-\s]*", "", os.path.basename(path)[:-3]))

def person(path, group):
    fm, body = parse(path)
    im = fm.get("implicit") or {}
    rels = []
    for r in (fm.get("relationships") or []):
        if not isinstance(r, dict) or r.get("direction") != "outgoing": continue
        tgt = key_of(r.get("target", ""))
        if tgt:
            rels.append({"to": tgt, "type": r.get("type", ""), "strength": float(r.get("strength") or 0),
                         "evidence": re.sub(r"\s+", " ", str(r.get("evidence", "")))[:300]})
    title = fm.get("title") or re.sub(r"^\d+[-\s]*", "", os.path.basename(path)[:-3]).replace("-", " ")
    return {"key": key_of(path), "name": title, "group": group,
            "thesis": plain(im.get("core_thesis")),
            "problem": plain(im.get("problem_definition")),
            "motivation": plain(im.get("motivation")),
            "contributions": lines_of(im.get("contributions")),
            "limitations": lines_of(im.get("limitations")),
            "futures": lines_of(im.get("future_directions")),
            "rels": rels}

def doc(path, section):
    fm, body = parse(path)
    body = clean_md(body)
    body, bib_html = split_bib(body)
    return {"key": key_of(path), "title": re.sub(r"^\d+[-\s]*", "", os.path.basename(path)[:-3]).replace("-", " "),
            "section": section, "html": md_html(body), "bib": bib_html}

def build():
    data = {"PEOPLE": [], "DOCS": []}
    for sub, grp in (("01-Seed-Thinkers", "seed"), ("02-Outsiders", "outsider")):
        for f in sorted(glob.glob(os.path.join(SRC, sub, "*.md"))):
            data["PEOPLE"].append(person(f, grp))
    for sub, sec in (("03-Themes", "themes"), ("04-Connections", "connections"), ("05-Synthesis", "synthesis")):
        for f in sorted(glob.glob(os.path.join(SRC, sub, "*.md"))):
            data["DOCS"].append(doc(f, sec))
    keys = {p["key"] for p in data["PEOPLE"]}
    dangling = [(p["key"], r["to"]) for p in data["PEOPLE"] for r in p["rels"] if r["to"] not in keys]
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"philosophy-v{n}.json")):
        p = os.path.join(OUT_DIR, f"philosophy-v{n}.json")
        if json.load(open(p)) == data:
            print(f"unchanged: {p}"); return
        n += 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"philosophy-v{n}.json")
    json.dump(data, open(out, "w"), ensure_ascii=False)
    print(f"wrote: {out} | people={len(data['PEOPLE'])} docs={len(data['DOCS'])} rels={sum(len(p['rels']) for p in data['PEOPLE'])}")
    if dangling: print("dangling rels (kept):", dangling)

if __name__ == "__main__":
    build()

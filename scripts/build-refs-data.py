#!/usr/bin/env python3
"""Build public/assets/data/refs-vN.json from vault knowledge/refs/*.md (Zotero-derived references KB)."""
import os, re, json, glob, sys
sys.path.insert(0, os.path.dirname(__file__))
from kbcommon import clean_md, split_bib, md_html

SRC = "/root/obsidian-vault/knowledge/refs"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "assets", "data")

def parse_fm(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m: return {}, text
    fm, raw = {}, m.group(1)
    key = None
    for line in raw.split("\n"):
        if re.match(r"^[a-zA-Z_]+:", line):
            key, val = line.split(":", 1)
            key = key.strip(); val = val.strip()
            if not val:
                fm[key] = []
            elif val.startswith("["):
                try: fm[key] = json.loads(val)
                except Exception: fm[key] = [v.strip(' "\'') for v in val.strip("[]").split(",") if v.strip()]
            else:
                fm[key] = val.strip('"\'')
        elif key and line.strip().startswith("- "):
            if not isinstance(fm.get(key), list): fm[key] = []
            fm[key].append(line.strip()[2:].strip('"\' '))
    return fm, re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)

def slug(s):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))

def build():
    refs = []
    for f in sorted(glob.glob(os.path.join(SRC, "*.md"))):
        name = os.path.basename(f)
        if "index" in name.lower(): continue
        text = open(f, encoding="utf-8", errors="ignore").read()
        fm, body = parse_fm(text)
        title = fm.get("title") or name[:-3]
        tags = fm.get("tags", []) or []
        status = next((t.split("/", 1)[1] for t in tags if t.startswith("status/")), "")
        body = clean_md(body)
        body, bib_html = split_bib(body)
        refs.append({
            "key": slug(re.sub(r"^\d+\s*", "", name[:-3])),
            "title": title,
            "authors": fm.get("authors", []) if isinstance(fm.get("authors"), list) else [fm.get("authors", "")] if fm.get("authors") else [],
            "year": (fm.get("year") or "").strip(),
            "type": fm.get("type", ""),
            "venue": fm.get("venue", ""),
            "tags": [t for t in tags if not t.startswith("status/")],
            "status": status,
            "verified": fm.get("verified", "") if re.match(r"^\d{4}-\d{2}-\d{2}", str(fm.get("verified", ""))) else "",
            "verified_via": fm.get("verified_via", ""),
            "provenance": fm.get("provenance", ""),
            "links": fm.get("external_links", []) if isinstance(fm.get("external_links"), list) else ([fm["external_links"]] if fm.get("external_links") else []),
            "note_html": md_html(body.strip()[:1800]),
            "bib": bib_html,
        })
    refs.sort(key=lambda r: (-(int(r["year"]) if re.match(r"^\d{4}", r["year"]) else 0), r["title"].lower()))
    # versioned output: refs-v1.json, bump if file exists and content differs
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"refs-v{n}.json")):
        p = os.path.join(OUT_DIR, f"refs-v{n}.json")
        cur = json.load(open(p))
        if cur.get("REFS") == refs:
            print(f"unchanged: {p}"); return p
        n += 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"refs-v{n}.json")
    json.dump({"REFS": refs}, open(out, "w"), ensure_ascii=False)
    print(f"wrote: {out} | entries={len(refs)} verified={sum(1 for r in refs if r['verified'])}")
    return out

if __name__ == "__main__":
    build()

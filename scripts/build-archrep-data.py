#!/usr/bin/env python3
"""Build archrep-vN.json snapshot from vault knowledge/dra-lab/arch-rep-kb/**.md (excluding _tracking).

Usage:
  python3 scripts/build-archrep-data.py /tmp/out.json   # explicit snapshot path (worker validation)
  python3 scripts/build-archrep-data.py                 # versioned public/assets/data/archrep-vN.json (parent)
"""
import os, re, json, glob, sys
sys.path.insert(0, os.path.dirname(__file__))
from kbcommon import clean_md, split_bib, md_html, key_of

SRC = "/root/obsidian-vault/knowledge/dra-lab/arch-rep-kb"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "assets", "data")
BODY_LIMIT = 4000          # chars of cleaned markdown kept per entry body

try:
    import yaml
except ImportError:
    yaml = None


def parse_fm(text):
    """Frontmatter -> dict. Nested YAML (implicit/relationships) needs PyYAML; regex fallback for flat keys."""
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, re.sub(r"^---\n.*?\n---\n?", "", text, flags=re.S)
    body = re.sub(r"^---\n.*?\n---\n?", "", text, flags=re.S)
    if yaml:
        try:
            fm = yaml.safe_load(m.group(1))
            return (fm if isinstance(fm, dict) else {}), body
        except Exception:
            pass
    fm, raw, key = {}, m.group(1), None
    for line in raw.split("\n"):
        if re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*:", line):
            key, val = line.split(":", 1)
            key = key.strip(); val = val.strip()
            if not val:
                fm[key] = []
            elif val.startswith("["):
                try: fm[key] = json.loads(val)
                except Exception: fm[key] = [v.strip(' "\'') for v in val.strip("[]").split(",") if v.strip()]
            else:
                fm[key] = val.strip('"\'')
        elif key and line.strip().startswith("- ") and not line.startswith(" "):
            if not isinstance(fm.get(key), list): fm[key] = []
            fm[key].append(line.strip()[2:].strip('"\' '))
    return fm, body


def as_list(v):
    """authors may be list, single string, or ';'-joined string."""
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    s = str(v or "").strip()
    return [p.strip() for p in s.split(";") if p.strip()] if s else []


def build(out_path=None):
    entries, seen = [], {}
    files = [f for f in glob.glob(os.path.join(SRC, "**", "*.md"), recursive=True)
             if "_tracking" not in f]
    for f in sorted(files):
        name = os.path.basename(f)[:-3]
        rel = os.path.relpath(f, SRC)
        section = (rel.split(os.sep)[0] if os.sep in rel else "") or "General"
        text = open(f, encoding="utf-8", errors="ignore").read()
        fm, body = parse_fm(text)
        ftype = str(fm.get("type") or "").strip()
        if name.upper().startswith("README") or ftype == "navigation" or ftype.startswith("meta-reference"):
            continue
        refval = fm.get("reference")
        ref = refval if isinstance(refval, dict) else {}
        title = str(fm.get("title") or "").strip() or re.sub(r"^\d+[-\s]*", "", name)
        if title.lower().replace("-", " ") == "map of content":
            continue
        authors = as_list(fm.get("authors")) or as_list(ref.get("authors"))
        year = str(fm.get("year") or ref.get("publication_year") or "").strip()
        source_type = ftype or str(ref.get("source_type") or "").strip()

        key = key_of(name)
        if key in seen:  # same slug in two folders — disambiguate with section number prefix
            secnum = re.match(r"^(\d+)-", section)
            base = f"{secnum.group(1)}-{key}" if secnum else f"{key}-{section.lower()}"
            key, n = base, 2
            while key in seen:
                key = f"{base}-{n}"; n += 1
        seen[key] = rel

        body = clean_md(body)
        body, bib_html = split_bib(body)
        trimmed = body.strip()[:BODY_LIMIT]
        body_html = md_html(trimmed) + ("\n" + bib_html if bib_html else "")

        entries.append({
            "key": key,
            "title": title,
            "authors": authors,
            "year": year,
            "source_type": source_type,
            "section": section,
            "body_html": body_html,
        })

    # alphabetical by author where authors exist; remainder under title
    def sort_key(e):
        a = e["authors"][0].lower() if e["authors"] else ""
        return (0 if a else 1, a, e["title"].lower())
    entries.sort(key=sort_key)

    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        json.dump({"ARCHREP": entries}, open(out_path, "w"), ensure_ascii=False)
        print(f"wrote: {out_path} | entries={len(entries)}")
        return out_path

    # versioned snapshot, refs-builder pattern: bump only if content differs
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"archrep-v{n}.json")):
        p = os.path.join(OUT_DIR, f"archrep-v{n}.json")
        cur = json.load(open(p))
        if cur.get("ARCHREP") == entries:
            print(f"unchanged: {p}"); return p
        n += 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"archrep-v{n}.json")
    json.dump({"ARCHREP": entries}, open(out, "w"), ensure_ascii=False)
    print(f"wrote: {out} | entries={len(entries)} with_authors={sum(1 for e in entries if e['authors'])}")
    return out


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else None)

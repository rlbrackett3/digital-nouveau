#!/usr/bin/env python3
"""Build computation-vN.json from vault knowledge/dra-lab/{grasshopper,design-tools}.

Per _decisions/2026-11-29-library-nav-ia.md: Computation = grasshopper KB +
design-tools. Snapshot data convention: public/assets/data/computation-vN.json;
pass an explicit output path to write elsewhere (workers validate via /tmp).
"""
import os, re, json, glob, sys, datetime
sys.path.insert(0, os.path.dirname(__file__))
from kbcommon import clean_md, split_bib, md_html

VAULT = "/root/obsidian-vault/knowledge/dra-lab"
GROUPS = [("Grasshopper", os.path.join(VAULT, "grasshopper")),
          ("Design Tools", os.path.join(VAULT, "design-tools"))]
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

def clean_tag(t):
    t = str(t).strip().strip('"\'')          # vault has ""#tag"" double-quote artifacts
    t = re.sub(r"^#+", "", t)               # "#computational-design" -> computational-design
    return t

def build(out_path=None):
    entries = []
    for group, src in GROUPS:
        for f in sorted(glob.glob(os.path.join(src, "*.md"))):
            name = os.path.basename(f)
            if "index" in name.lower(): continue
            text = open(f, encoding="utf-8", errors="ignore").read()
            fm, body = parse_fm(text)
            title = fm.get("title") or name[:-3]
            raw_tags = [clean_tag(t) for t in (fm.get("tags") or []) if clean_tag(t)]
            tags = list(dict.fromkeys(raw_tags))   # vault repeats source/evernote; keep order, dedupe
            body = clean_md(body.strip())
            body, bib_html = split_bib(body)
            entries.append({
                "key": re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", name[:-3].lower())),
                "title": title,
                "group": group,
                "tags": tags,
                # honest freshness: body mtime of the vault file is truth
                "updated": datetime.datetime.fromtimestamp(
                    os.path.getmtime(f), tz=datetime.timezone.utc
                ).strftime("%Y-%m-%d"),
                "body_html": md_html(body),
                "bib": bib_html,
            })
    entries.sort(key=lambda e: (e["group"], -int(e["updated"].replace("-", "")), e["title"].lower()))

    if out_path:
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        json.dump({"ENTRIES": entries}, open(out_path, "w"), ensure_ascii=False)
        print(f"wrote: {out_path} | entries={len(entries)}")
        return out_path

    # versioned snapshot: computation-v1.json, bump if file exists and content differs
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"computation-v{n}.json")):
        p = os.path.join(OUT_DIR, f"computation-v{n}.json")
        cur = json.load(open(p))
        if cur.get("ENTRIES") == entries:
            print(f"unchanged: {p}"); return p
        n += 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"computation-v{n}.json")
    json.dump({"ENTRIES": entries}, open(out, "w"), ensure_ascii=False)
    print(f"wrote: {out} | entries={len(entries)}")
    return out

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else None)

#!/usr/bin/env python3
"""Post Studio — local blog editor backend (spec: docs/post-studio-spec.md).

Serves a single-page markdown editor with live preview for the digital-nouveau
blog. Mounted behind Caddy at http://REDACTED_PEER_IP:4199/studio/ (tailnet-only),
reverse-proxied to 127.0.0.1:4201 with the /studio prefix stripped.

Writes ONLY: src/content/blog/<slug>.md and public/images/posts/.
Never touches git write ops, forge, _librarian/, or src/content/books/.
"""
import base64
import fcntl
import json
import os
import re
import subprocess
import threading
import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

REPO = "/root/user-files/projects/digital-nouveau"
BLOG_DIR = os.path.join(REPO, "src", "content", "blog")
IMG_DIR = os.path.join(REPO, "public", "images", "posts")
BUILD_LOCK = "/tmp/post-studio-build.lock"
STATE_FILE = "/tmp/post-studio-state.json"

CATEGORIES = ["design", "drawings", "readings", "skyfi",
              "thinkings", "observings", "teachings", "writings"]
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,78}[a-z0-9]$")

app = FastAPI(title="Post Studio")
_build_thread = None
_build_lock = threading.Lock()


class PutBody(BaseModel):
    content: str
    base_mtime: float | None = None


class CreateBody(BaseModel):
    slug: str
    title: str


class PublishBody(BaseModel):
    slug: str
    pub_date: str  # YYYY-MM-DD


def post_path(slug: str) -> str:
    if not SLUG_RE.match(slug):
        raise HTTPException(400, "invalid slug")
    p = os.path.normpath(os.path.join(BLOG_DIR, f"{slug}.md"))
    if not p.startswith(BLOG_DIR + os.sep):
        raise HTTPException(400, "path escape")
    return p


def parse_frontmatter(text: str) -> dict:
    """Minimal flat YAML reader for known fields (display only; writes are raw)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    for ln in lines[1:60]:
        if ln.strip() == "---":
            break
        m = re.match(r"^(title|description|pubDate|draft|image|categories):\s*(.*)$", ln)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def load_state() -> dict:
    try:
        with open(STATE_FILE) as f:
            st = json.load(f)
        # staleness guard: a building=true older than the build timeout means the
        # builder process died mid-build; never let that wedge the editor.
        if st.get("building") and time.time() - st.get("started", 0) > 360:
            return {"building": False, "rc": -1, "error": "build interrupted (stale)",
                    "finished": time.time()}
        return st
    except Exception:
        return {}


def reset_state_on_startup() -> None:
    try:
        with open(STATE_FILE) as f:
            st = json.load(f)
        if st.get("building"):
            save_state({"building": False, "rc": -1, "error": "interrupted by restart",
                        "finished": time.time()})
    except FileNotFoundError:
        pass


def save_state(st: dict) -> None:
    with open(STATE_FILE, "w") as f:
        json.dump(st, f)


reset_state_on_startup()


@app.get("/api/config")
def get_config():
    return {"categories": CATEGORIES}


@app.get("/api/posts")
def list_posts():
    dirty = set()
    try:
        r = subprocess.run(
            ["git", "-C", REPO, "status", "--porcelain", "src/content/blog"],
            capture_output=True, text=True, timeout=20)
        for ln in r.stdout.splitlines():
            m = re.search(r"src/content/blog/([a-z0-9-]+)\.md", ln)
            if m:
                dirty.add(m.group(1))
    except Exception:
        pass
    posts = []
    for fn in sorted(os.listdir(BLOG_DIR)):
        if not fn.endswith(".md"):
            continue
        slug = fn[:-3]
        p = os.path.join(BLOG_DIR, fn)
        st = os.stat(p)
        with open(p, encoding="utf-8") as f:
            head = f.read(4096)
        fm = parse_frontmatter(head)
        title = fm.get("title", "").strip('"').strip("'") or slug
        posts.append({
            "slug": slug,
            "title": title,
            "draft": fm.get("draft", "").lower() == "true",
            "pubDate": fm.get("pubDate", "").strip("'\""),
            "mtime": st.st_mtime,
            "dirty": slug in dirty,
        })
    posts.sort(key=lambda x: x["pubDate"], reverse=True)
    return {"posts": posts, "git_dirty_count": len(dirty), "build": load_state()}


@app.get("/api/posts/{slug}")
def get_post(slug: str):
    p = post_path(slug)
    if not os.path.exists(p):
        raise HTTPException(404, "no such post")
    with open(p, encoding="utf-8") as f:
        return {"slug": slug, "content": f.read(), "mtime": os.stat(p).st_mtime}


@app.put("/api/posts/{slug}")
def put_post(slug: str, body: PutBody):
    p = post_path(slug)
    if not os.path.exists(p):
        raise HTTPException(404, "no such post")
    if body.base_mtime is not None:
        cur = os.stat(p).st_mtime
        if abs(cur - body.base_mtime) > 0.5:
            raise HTTPException(409, "file changed on disk since you loaded it; reload before saving")
    text = body.content
    if not text.startswith("---\n") or "\n---" not in text[4:]:
        raise HTTPException(400, "content must start with a --- frontmatter block")
    if len(text.encode()) > 600_000:
        raise HTTPException(400, "post too large")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, p)
    return {"ok": True, "mtime": os.stat(p).st_mtime}


TEMPLATE = """---
title: "{title}"
description: ""
pubDate: {date}
categories: ["thinkings"]
image: "/images/posts/{slug}.jpg"
draft: true
views: 0
comments: 0
likes: 0
---

Draft body starts here.
"""


@app.post("/api/posts")
def create_post(body: CreateBody):
    slug = body.slug.strip().lower()
    if not SLUG_RE.match(slug):
        raise HTTPException(400, "slug must be lowercase letters, digits, dashes")
    p = post_path(slug)
    if os.path.exists(p):
        raise HTTPException(409, "slug exists")
    text = TEMPLATE.format(title=body.title.replace('"', "'"), slug=slug,
                           date=time.strftime("%Y-%m-%d"))
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return {"ok": True, "slug": slug}


@app.post("/api/publish")
def publish(body: PublishBody):
    p = post_path(body.slug)
    if not os.path.exists(p):
        raise HTTPException(404, "no such post")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", body.pub_date):
        raise HTTPException(400, "pub_date must be YYYY-MM-DD")
    with open(p, encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")
    fm_end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if fm_end is None:
        raise HTTPException(400, "bad frontmatter")
    keys = {m.group(1): i
            for i in range(1, fm_end) if (m := re.match(r"^(\w+):", lines[i]))}
    if "draft" in keys:
        lines[keys["draft"]] = "draft: false"
    else:
        lines.insert(fm_end, "draft: false")
        fm_end += 1
    keys = {m.group(1): i
            for i in range(1, fm_end) if (m := re.match(r"^(\w+):", lines[i]))}
    if "pubDate" in keys:
        lines[keys["pubDate"]] = f"pubDate: '{body.pub_date}'"
    else:
        lines.insert(fm_end, f"pubDate: '{body.pub_date}'")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return {"ok": True}


class UploadBody(BaseModel):
    name: str
    data_b64: str


@app.post("/api/upload")
def upload(body: UploadBody):
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", body.name).strip("-.") or "img"
    if not re.search(r"\.(jpg|jpeg|png|gif|webp)$", safe.lower()):
        raise HTTPException(400, "unsupported file type")
    try:
        data = base64.b64decode(body.data_b64)
    except Exception:
        raise HTTPException(400, "bad base64")
    if len(data) > 15_000_000:
        raise HTTPException(400, "file too large")
    os.makedirs(IMG_DIR, exist_ok=True)
    base, ext = os.path.splitext(safe)
    dest = os.path.join(IMG_DIR, safe)
    n = 1
    while os.path.exists(dest):
        n += 1
        dest = os.path.join(IMG_DIR, f"{base}-{n}{ext}")
    with open(dest, "wb") as f:
        f.write(data)
    return {"path": f"/images/posts/{os.path.basename(dest)}"}


@app.get("/api/images")
def list_images():
    if not os.path.isdir(IMG_DIR):
        return {"images": []}
    return {"images": sorted(os.listdir(IMG_DIR))}


def _do_build():
    global _build_thread
    st = {"building": True, "started": time.time()}
    save_state(st)
    try:
        lockfh = open(BUILD_LOCK, "w")
        try:
            fcntl.flock(lockfh, fcntl.LOCK_EX)
            t0 = time.time()
            r = subprocess.run(
                ["npm", "run", "build:preview"], cwd=REPO,
                capture_output=True, text=True, timeout=300)
            rc = r.returncode
            tail = (r.stdout + r.stderr)[-800:]
        finally:
            fcntl.flock(lockfh, fcntl.LOCK_UN)
            lockfh.close()
        st = {"building": False, "rc": rc, "seconds": round(time.time() - t0, 1),
              "finished": time.time(), "tail": tail}
    except Exception as e:  # build crashed
        st = {"building": False, "rc": -1, "error": str(e), "finished": time.time()}
    save_state(st)


@app.post("/api/build")
def build():
    global _build_thread
    with _build_lock:
        st = load_state()
        if st.get("building"):
            return JSONResponse({"ok": False, "reason": "build already running"}, status_code=409)
        _build_thread = threading.Thread(target=_do_build, daemon=True)
        _build_thread.start()
    return {"ok": True, "started": time.time()}


@app.get("/api/build")
def build_status():
    return load_state()


@app.get("/")
def ui():
    return FileResponse(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "index.html"))

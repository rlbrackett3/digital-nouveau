# Post Studio — local post editor (Phase B)

Status: SPEC DRAFT, awaiting Rooks approval. Owner: Envoy. Started 2026-11-29.

## Goal

A local browser-based editor for blog posts that Rooks uses end-to-end: organize text and images inline, set tags, save drafts, review the real render on staging — before anything goes live. Git commit and forge deploy stay manual gates outside the tool.

## Decisions locked (Rooks 2026-11-29)

1. Live preview beside markdown source (not contenteditable WYSIWYG).
2. Carousels: NOT built into the editor UI. Rooks hands Envoy images per post; Envoy wires the carousel when a post requires it. Editor only manages hero + inline images.
3. Draft flag gating: approved.

## Architecture

- One FastAPI app (`tools/post-studio/`), pinned repo root, tailnet-only.
- Caddy mount `http://REDACTED_PEER_IP:4200` (pattern per caddy-tailnet-mounts; non-tailnet 403). No auth layer beyond the tailnet wall.
- s6/systemd-free: runs under the same supervision pattern as other local services; survives reboot.
- Never touches: git, forge, `src/content/books/`, `_librarian/`, `public/assets/`. Writes ONLY to `src/content/blog/*.md` and `public/images/posts/`.

## Data contract

- Post = `src/content/blog/<slug>.md`: YAML frontmatter + markdown body. Round-trip via ruamel (style-preserving); field order matches existing posts.
- Schema additions (`src/content.config.ts`): `draft: z.boolean().default(false)`, `images: z.array(z.string()).optional()` (carousel, wired by Envoy only).
- Categories: checkbox list hard-coded to the 8-item nav taxonomy (design, drawings, readings, skyfi, thinkings, observings, teachings, writings). No free typing.
- Body images: plain markdown `![alt](/images/posts/x.jpg)` lines inserted at cursor. The editor must never wrap them in raw HTML blocks (Wix-render trap).

## Draft gating (single choke point)

- `src/utils/posts.ts` gains `visiblePosts()` = `getCollection('blog')` filtered by `!data.draft`. All five existing call sites (RecentPosts, utils/posts.ts, post/[slug], rss.xml.js, blog/[...slug]) route through it.
- Preview build flag: `npm run build` (clean) EXCLUDES drafts from dist entirely. New script `npm run build:preview` sets `INCLUDE_DRAFTS=1`; then `[...slug].astro` renders draft pages at normal URLs and the feed still hides them.
- Staging refresh = `build:preview`. Deploy = ALWAYS a fresh `npm run build` immediately before `forge deploy`, never the staging dist. This is the hard safety rule: a draft can never ride into a live deploy by reusing a stale dist.

## Editor UI (single page, two panes)

- Left: post list (draft/published badge, newest first) → open creates `<slug>.md` from the exact frontmatter shape of an existing post.
- Right, top: fields — title, description, pubDate, categories, hero image (picker of `public/images/posts/` + upload), markdown textarea.
- Right, bottom (or side-by-side toggle): preview iframe of `/blog/<slug>/` on staging URL. Autosave debounce 2s → `build:preview` serialized by a lockfile (build is ~3s) → iframe reload.
- Image paste/drag-drop into textarea at cursor: upload endpoint slugifies filename, writes to `public/images/posts/`, returns `/images/posts/<name>`, inserts markdown line.
- Actions: Save draft · Publish (flip `draft:false`, set pubDate=today) · status bar showing last build time and whether working tree differs from HEAD (read-only git status display).
- No delete button in v1. Deletion stays a human job.

## Carousel handoff contract (out of editor)

1. Rooks sends images for a post.
2. Envoy places them at `public/images/posts/<slug>/NN-<desc>.jpg`, sets `images:` frontmatter, BlogPost layout renders via the existing `data-carousel` pattern (main swap + thumb strip + position line + self-heal, copied from books synopsis pages).
3. Single-image posts keep plain `image:` hero; carousel renders only when `images[]` present.

## Phases & acceptance

- **B0 — schema + gating:** config additions, `visiblePosts()` refactor of 5 call sites, `build:preview` script. Accept: draft post invisible in clean build (no page, no feed, no RSS); visible as page under build:preview; existing 137 posts byte-identical HTML in diff check.
- **B1 — editor MVP:** FastAPI CRUD + upload + two-pane UI on localhost. Accept: create a draft post end-to-end in browser only → appears on staging after build; edit + republish flow works; image paste lands a correct md line and loadable file.
- **B2 — service:** Caddy :4200 mount + boot persistence. Accept: fresh reboot → editor reachable from tailnet phone + laptop, staging unaffected.
- **B3 — hardening (after first week of real use):** conflicts guard (mtime check before save), image name collision handling, log rotation.

## Explicitly out of scope

Deploy/commit automation, carousel UI, multi-user accounts, image editing/cropping (ComfyUI + Rooks' pipeline own that), mobile-specific layout work.

## Risks

- Build-lock contention: editor build vs a human `npm run build` racing → lockfile with stale-lock detection (kill after 120s).
- ruamel reformatting frontmatter of hand-written posts: byte-diff test over all existing posts in B0 gate.
- Iframe staleness on public/: images are not CDN-versioned (known forge gotcha); staging Caddy serves local files so this is browser-cache only — cache-buster `?v=` on inserted srcs in preview mode.

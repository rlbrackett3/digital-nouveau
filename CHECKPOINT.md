# Checkpoint — 2026-11-27 (v29 live)

## Site state (blog.digitalnouveau.com, forge v29, verified live)
- Single header everywhere: full-route audit (`skill digital-nouveau-blog-shipping/scripts/header-audit.py`) → 126/126 rendered pages, one md5 cluster. `/post/*` + `/blog/` are redirect stubs with no header (fine).
- Library page = site header only (page title/filter block removed), centered 960px column like all pages, one global footer. List view 220 rows; click-through entry modal + tag/genre index grid (cover tiles, alphabetical) live in split-page.js.
- page.css + split-page.js: public/assets; page.css is bundled via `?url` import from src/assets (hashed — public copy no longer used by library).
- Favicon: logo-animated.gif frame 0.

## Pending phase — SkyFi KB → site propagation
Blocked on: Librarian (@dralab) building out the vault SkyFi KB. When Rooks says it's done:

1. Source of truth: vault skyfi tree (last known: 85 books, 141 comparisons, 6 taxonomy axes, kanban in dn-projects).
2. Regenerate snapshot `public/assets/data/skyfi-v9.json` — same schema as v8: keys BOOKS, LEFT, FAVS, SPIN, RADARL, RADARR, RM, intro. v8 had 88 BOOKS (list-view renders 220 rows via author grouping). New books need cover URLs + tags/genres per book for the index grid.
3. Covers: harvest missing ones into `public/assets/covers-multi/` (skill batch-image-harvest pattern).
4. Bump `skyfi-v8` → `skyfi-v9` in `public/assets/split-page.js` (single string), mirror to sketches/assets.
5. Build, run header-audit, deploy, verify live version dir + counts == vault counts.

## Gotchas (learned the hard way this session)
- Scoped CSS reset must be `main:where(.lib) :where(...)` — any class in the anchor beats layout classes like `.wrap{margin:0 auto}`.
- public/ assets are NOT CDN-versioned per forge deploy; import CSS via `?url` from src/assets.
- Forge asset cache: poll the versioned URL extracted from the live page HTML, not `/assets/...` root paths.

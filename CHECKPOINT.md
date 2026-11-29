# Checkpoint — 2026-11-29 (staging fresh, live lags)

## Where things run
- **Staging:** `http://REDACTED_PEER_IP:4199/` (behemoth) serves the current `dist/`. Verified 200: `/library/`, `/scifi/`, `/computation/`, `/category/design/`, `/category/thinkings/`, all four new posts.
- **Live:** blog.digitalnouveau.com lags staging. Homepage nav has NO `/library/` link; the four new posts 404 there. Library root 200 comes from an older scaffold deploy, not the IA v1 nav.
- **Git:** branch `master`, **52 commits ahead of origin/master, unpushed** (push needs Rooks' OK). Last commit `11e690d` blog report-mode rewrites.

## Site state carried from v29 (still true)
- Single header everywhere, full-route audit via `skill digital-nouveau-blog-shipping/scripts/header-audit.py`. `/post/*` + `/blog/` are redirect stubs with no header (fine).
- Library page = site header only, centered 960px column, one global footer. List view 220 rows; entry modal + tag/genre index grid in split-page.js.
- page.css bundled via `?url` import from src/assets (hashed); favicon logo-animated.gif frame 0.

## Nav + page structure (landed, not pending)
- Utility nav IA v1 (library/scifi/computation/architecture-representation/design-research/philosophy) in `0fcc495`; books nav link `4cb831a`. SiteLayout.astro single source; mobile menu mirrors it.
- Category nav taxonomy: design, drawings, readings, skyfi, thinkings, observings, teachings, writings. Only these in post frontmatter.
- Library pages vault-fed by Librarian: `src/content/books/` + `public/assets/data/books-enrichments.json` + covers manifest.

## Four new posts (report mode, committed 11e690d)
| slug | pubDate | state |
|---|---|---|
| REDACTED_DRAFT_C | 2026-11-28 | immediate on deploy |
| REDACTED_DRAFT_A | 2026-11-29 | immediate on deploy |
| REDACTED_DRAFT_B | 2026-11-30 | schedules day after deploy |
| REDACTED_DRAFT_D | 2026-12-01 | schedules |

All cut to report mode per Rooks 2026-11-29 ("reduce exposition, factual reporting"): no lesson sections, no closing sermons, `::` separators, zero em-dashes (grep clean). **Titles pending Rooks' pass** — titles are his bench this round; edit frontmatter only.

## Uncommitted in tree (Librarian's, hands off unless directed)
`_librarian/batch-02..04.txt`, `not-found.tsv`, `covers-books/manifest.json`, `books-enrichments.json`, `scripts/build-books-data.py`, untracked cover jpgs, `_librarian/librarian-work/b04_*.py`. Commit separately when told.

## Next actions
1. Rooks: title pass on the four posts.
2. Deploy current build to live (forge pattern per skill digital-nouveau-blog-shipping), then verify live nav + post presence match staging.
3. Push 52 commits if approved.
4. SkyFi KB → site propagation: still blocked on Librarian vault build-out. Procedure when unblocked: regenerate `public/assets/data/skyfi-v9.json` (same schema as v8: BOOKS, LEFT, FAVS, SPIN, RADARL, RADARR, RM, intro; new books need cover URLs + tags/genres), harvest missing covers into `public/assets/covers-multi/` (batch-image-harvest pattern), bump `skyfi-v8`→`skyfi-v9` string in `public/assets/split-page.js`, build, header-audit, deploy, verify counts == vault.

## Gotchas (carry forward)
- Scoped CSS reset must be `main:where(.lib) :where(...)` — any class in the anchor beats layout classes like `.wrap{margin:0 auto}`.
- public/ assets are NOT CDN-versioned per forge deploy; import CSS via `?url` from src/assets.
- Forge asset cache: poll the versioned URL extracted from live page HTML, not `/assets/...` root paths.
- Blog voice rules in skill `rooks-creative-voice-guide` (report mode now the default for build-log posts); deploy checklist + header audit in `digital-nouveau-blog-shipping`.

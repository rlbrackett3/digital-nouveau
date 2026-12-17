# Checkpoint — 2026-12-17 (live = v32, domain dark, 1 commit unpushed)

## Where things run
- **Staging:** `http://REDACTED_STAGING_URL/` — Caddy on `gateway-node` (VM-1) reverse-proxies to `preview-http.service` on core-node (VM-2, `python3 -m http.server 4198 --directory dist`). Editor: `http://REDACTED_STAGING_URL/studio/`. A rebuild lands on reload, no restart needed.
- **Dead address:** `REDACTED_PEER_IP` is peer `gpu-node` (retired VM-3 guest behind it), NOT this stack. Never cite it as staging.
- **Live:** `blog.digitalnouveau.com` → **NXDOMAIN globally.** RDAP: `client hold`, last changed 2026-12-14T15:15:36Z, registrar Tucows/OpenSRS (handle 69), nameservers ns{1,2,3}.hover.com, registration valid to 2027-07-30. The Hover zone is intact (`blog CNAME sites.getforge.io`), so lifting the hold restores service with zero DNS work. Not fixable from this box: needs a registrar login/ticket.
- **Reaching production while the domain is dark:** `curl --resolve blog.digitalnouveau.com:443:216.24.57.16 https://blog.digitalnouveau.com/<path>` (that IP is `sites.getforge.io`). A plain `-H 'Host: ...'` against `sites.getforge.io` returns 403 from Cloudflare. For browser verification pass Chrome `--host-resolver-rules="MAP blog.digitalnouveau.com 216.24.57.16"`.

## Forge
- Site `blog.digitalnouveau.com` = id **58261**, production, manual deploys. Rollback: `forge rollback -s blog.digitalnouveau.com --version-id <n>`.
- **Live version v32**, deployed 2026-12-17 00:21:18, Astro v7.5.2 build. Verified through the edge: homepage generator tag v7.5.2, animated GIF served 200 `image/gif` **byte-identical** to the deploy snapshot, optimized cover byte-identical at 6899 B, zero `.webp` references live.
- Archive cap **150 MiB** (157286400 bytes), enforced on the archive, not raw files. Current archive **111.0 MB** (~39 MB margin). Growth vectors: 45.4 MB of legacy animated GIFs and Librarian cover batches.
- **Forge's static origin does NOT serve `.webp`.** Verified 2026-12-17: every `.webp` path returns Forge's "Not found" while `.jpg`/`.gif` return 200, reproduced on never-requested filenames with fresh cache-busting strings — an extension policy, not a cached negative. v31 shipped WebP animations and therefore had dead art on 9 posts; reverted by v32. Do not propose next-gen raster swaps for this host without re-testing.

## Toolchain
- astro 7.5.2, @astrojs/mdx 8.2.0, rss 4.0.20, sitemap 3.7.8, sharp 0.35.6, plus explicit `unified / remark-parse / remark-rehype / rehype-stringify / remark-gfm` (imported by `src/pages/index.astro`; never treat as transitives).
- Node `/root/.hermes/node` = v22.24.0 (ABI 127); previous tree kept at `/root/.hermes/node-22.23.2.bak`.

## Image payload pass (commit 839093d)
- `node tools/image-optimizer/optimize.cjs [--dry] [--only=covers|images]` — idempotent, rewrites only when the result is smaller. Caps taken from real CSS: covers 720px/q78 (grid renders 160px, but `.cover-main img{width:100%}` in the edition carousel renders ~688px), legacy `images/` 1600px/q78 against a 688px column.
- Measured: sampled 400 jpgs 50.7 → 29.1 MB (43% smaller); dist 173 → 121.4 MB raw. Fidelity vs pre-pass originals (sharp PSNR): 36.3 and 33.6 dB on downscaled art, 45.2 dB on recompress-only. A first attempt capped covers at 420px, measured 22.7 dB with visibly soft cover lettering, and was reverted before shipping.
- **Run it after every Librarian cover batch or `dist/` re-inflates toward the cap.** Keep a pre-pass snapshot for PSNR/vision comparison.

## Git
- Branch `master`. Origin has everything through `2ca8888`. **Local, unpushed: `839093d`** (optimizer + optimized assets) — 1 commit ahead, awaiting Rooks' push OK.
- Repo owned by uid 1000 while agents run as root: `detected dubious ownership` → `git config --global --add safe.directory <repo>`. Stage explicit paths only, never `-a`.

## Posts in flight (all `draft: true`; production build = 353 pages with drafts excluded)
| slug | pubDate | state |
|---|---|---|
| REDACTED_DRAFT_D | 2026-12-01 | draft; Rooks editing text in the studio; 5 high-res images in place |
| REDACTED_DRAFT_C | 2026-11-28 | marked draft 2026-12-16, do not publish without Rooks |
| REDACTED_DRAFT_B | 2026-11-30 | marked draft 2026-12-16 |
| REDACTED_DRAFT_A | 2026-11-29 | marked draft 2026-12-16 |

Publishing = Rooks sets `draft:false` + pubDate in the studio, then clean rebuild + deploy. Nothing was published this cycle: v32 changed assets and toolchain only. Titles are Rooks' bench; edit frontmatter only.

## Site structure (still true, landed work)
- Single header everywhere (`SiteLayout.astro`); `/post/*` and `/blog/` are meta-refresh stubs with no header (not violations). Header parity: `skill digital-nouveau-blog-shipping/scripts/header-audit.py`, expect one md5 cluster.
- Library = site header only, 960px column, one footer; list view + entry modal + tag/genre index in `split-page.js`. Category taxonomy is closed: design, drawings, readings, skyfi, thinkings, observings, teachings, writings.
- Library/books content is vault-fed by Librarian (`src/content/books/`, `books-enrichments.json`, covers manifest). SkyFi loop: skyfi-v10 (121 books) is current; ongoing per skill, not a pending task.
- Post content images span the column: `.post-content img{width:100%}`. page.css imported via `?url` from `src/assets` (hashed); favicon from `logo-animated.gif` frame 0.

## Other agents' uncommitted work — hands off
Dirty and not mine: `_librarian/batch-02.txt`, `batch-03.txt`, `batch-04.txt`, `_librarian/not-found.tsv`, `public/assets/covers-books/manifest.json`, `public/assets/data/books-enrichments.json`, `scripts/build-books-data.py`, plus untracked Librarian cover jpgs and `_librarian/librarian-work/b04_*.py`. Note: the optimizer rewrote bytes on some untracked cover files, so when she commits she should commit the optimized versions. Commit her tree as its own commit only when Rooks directs.

## Blocked
1. **Registrar hold** on digitalnouveau.com (see "Live"). Nothing else restores public visibility; a perfect deploy is invisible until it clears.
2. **Publishing the four drafts** — needs Rooks' text sign-off, then `draft:false` + rebuild + deploy.

## Verification harnesses (proven this session)
- `/root/dn_gate2.py` — CDP gate that reports page identity (`title`, `h1`, link counts), broken images via `complete && naturalWidth===0` after a full-page scroll, carousel click-through, animated-asset frame advance by screenshot-diff, and exception TEXT. Honors `DN_BASE`, `DN_ONLY`, `DN_HOSTMAP`.
- `/root/dn_anim.py` — same-post A/B animation probe (current asset vs pre-change snapshot) so a headless "frames didn't advance" artifact can be distinguished from genuinely dead animation.
- `/root/dn_verify.sh` — Forge edge checks; its `Host:` header method is wrong (403) — use the documented `--resolve` form.
- Gate discipline: confirm the port is bound before trusting a run (`ss -ltn | grep <port>`). A gate pointed at an unbound base yields Chrome error pages with ~2 images and `exceptions=0`, which reads as PASS. `Network.loadingFailed` with `type:"Document", net::ERR_ABORTED` is a canceled navigation (routine under load, both on the single-threaded test server and at the edge), not a JS error; classify it by running the identical harness against a pre-change snapshot and comparing counts, never by assumption.
- Known benign: `/scifi/` always reports one image with `naturalWidth===0` resolving to the page URL — hidden `<img id="lbimg" src="">` before first open.

## Scripting traps that cost time this session
- `pathlib.Path(base) / '/abs/path'` discards `base` (leading slash wins) → every live path looked missing. Strip the leading `/`.
- `git diff --name-only` prints BARE paths with no porcelain prefix; slicing `line[3:]` chops real characters. Only `status --porcelain` carries the prefix.
- sharp: chaining `.resize(False)` throws; build pipelines conditionally.
- sharp resolves only inside the repo (`"type": "module"`); from outside, `require('<repo>/node_modules/sharp')` by absolute path, and name repo-local scripts `.cjs`.
- CDP `Runtime.evaluate` on an async IIFE needs `awaitPromise=True`; otherwise you get a serialized Promise and `json.loads` dies.
- astro clears `dist/` at build start; never inventory dist during a concurrent build.

## Older gotchas still carried
- Scoped CSS reset must be `main:where(.lib) :where(...)`; any class in the anchor beats layout rules like `.wrap{margin:0 auto}`.
- `public/` assets are NOT CDN-versioned per forge deploy, so stale files persist within cache TTL; hashed imports only from `src/assets`.
- Blog voice rules live in skill `rooks-creative-voice-guide` (report mode default for build-log posts); deploy checklist and header audit live in `digital-nouveau-blog-shipping`.

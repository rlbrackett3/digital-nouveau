# Checkpoint — 2026-12-17 (live = v30 after rollback, domain dark, staging carries current work)

## Where things run
- **Staging:** `http://REDACTED_STAGING_URL/` — Caddy on `gateway-node` (VM-1) reverse-proxies to `preview-http.service` on core-node (VM-2, `python3 -m http.server 4198 --directory dist`). Editor: `http://REDACTED_STAGING_URL/studio/`. A rebuild lands on reload, no restart needed.
- **Dead address:** `REDACTED_PEER_IP` is peer `gpu-node` (retired VM-3 guest behind it), NOT this stack. Never cite it as staging.
- **Live:** `blog.digitalnouveau.com` → **NXDOMAIN globally**, proven at the root with no caches in the loop: `a/j.gtld-servers.net` return rcode 3 for the domain's NS and A records, while `ns1/ns2.hover.com` answer NOERROR with 1 answer. The `.com` registry publishes no delegation because RDAP reports `client hold`; registrar Tucows/OpenSRS (handle 69), nameservers ns{1,2,3}.hover.com, registration valid to 2027-07-30. **The hold date is unconfirmed**: one pull showed `last changed 2026-12-14T15:15:36Z`, a later pull showed `2026-11-27T21:34:59Z` and then RDAP began answering 429. Do not quote a date in a ticket. Hover's zone is intact (`blog CNAME sites.getforge.io`), so lifting the hold restores service with zero DNS work; not fixable from this box. First checks at the registrar: unanswered ICANN registrant-verification mail, then any compliance/abuse notice.
- **Reaching production while the domain is dark:** `curl --resolve blog.digitalnouveau.com:443:216.24.57.16 https://blog.digitalnouveau.com/<path>` (that IP is `sites.getforge.io`). A plain `-H 'Host: ...'` against `sites.getforge.io` returns 403 from Cloudflare. For browser verification pass Chrome `--host-resolver-rules="MAP blog.digitalnouveau.com 216.24.57.16"`.

## Forge
- Site `blog.digitalnouveau.com` = id **58261**, production, manual deploys. Rollback: `forge rollback -s blog.digitalnouveau.com --version-id <n>` where `<n>` is the **numeric id from `forge versions --json`**, not the label; both `30` and `v30` are rejected with "Version not found for this site" (v30 = id 285548).
- **Live version v30**, rolled back 2026-12-17 on Rooks' instruction after he reported the site slow and crashing; Forge accepted instantly but the edge kept serving the v32 build until t+350s. Pre-rollback was **v32** (deployed 00:21:18, Astro v7.5.2 build).
- **Rollback does not restore `public/` assets.** After going back to v30 the optimized cover still served 6899 B instead of the pre-optimization 7572 B, so a rollback reverts HTML and hashed bundles only. Verified through the edge: homepage generator tag v7.5.2, animated GIF served 200 `image/gif` **byte-identical** to the deploy snapshot, optimized cover byte-identical at 6899 B, zero `.webp` references live.
- Archive cap **150 MiB** (157286400 bytes), enforced on the archive, not raw files. Current archive **111.0 MB** (~39 MB margin). Growth vectors: 45.4 MB of legacy animated GIFs and Librarian cover batches.
- **Forge's static origin does NOT serve `.webp`.** Verified 2026-12-17: every `.webp` path returns Forge's "Not found" while `.jpg`/`.gif` return 200, reproduced on never-requested filenames with fresh cache-busting strings — an extension policy, not a cached negative. v31 shipped WebP animations and therefore had dead art on 9 posts; reverted by v32. Do not propose next-gen raster swaps for this host without re-testing.

## Toolchain
- astro 7.5.2, @astrojs/mdx 8.2.0, rss 4.0.20, sitemap 3.7.8, sharp 0.35.6, plus explicit `unified / remark-parse / remark-rehype / rehype-stringify / remark-gfm` (imported by `src/pages/index.astro`; never treat as transitives).
- Node `/root/.hermes/node` = v22.24.0 (ABI 127); previous tree kept at `/root/.hermes/node-22.23.2.bak`.

## Image payload pass (commit 839093d)
- `node tools/image-optimizer/optimize.cjs [--dry] [--only=covers|images]` — idempotent, rewrites only when the result is smaller. Caps taken from real CSS: covers 720px/q78 (grid renders 160px, but `.cover-main img{width:100%}` in the edition carousel renders ~688px), legacy `images/` 1600px/q78 against a 688px column.
- Measured: sampled 400 jpgs 50.7 → 29.1 MB (43% smaller); dist 173 → 121.4 MB raw. Fidelity vs pre-pass originals (sharp PSNR): 36.3 and 33.6 dB on downscaled art, 45.2 dB on recompress-only. A first attempt capped covers at 420px, measured 22.7 dB with visibly soft cover lettering, and was reverted before shipping.
- **Run it after every Librarian cover batch or `dist/` re-inflates toward the cap.** Keep a pre-pass snapshot for PSNR/vision comparison.

## Feed weight pass (commit b703091)
- **Diagnosis first:** the homepage renders every post body inline, and `<img>` with no `loading` attribute is fetched on page load even when the batch loader hides the card. Measured over CDP: **201 requests / 53.09 MB on first paint**, 20 GIFs contributing 38.59 MB, 198 of 268 images completing before any scroll. Decoded animation buffers across the 21 loops are ~867 MB if fully buffered, which is the mobile-tab memory pressure behind the crash reports.
- **Fixes:** `tools/postbuild-lazy.cjs` (runs in `npm run build`) adds `loading=lazy decoding=async` to emitted HTML except the logo and the post hero; `src/pages/index.astro` does the same for inline feed bodies; optimizer GIF rule caps width at 768 against a measured 688px render; `tools/image-optimizer/decimate-gifs.cjs` drops every other frame and writes the doubled delay straight into each Graphic Control Extension, since gifsicle 1.96 `--delay` only applies to images being added and there is no multiply option. Duration is preserved; files with non-uniform delays are skipped, not flattened.
- **Measured result:** homepage 53.09 → **1.13 MB** and 201 → **11 requests**; post page 3.82 → 1.39 MB; GIF set 45.4 → **27.3 MB** wire, decoded ~867 → ~402 MB; `dist` 121.4 → 105 MB. Gate over 9 routes: zero broken images, carousel ok, decimated loops still advance frames in Chromium (4 distinct screenshot hashes at 688px).
- **Do not** reach for `markdown.rehypePlugins` here: Astro 7's default Sätteri processor ignores it unless `@astrojs/markdown-remark` is installed, and even with that installed the plugins never fired on these documents. Post-build HTML is the reliable layer.
- Remaining knob if more headroom is needed: decimation factor is `--factor=N` and thresholds `--min-mb` / `--min-frames`; two loops still skip out because their per-frame delays are non-uniform.

## Git
- Branch `master`. Pushed through `b703091` (feed weight pass) with Rooks' OK; earlier pushes covered `839093d` and `2ee011a`.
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

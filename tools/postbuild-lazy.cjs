#!/usr/bin/env node
// tools/postbuild-lazy.cjs
// Deterministic pass over emitted HTML: defer images that are not the first-paint
// candidates. Astro 7's default Markdown processor ignores markdown.rehypePlugins
// unless @astrojs/markdown-remark is wired in, and migrated posts embed literal
// <img> tags that never become hast elements, so the transform belongs on the
// built output where both cases look identical.
//
// Rules: every <img> without a loading attribute gets loading="lazy" +
// decoding="async", except the site logo (above the fold on every page) and the
// post hero (already marked loading="eager" data-main by the layout).
const fs = require('fs');
const path = require('path');

const DIST = path.join(__dirname, '..', 'dist');
const DRY = process.argv.includes('--dry');

function* walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) yield* walk(p);
    else if (e.name.endsWith('.html')) yield p;
  }
}

let files = 0, injected = 0, keptEager = 0;
for (const f of walk(DIST)) {
  const html = fs.readFileSync(f, 'utf8');
  let changed = 0;
  const next = html.replace(/<img\b([^>]*?)>/g, (m, attrs) => {
    if (/\bloading=/.test(attrs)) { keptEager++; return m; }
    if (/class="[^"]*logo-animated/.test(attrs)) { keptEager++; return m; }
    changed++;
    return `<img${attrs} loading="lazy" decoding="async">`;
  });
  if (changed) {
    files++; injected += changed;
    if (!DRY) fs.writeFileSync(f, next);
  }
}
console.log(JSON.stringify({ mode: DRY ? 'dry-run' : 'applied', htmlFilesTouched: files, imagesDeferred: injected, alreadyEagerOrLogo: keptEager }));

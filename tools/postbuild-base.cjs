#!/usr/bin/env node
/*
postbuild-base.cjs — make the static build work when served from a subpath, which is where
GitHub Pages project sites live (https://<user>.github.io/<repo>/).

Opt-in and inert by default: without PAGES_BASE this exits immediately, so Forge builds are
byte-identical to before.

    PAGES_BASE=/digital-nouveau node tools/postbuild-base.cjs

Why this is structural rather than a find-and-replace: two separate regex literals in the
site's own JS (`/translation/i`, `/"/g`) get corrupted by any text rule that hunts for `/path`,
and one of them produced `SyntaxError: Invalid regular expression flags` in the browser.
Regular expressions and paths are textually indistinguishable without a parser.

So:
  - JavaScript (files and inline <script> bodies) is tokenized with acorn and only *string
    and template literals* whose value starts with / are rewritten. A regex literal can never
    be mistaken for a path this way.
  - Every rewritten JS body must still parse (vm.Script) or the file is refused and the build
    fails loudly instead of shipping something the browser chokes on.
  - HTML attributes are matched on `="/` which cannot appear inside a regex literal.
  - Idempotent: already-prefixed values are skipped, so re-running is a no-op.
  - External URLs (//host, https://) never match, so canonical and og:image keep pointing at
    the live host. A preview must not claim to be the original.

Deliberately untouched: sitemap and robots.txt, which also declare the live host.
*/
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const acorn = require('acorn');

const base = (process.env.PAGES_BASE || '').replace(/\/+$/, '');
if (!base) {
  console.log('postbuild-base: PAGES_BASE unset, leaving the build at root path');
  process.exit(0);
}
if (!base.startsWith('/')) {
  console.error('postbuild-base: PAGES_BASE must start with /');
  process.exit(1);
}
const dist = path.join(__dirname, '..', 'dist');
if (!fs.existsSync(dist)) { console.error('postbuild-base: no dist/ to rewrite'); process.exit(1); }

const SKIP = new Set(['sitemap.xml', 'sitemap-0.xml', 'sitemap-index.xml', 'robots.txt']);
const rejected = [];
const stats = { html: 0, js: 0, css: 0 };
let filesTouched = 0;

const needs = (v) => typeof v === 'string' && v.startsWith('/') && !v.startsWith('//')
  && v !== base && !v.startsWith(base + '/');

/* ---------- JS: string literals only ---------- */
function rewriteScript(src, label) {
  let tokens = [];
  try {
    // acorn's tokenizer is an Iterable<Token>: iterate it, do not call next() by hand
    for (const tok of acorn.tokenizer(src, { ecmaVersion: 'latest' })) tokens.push(tok);
  } catch (e) {
    rejected.push(`${label}: could not tokenize (${e.message})`);
    return null;
  }
  const edits = [];
  const EMBED = new RegExp(`="/(?!/)(?!${esc0()}/)(?=$|[A-Za-z0-9_$])`, 'g');
  // Strings and template chunks can both *contain* an attribute holding a path, either complete
  // (`<a href="/books/#x">`) or cut where concatenation resumes (`...<a href="/` + x).
  function embedFix(s) {
    let out = s.replace(EMBED, () => `="${base}/`).replace(ROOT_ATTR, () => `="${base}/"`);
    if (out.endsWith('="/')) out = out.slice(0, -1) + `="/${base}/`;
    return out;
  }
  for (const t of tokens) {
    const kind = t.type && t.type.label;
    if (kind === 'string' && typeof t.value === 'string') {
      let v = t.value;
      if (needs(v)) v = base + v;
      const fixed = embedFix(v);
      if (fixed !== t.value) edits.push([t.start, t.end, JSON.stringify(fixed)]);
    } else if (kind === 'template') {
      // splice the raw token text, never a cooked value, so escape sequences survive verbatim
      const raw = src.slice(t.start, t.end);
      const fixed = embedFix(raw);
      if (fixed !== raw) edits.push([t.start, t.end, fixed]);
    }
  }
  if (!edits.length) return { out: src, n: 0 };
  let out = src;
  for (const [s, e, text] of edits.reverse()) out = out.slice(0, s) + text + out.slice(e);
  try { new vm.Script(out, { filename: label }); }
  catch (err) { rejected.push(`${label}: rewritten JS no longer parses (${err.message})`); return null; }
  return { out, n: edits.length };
}

/* ---------- HTML ---------- */
// the lookahead sits AFTER the consumed slash, so it must be the base minus its leading /
function esc0() { return base.replace(/^\//, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
function attrRule() {
  return new RegExp(`="/(?!/)(?!${esc0()}/)(?=[A-Za-z0-9_])`, 'g');
}
// bare root links (href="/") are root-absolute too, they just have no path segment
const ROOT_ATTR = /="\/"/g;
// CSS url() may or may not quote its argument: url(/x) and url('/x') both occur in this build
const URL_RX = () => new RegExp(`(url\\()(['"]?)/(?!/)(?!${esc0()}/)(?=[A-Za-z0-9_])`, 'g');
function rewriteHtml(src, label) {
  let n = 0;
  // split out <script> bodies so JS inside HTML gets the structural treatment
  const parts = [];
  const rx = /(<script\b[^>]*>)([\s\S]*?)(<\/script>)/gi;
  let last = 0, m;
  while ((m = rx.exec(src))) {
    parts.push({ kind: 'html', text: src.slice(last, m.index) });
    parts.push({ kind: 'script', open: m[1], body: m[2], close: m[3], at: m.index });
    last = m.index + m[0].length;
  }
  parts.push({ kind: 'html', text: src.slice(last) });

  let out = '';
  for (const p of parts) {
    if (p.kind === 'html') {
      let t = p.text
        .replace(attrRule(), () => { n++; return `="${base}/`; })
        .replace(ROOT_ATTR, () => { n++; return `="${base}/"`; })
        .replace(URL_RX(), (mm, q, quote) => { n++; return `${q}${quote}${base}/`; });
      // srcset entries are comma separated and not preceded by ="
      t = t.replace(/(srcset=")([^"]*)(")/g, (mm, a, val, c) => {
        const nv = val.split(',').map((s) => {
          const bits = s.trim().split(/\s+/);
          if (bits.length && needs(bits[0])) { bits[0] = base + bits[0]; n++; }
          return bits.join(' ');
        }).join(', ');
        return a + nv + c;
      });
      out += t;
    } else {
      const r = rewriteScript(p.body, `${label} <script>`);
      if (!r) { rejected.push(`${label}: inline script refused`); return null; }
      n += r.n;
      // the open tag carries attributes too: <script src="/assets/x.js"> must be prefixed
      let head = p.open
        .replace(attrRule(), () => { n++; return `="${base}/`; })
        .replace(ROOT_ATTR, () => { n++; return `="${base}/"`; });
      out += head + r.out + p.close;
    }
  }
  return { out, n };
}

/* ---------- walk ---------- */
(function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) { walk(p); continue; }
    if (SKIP.has(entry.name)) continue;
    const ext = path.extname(entry.name);
    if (!['.html', '.js', '.css', '.svg'].includes(ext)) continue;
    const src = fs.readFileSync(p, 'utf8');
    let r = null;
    if (ext === '.html') r = rewriteHtml(src, path.relative(dist, p));
    else if (ext === '.js') r = rewriteScript(src, path.relative(dist, p));
    else {
      // .css and .svg: attribute-style refs (xlink:href in svg) plus url()
      let n = 0;
      const out = src
        .replace(attrRule(), () => { n++; return `="${base}/`; })
        .replace(ROOT_ATTR, () => { n++; return `="${base}/"`; })
        .replace(URL_RX(), (m, q, quote) => { n++; return `${q}${quote}${base}/`; });
      r = { out, n };
    }
    if (!r) continue;               // refused; rejected[] already carries the reason
    if (!r.n) continue;
    fs.writeFileSync(p, r.out);
    filesTouched++;
    stats[ext.slice(1)] += r.n;
  }
})(dist);

console.log(`postbuild-base: base=${base} files=${filesTouched} refs=${stats.html + stats.js + stats.css} html=${stats.html} js=${stats.js} css=${stats.css}`);
if (rejected.length) {
  console.error(`postbuild-base: REFUSED ${rejected.length} item(s):`);
  for (const r of [...new Set(rejected)].slice(0, 10)) console.error('  ' + r);
  process.exit(1);
}

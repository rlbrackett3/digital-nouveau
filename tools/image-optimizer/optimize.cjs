#!/usr/bin/env node
// tools/image-optimizer/optimize.js
// Size-capped lossy optimization for shipped raster assets. Idempotent: a file is
// rewritten only when the optimized bytes are smaller than what is on disk, so
// re-running after a new batch of covers lands is safe and cheap.
//
//   node tools/image-optimizer/optimize.js [--dry] [--only=images|covers|png]
//
// Caps chosen from actual rendered sizes in the site CSS: covers display at
// .cov img{width:160px} with the lightbox at max-width:88vw, post images fill a
// 688px column. Sources are wider than needed, so width caps are free wins.
const path = require('path');
const fs = require('fs');
const { execFileSync } = require('child_process');
const sharp = require(path.join(__dirname, '..', '..', 'node_modules', 'sharp'));

const PUB = path.join(__dirname, '..', '..', 'public');
const RULES = {
  // book edition covers: grid at 160px, lightbox rarely opened; keep ~2.5x for retina
  covers: { dir: 'assets/covers-multi', width: 720, quality: 78, exts: ['.jpg', '.jpeg'] },
  // legacy migrated art: post column is 688px; 1600px covers retina plus margin
  images: { dir: 'images', width: 1600, quality: 78, exts: ['.jpg', '.jpeg'] },
};
// Animated art: Forge serves no .webp, so GIF is the only delivery format. Width cap
// comes from measured rendered size (688px on feed cards and post bodies at 1440px
// viewport); anything wider is pure waste. Measured on the fattest loops: a 1920x1080
// 22-frame file went 3.05 MB -> 0.59 MB at this cap, while sub-768px loops are untouched.
// No --lossy: these are line drawings and lossy bands visibly.
const GIF_RULE = { dir: 'images', maxWidth: 768 };
const DRY = process.argv.includes('--dry');
const only = (process.argv.find(a => a.startsWith('--only=')) || '--only=all').split('=')[1];

function* walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) yield* walk(p);
    else yield p;
  }
}

(async () => {
  let files = 0, before = 0, after = 0, skipped = 0, failed = 0;
  const errs = [];
  for (const [name, rule] of Object.entries(RULES)) {
    if (only !== 'all' && only !== name) continue;
    const root = path.join(PUB, rule.dir);
    if (!fs.existsSync(root)) continue;
    for (const f of walk(root)) {
      const ext = path.extname(f).toLowerCase();
      if (!rule.exts.includes(ext)) continue;
      const size = fs.statSync(f).size;
      let buf;
      try {
        const img = sharp(f, { failOnError: false });
        const md = await img.metadata();
        let pipe = sharp(f, { failOnError: false }).rotate();
        if ((md.width || 0) > rule.width) pipe = pipe.resize({ width: rule.width });
        buf = await pipe.jpeg({ quality: rule.quality, mozjpeg: true }).toBuffer();
      } catch (e) { failed++; if (errs.length < 5) errs.push(`${path.basename(f)}: ${String(e.message).slice(0, 90)}`); continue; }
      // never grow a file, never replace a png whose opaque jpeg is not smaller by margin
      const gain = size - buf.length;
      if (gain <= 0) { skipped++; before += size; after += size; continue; }
      files++; before += size; after += buf.length;
      if (!DRY) fs.writeFileSync(f, buf);
    }
  }
  // ---- animated GIFs: gifsicle width cap, keep only genuine reductions
  let gFiles = 0, gBefore = 0, gAfter = 0, gSkipped = 0;
  if (only === 'all' || only === 'gifs') {
    const root = path.join(PUB, GIF_RULE.dir);
    if (fs.existsSync(root)) {
      for (const f of walk(root)) {
        if (path.extname(f).toLowerCase() !== '.gif') continue;
        const size = fs.statSync(f).size;
        gBefore += size;
        let out = null;
        try {
          const buf = execFileSync('gifsicle', [f, '--resize-fit-width', String(GIF_RULE.maxWidth), '-O3'],
            { maxBuffer: 128 * 1048576 });
          if (buf.length < size) out = buf;
        } catch (e) {
          if (errs.length < 5) errs.push(`${path.basename(f)}: gifsicle ${String(e.message).slice(0, 70)}`);
          gAfter += size; continue;
        }
        if (!out) { gSkipped++; gAfter += size; continue; }
        gFiles++; gAfter += out.length;
        if (!DRY) fs.writeFileSync(f, out);
      }
    }
  }
  console.log(JSON.stringify({
    mode: DRY ? 'dry-run' : 'applied',
    filesRewritten: files, skippedNoGain: skipped, failed,
    beforeMB: +(before / 1048576).toFixed(1),
    afterMB: +(after / 1048576).toFixed(1),
    savedMB: +((before - after) / 1048576).toFixed(1),
    reductionPct: +(100 - 100 * after / before).toFixed(1),
    gifs: { rewritten: gFiles, skippedNoGain: gSkipped,
            beforeMB: +(gBefore / 1048576).toFixed(1), afterMB: +(gAfter / 1048576).toFixed(1),
            savedMB: +((gBefore - gAfter) / 1048576).toFixed(1) }
  }, null, 1));
})();

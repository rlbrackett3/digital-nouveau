#!/usr/bin/env node
// tools/image-optimizer/decimate-gifs.cjs
// Frame decimation for the heavy animated loops that dominate feed weight.
//
// Feed cards autoplay these, so weight scales with frame count, not just pixels;
// the 768px width cap in optimize.cjs cannot touch them because they are already
// narrow. Dropping every other frame roughly halves bytes and halves decoded
// buffers, which is the memory pressure that kills mobile tabs.
//
// Playback duration is preserved: each surviving frame's delay is multiplied by
// the decimation factor, so motion gets choppier, never fast-forwarded.
// Files with non-uniform per-frame delays are skipped rather than flattened.
//
//   node tools/image-optimizer/decimate-gifs.cjs [--dry] [--factor=2] [--min-mb=1.5]
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const PUB = path.join(__dirname, '..', '..', 'public', 'images');
const DRY = process.argv.includes('--dry');
const arg = (n, d) => {
  const a = process.argv.find(s => s.startsWith(`--${n}=`));
  return a ? Number(a.split('=')[1]) : d;
};
const FACTOR = arg('factor', 2);          // keep every Nth frame
const MIN_BYTES = arg('min-mb', 1.5) * 1048576;
const MIN_FRAMES = arg('min-frames', 40);
const MIN_GAIN = 0.15;                    // only replace if at least this much smaller

function info(file) {
  const out = execFileSync('gifsicle', ['--info', file], { encoding: 'utf8' });
  const delays = [...out.matchAll(/delay\s+([0-9.]+)/g)].map(m => Number(m[1]));
  const uniq = new Set(delays.map(d => d.toFixed(2)));
  return { frames: delays.length, delay: delays[0] || 0, uniform: uniq.size <= 1 };
}

// gifsicle's --delay only affects images being added, never frames carried over by
// selection, and there is no multiply option in 1.96. So the delay is written
// directly into each Graphic Control Extension (0x21 0xF9, 4-byte block, delay as
// uint16 little-endian at offset +4). Byte surgery keeps pixels and palette identical.
function setDelays(buf, centiseconds) {
  let n = 0;
  for (let i = 0; i + 7 < buf.length; i++) {
    if (buf[i] === 0x21 && buf[i + 1] === 0xF9 && buf[i + 2] === 0x04) {
      buf.writeUInt16LE(centiseconds, i + 4);
      n++;
      i += 6;
    }
  }
  return n;
}

let considered = 0, rewritten = 0, skippedUniformity = 0, skippedNoGain = 0, failed = 0;
let before = 0, after = 0;

for (const name of fs.readdirSync(PUB).filter(f => f.toLowerCase().endsWith('.gif'))) {
  const file = path.join(PUB, name);
  const size = fs.statSync(file).size;
  if (size < MIN_BYTES) continue;
  const meta = info(file);
  if (meta.frames < MIN_FRAMES) continue;
  considered++;
  before += size;

  if (!meta.uniform) { skippedUniformity++; after += size; continue; }

  // larger and longer loops lose more per frame, so they decimate harder
  const f = (meta.frames >= 120 || size > 4 * 1048576) ? FACTOR * 2 : FACTOR;
  const keep = [];
  for (let i = 0; i < meta.frames; i += f) keep.push(`#${i}`);
  const newCs = Math.round(meta.delay * 100 * f);        // centiseconds
  const newDelay = (newCs / 100).toFixed(2);

  let out;
  try {
    out = execFileSync('gifsicle', [file, ...keep, '-O3'], { maxBuffer: 256 * 1048576 });
  } catch (e) {
    failed++; after += size; continue;
  }
  // Every surviving frame must carry a Graphic Control Extension or its delay would
  // default to 0 and the loop would blaze. If any are missing, leave the file alone.
  const gce = setDelays(out, newCs);
  if (gce !== keep.length) { failed++; after += size; continue; }
  if (out.length > size * (1 - MIN_GAIN)) { skippedNoGain++; after += size; continue; }

  rewritten++; after += out.length;
  if (!DRY) fs.writeFileSync(file, out);
  const durBefore = (meta.frames * meta.delay).toFixed(1);
  const durAfter = (keep.length * Number(newDelay)).toFixed(1);
  console.log(`  ${name.slice(0, 36).padEnd(36)} ${(size/1048576).toFixed(2)}M -> ${(out.length/1048576).toFixed(2)}M  ${meta.frames}f@${meta.delay}s -> ${keep.length}f@${newDelay}s  dur ${durBefore}s -> ${durAfter}s`);
}

console.log(JSON.stringify({
  mode: DRY ? 'dry-run' : 'applied', factor: FACTOR, considered, rewritten,
  skippedNonUniformDelays: skippedUniformity, skippedNoGain, failed,
  beforeMB: +(before / 1048576).toFixed(1), afterMB: +(after / 1048576).toFixed(1),
  savedMB: +((before - after) / 1048576).toFixed(1),
}));

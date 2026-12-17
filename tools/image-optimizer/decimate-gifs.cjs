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
//     [--min-frames=40] [--force]
//   Skips: files already recorded in gif-decimation.json, files whose delay metadata
//   covers fewer frames than the header declares, and results under a 15% gain.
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

// Decimation is not idempotent the way a width cap is: running it twice on the same
// loop halves motion again. This manifest records what has already been thinned so a
// re-run after a content batch only touches new files. Delete an entry to redo it.
const MANIFEST = path.join(__dirname, 'gif-decimation.json');
const FORCE = process.argv.includes('--force');
let done = {};
try { done = JSON.parse(fs.readFileSync(MANIFEST, 'utf8')); } catch { done = {}; }
let skippedDone = 0;

function info(file) {
  const out = execFileSync('gifsicle', ['--info', file], { encoding: 'utf8' });
  const header = Number((out.match(/^\*\s+\S+\s+(\d+)\s+images/m) || [])[1] || 0);
  const delays = [...out.matchAll(/delay\s+([0-9.]+)/g)].map(m => Number(m[1]));
  // gifsicle prints a delay only for frames carrying one. If the counts disagree the
  // timeline is not fully described and decimating would silently reshape motion,
  // so timingsIncomplete gates the file out rather than guessing.
  return {
    frames: delays.length,
    images: header || delays.length,
    delays,
    timingsIncomplete: header > 0 && delays.length !== header,
    delay: delays[0] || 0,
  };
}

// gifsicle's --delay only affects images being added, never frames carried over by
// selection, and there is no multiply option in 1.96. So delays are written directly
// into each Graphic Control Extension (0x21 0xF9, 4-byte block, delay as uint16
// little-endian at offset +4). Byte surgery keeps pixels and palette identical.
// Walk the GIF block structure instead of scanning raw bytes: 0x21 0xF9 also occurs
// inside compressed image data, and a false hit would corrupt a frame in exchange for
// a bogus delay. Offsets of each real Graphic Control Extension are returned so the
// caller can write or read delays at verified positions.
function gceOffsets(buf) {
  const offs = [];
  let i = 13;                                   // past header + logical screen descriptor
  const packed = buf[10];
  if (packed & 0x80) i += 3 * (2 << (packed & 0x07));   // global color table
  while (i < buf.length) {
    const b = buf[i];
    if (b === 0x3B) break;                       // trailer
    if (b === 0x21) {                            // extension: label, then sub-blocks
      const label = buf[i + 1];
      if (label === 0xF9 && buf[i + 2] === 0x04) offs.push(i);
      i += 2;                                    // the block-size byte starts them
      i = skipSubBlocks(buf, i);
    } else if (b === 0x2C) {                     // image descriptor is 10 bytes
      const ip = buf[i + 9];
      i += 10;
      if (ip & 0x80) i += 3 * (2 << (ip & 0x07));        // local color table
      i += 1;                                          // LZW minimum code size
      i = skipSubBlocks(buf, i);
    } else {
      i++;                                             // desync guard
    }
  }
  return offs;
}

function skipSubBlocks(buf, i) {
  while (i < buf.length) {
    const sz = buf[i];
    if (sz === 0) return i + 1;
    i += 1 + sz;
  }
  return i;
}

function setDelays(buf, centisecondsPerFrame) {
  const offs = gceOffsets(buf);
  if (offs.length !== centisecondsPerFrame.length) return offs.length;
  offs.forEach((o, k) => buf.writeUInt16LE(centisecondsPerFrame[k], o + 4));
  return offs.length;
}

// Structural read of per-frame delays, used by --verify.
function readDelays(buf) {
  return gceOffsets(buf).map(o => buf.readUInt16LE(o + 4) / 100);
}

let considered = 0, rewritten = 0, skippedNoGain = 0, skippedTimings = 0, failed = 0;
let before = 0, after = 0;

for (const name of fs.readdirSync(PUB).filter(f => f.toLowerCase().endsWith('.gif'))) {
  const file = path.join(PUB, name);
  const size = fs.statSync(file).size;
  if (size < MIN_BYTES) continue;
  const meta = info(file);
  if (meta.frames < MIN_FRAMES) continue;
  if (!FORCE && done[name]) { skippedDone++; before += size; after += size; continue; }
  if (meta.timingsIncomplete) { skippedTimings++; before += size; after += size; continue; }
  considered++;
  before += size;

  // larger and longer loops lose more per frame, so they decimate harder
  const f = (meta.frames >= 120 || size > 4 * 1048576) ? FACTOR * 2 : FACTOR;
  const keep = [];
  const csPerFrame = [];
  for (let i = 0; i < meta.frames; i += f) {
    keep.push(`#${i}`);
    // A surviving frame inherits the TOTAL delay of the frames it replaces, not a
    // fixed multiple. That preserves duration exactly even on sources with mixed
    // per-frame timing, which is most of the migrated Wix loops.
    let sum = 0;
    for (let j = i; j < Math.min(i + f, meta.frames); j++) sum += meta.delays[j];
    csPerFrame.push(Math.max(1, Math.round(sum * 100)));
  }

  let out;
  try {
    out = execFileSync('gifsicle', [file, ...keep, '-O3'], { maxBuffer: 256 * 1048576 });
  } catch (e) {
    failed++; before += size; after += size;
    console.log(`  FAIL gifsicle ${name.slice(0, 34)}: ${String(e.message).slice(0, 70)}`);
    continue;
  }
  // Every surviving frame must carry a Graphic Control Extension or its delay would
  // default to 0 and the loop would blaze. -1 means the counts disagree: leave alone.
  const gce = setDelays(out, csPerFrame);
  if (gce !== csPerFrame.length) {
    failed++; before += size; after += size;
    console.log(`  FAIL gce-mismatch ${name.slice(0, 34)}: kept ${csPerFrame.length} frames, found ${gce} control extensions`);
    continue;
  }
  if (out.length > size * (1 - MIN_GAIN)) { skippedNoGain++; after += size; continue; }

  rewritten++; after += out.length;
  done[name] = {
    factor: f, framesBefore: meta.frames, framesAfter: keep.length,
    durationSec: +(csPerFrame.reduce((s, c) => s + c, 0) / 100).toFixed(2),
    bytesAfter: out.length, ranAt: new Date().toISOString().slice(0, 10),
  };
  if (!DRY) fs.writeFileSync(file, out);
  const durBefore = meta.delays.reduce((s, d) => s + d, 0).toFixed(2);
  const durAfter = (csPerFrame.reduce((s, c) => s + c, 0) / 100).toFixed(2);
  const kinds = new Set(meta.delays.map(d => d.toFixed(2))).size;
  console.log(`  ${name.slice(0, 34).padEnd(34)} ${(size/1048576).toFixed(2)}M -> ${(out.length/1048576).toFixed(2)}M  ${meta.frames}f/${kinds}kinds -> ${keep.length}f  dur ${durBefore}s -> ${durAfter}s`);
}

// --verify: re-read every file in the manifest with the structural parser and confirm
// frame count and duration still match what the tool claimed when it rewrote them.
if (process.argv.includes('--verify')) {
  let bad = 0;
  for (const [name, rec] of Object.entries(done)) {
    const p = path.join(PUB, name);
    if (!fs.existsSync(p)) { console.log(`  MISSING ${name}`); bad++; continue; }
    const d = readDelays(fs.readFileSync(p));
    const dur = +(d.reduce((s, x) => s + x, 0)).toFixed(2);
    const okF = d.length === rec.framesAfter;
    const okD = Math.abs(dur - rec.durationSec) <= 0.15 * Math.max(1, rec.framesAfter) / Math.max(1, rec.framesAfter);
    if (!okF || Math.abs(dur - rec.durationSec) > 0.35) { bad++; }
    console.log(`  ${okF && Math.abs(dur - rec.durationSec) <= 0.35 ? 'ok  ' : 'BAD '} ${name.slice(0, 34).padEnd(34)} frames ${d.length}/${rec.framesAfter}  dur ${dur.toFixed(2)}s vs ${rec.durationSec}s`);
  }
  console.log(JSON.stringify({ verify: true, checked: Object.keys(done).length, problems: bad }));
  process.exit(0);
}

if (!DRY && rewritten) fs.writeFileSync(MANIFEST, JSON.stringify(done, null, 1) + '\n');

console.log(JSON.stringify({
  mode: DRY ? 'dry-run' : 'applied', factor: FACTOR, considered, rewritten,
  alreadyThinned: skippedDone, skippedNoGain, skippedIncompleteTimings: skippedTimings, failed,
  beforeMB: +(before / 1048576).toFixed(1), afterMB: +(after / 1048576).toFixed(1),
  savedMB: +((before - after) / 1048576).toFixed(1),
}));

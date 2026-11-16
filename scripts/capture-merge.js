#!/usr/bin/env node
// Copies files retrieved from an org (scratch folder) into one demo folder. Used by capture.sh.
//
//   node scripts/capture-merge.js <retrieved-folder> <demo main/default folder> <foundation main/default folder>
//
// - A retrieved file goes over the demo folder's existing file for the same component, even when the org spells the
//   file name differently: "(RPDemo)" comes back as "%28RPDemo%29", and global value sets come back without "__gvs".
// - Files that belong to the foundation (the RPDemo key fields) are left out.
// - Nothing is ever deleted from the demo folder.
'use strict';
const fs = require('fs');
const path = require('path');
const [SRC, DEST, FOUNDATION] = process.argv.slice(2);
if (!SRC || !DEST || !fs.existsSync(SRC)) { console.error('capture-merge: retrieved folder not found: ' + SRC); process.exit(1); }

function walk(dir, base = dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, base, out); else out.push(path.relative(base, p).split(path.sep).join('/'));
  }
  return out;
}
const decode = s => { try { return decodeURIComponent(s); } catch (e) { return s; } };
// One key per component file, whatever the spelling of its file name.
const key = rel => rel.split('/').map(decode).join('/').replace(/__gvs(\.globalValueSet-meta\.xml)$/, '$1').toLowerCase();

const existing = new Map(walk(DEST).map(rel => [key(rel), rel]));
const foundation = new Set(FOUNDATION ? walk(FOUNDATION).map(key) : []);
const seen = new Map();
const changed = [], added = [], skipped = [];
let same = 0;
for (const rel of walk(SRC).sort()) {
  const k = key(rel);
  if (foundation.has(k)) { skipped.push(rel); continue; }
  if (seen.has(k)) { console.error(`capture-merge: the org returned two files for one component:\n  ${seen.get(k)}\n  ${rel}`); process.exit(1); }
  seen.set(k, rel);
  const target = existing.get(k) || rel;
  const from = path.join(SRC, rel), to = path.join(DEST, target);
  const data = fs.readFileSync(from);
  if (fs.existsSync(to)) {
    // Same content with different line endings (Windows checkouts) counts as unchanged and is left alone.
    const text = b => b.toString('latin1').replace(/\r\n/g, '\n');
    if (text(data) === text(fs.readFileSync(to))) { same++; continue; }
    changed.push(target);
  } else {
    added.push(target);
  }
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.writeFileSync(to, data);
}
console.log(`Retrieved ${seen.size + skipped.length} files: ${changed.length} changed, ${added.length} new, ${same} unchanged, ${skipped.length} foundation files left out.`);
if (added.length) console.log('New files:\n' + added.map(f => '  ' + f).join('\n'));

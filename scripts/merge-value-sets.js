#!/usr/bin/env node
// Merges a demo's standard picklists (Opportunity stages, Lead sources ...) with the lists the org already has.
// Used by install.sh, on the staged copy only.
//
//   node scripts/merge-value-sets.js <folder with the org's current lists> <staged demo standardValueSets folder>
//
// A standard picklist is one list for the whole org. Deploying a demo's copy as it is would switch off every value
// another demo type added. So the org's list is kept exactly as it is, in its order, and this demo's values are
// added to it: before the first closed value for stages (so Closed Won and Closed Lost stay last), at the end
// otherwise. A value the org already has is left as the org has it.
'use strict';
const fs = require('fs');
const path = require('path');
const [ORG_DIR, DEMO_DIR] = process.argv.slice(2);
if (!ORG_DIR || !DEMO_DIR || !fs.existsSync(DEMO_DIR)) { console.error('merge-value-sets: folder not found'); process.exit(1); }

const find = (dir, name) => {
  if (!fs.existsSync(dir)) return null;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) { const hit = find(p, name); if (hit) return hit; }
    else if (e.name === name) return p;
  }
  return null;
};
const BLOCK = /[ \t]*<standardValue>[\s\S]*?<\/standardValue>\r?\n?/g;
const nameOf = b => ((b.match(/<fullName>([^<]*)<\/fullName>/) || [])[1] || '').trim();

let failed = false;
for (const file of fs.readdirSync(DEMO_DIR).filter(f => f.endsWith('.standardValueSet-meta.xml')).sort()) {
  const label = file.replace('.standardValueSet-meta.xml', '');
  const orgFile = find(ORG_DIR, file);
  if (!orgFile) { console.error(`merge-value-sets: the org's ${label} list was not retrieved`); failed = true; continue; }
  const orgText = fs.readFileSync(orgFile, 'utf8').replace(/\r\n/g, '\n');
  const demoText = fs.readFileSync(path.join(DEMO_DIR, file), 'utf8').replace(/\r\n/g, '\n');
  const orgBlocks = orgText.match(BLOCK) || [];
  const demoBlocks = demoText.match(BLOCK) || [];
  if (!orgBlocks.length || !demoBlocks.length) { console.error(`merge-value-sets: could not read the values in ${label}`); failed = true; continue; }
  const have = new Set(orgBlocks.map(b => nameOf(b).toLowerCase()));
  const add = demoBlocks.filter(b => !have.has(nameOf(b).toLowerCase())).map(b => (b.endsWith('\n') ? b : b + '\n'));
  let merged = orgText;
  if (add.length) {
    const firstClosed = orgBlocks.find(b => /<closed>true<\/closed>/.test(b));
    const at = firstClosed ? orgText.indexOf(firstClosed) : orgText.indexOf(orgBlocks[orgBlocks.length - 1]) + orgBlocks[orgBlocks.length - 1].length;
    merged = orgText.slice(0, at) + add.join('') + orgText.slice(at);
  }
  fs.writeFileSync(path.join(DEMO_DIR, file), merged);
  console.log(`     ${label}: kept the org's ${orgBlocks.length} values, added ${add.length}` + (add.length ? ` (${add.map(nameOf).join(', ')})` : ''));
}
process.exit(failed ? 1 : 0);

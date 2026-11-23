#!/usr/bin/env node
// Merges a demo's standard picklists (Opportunity stages, Lead sources, Quote statuses ...) with the lists the org
// already has. Used by install.sh, on the staged copy only, for every demo type.
//
//   node scripts/merge-value-sets.js <folder with the org's current lists> <staged demo standardValueSets folder>
//
// A standard picklist is one list for the whole org. Deploying a demo's copy as it is would switch off every value
// another demo type added. So the org's list is kept exactly as it is, in its order, and this demo's values are
// added to it: before the first closed value for stages (so Closed Won and Closed Lost stay last), at the end
// otherwise. Nothing the org has is removed or reordered (one opt-in exception, keep-order, below), and the org
// keeps its own default:
//   - an added value is never the default (two defaults fail the deploy);
//   - a value this demo needs that the org has switched off is switched back on, with <isActive>true</isActive>
//     written out (leaving the flag out does not switch an inactive value back on; see docs/process.md).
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

function keepOrder(text, demoOrder, anchor) {
  const blocks = (text.match(BLOCK) || []).map(b => (b.endsWith('\n') ? b : b + '\n'));
  if (!blocks.length) return { text, changed: false };
  const key = n => n.toLowerCase();
  const byName = new Map(blocks.map(b => [key(nameOf(b)), b]));
  if (!byName.has(key(anchor))) return { text, changed: false };
  const isClosed = b => /<closed>true<\/closed>/.test(b);
  const order = demoOrder.filter(n => byName.has(key(n)) && !isClosed(byName.get(key(n))));
  const ai = order.findIndex(n => key(n) === key(anchor));
  if (ai < 0) return { text, changed: false };
  const moving = new Set(order.filter(n => key(n) !== key(anchor)).map(key));
  const rest = blocks.filter(b => !moving.has(key(nameOf(b))));
  const at = rest.findIndex(b => key(nameOf(b)) === key(anchor));
  const out = [...rest.slice(0, at), ...order.slice(0, ai).map(n => byName.get(key(n))), rest[at],
               ...order.slice(ai + 1).map(n => byName.get(key(n))), ...rest.slice(at + 1)];
  const first = text.search(BLOCK);
  const all = text.match(BLOCK); const lastB = all[all.length - 1];
  const end = text.lastIndexOf(lastB) + lastB.length;
  const result = text.slice(0, first) + out.join('') + text.slice(end);
  return { text: result, changed: blocks.map(nameOf).join('|') !== out.map(nameOf).join('|') };
}

let failed = false;
for (const file of fs.readdirSync(DEMO_DIR).filter(f => f.endsWith('.standardValueSet-meta.xml')).sort()) {
  const label = file.replace('.standardValueSet-meta.xml', '');
  const orgFile = find(ORG_DIR, file);
  if (!orgFile) { console.error(`merge-value-sets: the org's ${label} list was not retrieved`); failed = true; continue; }
  let orgText = fs.readFileSync(orgFile, 'utf8').replace(/\r\n/g, '\n');
  const demoText = fs.readFileSync(path.join(DEMO_DIR, file), 'utf8').replace(/\r\n/g, '\n');
  const demoBlocks = demoText.match(BLOCK) || [];
  if (!(orgText.match(BLOCK) || []).length || !demoBlocks.length) { console.error(`merge-value-sets: could not read the values in ${label}`); failed = true; continue; }

  // Switch back on any value this demo needs that the org has switched off.
  const needed = new Set(demoBlocks.map(b => nameOf(b).toLowerCase()));
  const reactivated = [];
  orgText = orgText.replace(BLOCK, b => {
    if (!needed.has(nameOf(b).toLowerCase()) || !/<isActive>false<\/isActive>/.test(b)) return b;
    reactivated.push(nameOf(b));
    return b.replace('<isActive>false</isActive>', '<isActive>true</isActive>');
  });

  const orgBlocks = orgText.match(BLOCK) || [];
  const have = new Set(orgBlocks.map(b => nameOf(b).toLowerCase()));
  const add = demoBlocks.filter(b => !have.has(nameOf(b).toLowerCase()))
    .map(b => b.replace('<default>true</default>', '<default>false</default>'))
    .map(b => (b.endsWith('\n') ? b : b + '\n'));
  let merged = orgText;
  if (add.length) {
    const firstClosed = orgBlocks.find(b => /<closed>true<\/closed>/.test(b));
    const at = firstClosed ? orgText.indexOf(firstClosed) : orgText.indexOf(orgBlocks[orgBlocks.length - 1]) + orgBlocks[orgBlocks.length - 1].length;
    merged = orgText.slice(0, at) + add.join('') + orgText.slice(at);
  }
  // Opt-in, for a picklist a Path shows: <!-- rpdemo:keep-order anchor="X" --> in the demo's file. The anchor stays
  // where the org has it; this demo's other open values are moved next to it in the demo's order (those listed before
  // the anchor just before it, the rest just after). Closed values and every other value stay put, nothing is
  // removed, so another demo's path keeps its order (e.g. Construction's Presented > Accepted > Denied).
  let reordered = false;
  const ko = demoText.match(/rpdemo:keep-order\s+anchor="([^"]+)"/);
  if (ko) { const r = keepOrder(merged, demoBlocks.map(nameOf), ko[1]); merged = r.text; reordered = r.changed; }
  fs.writeFileSync(path.join(DEMO_DIR, file), merged);
  console.log(`     ${label}: kept the org's ${orgBlocks.length} values, added ${add.length}` + (add.length ? ` (${add.map(nameOf).join(', ')})` : '') +
    (reactivated.length ? `; switched back on ${reactivated.join(', ')}` : '') +
    (reordered ? `; ordered ${demoBlocks.map(nameOf).filter(n => !/^Closed /.test(n)).join(', ')} for this demo's path` : ''));
}
process.exit(failed ? 1 : 0);

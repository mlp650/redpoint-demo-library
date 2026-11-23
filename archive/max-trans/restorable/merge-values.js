#!/usr/bin/env node
// Add-only picklist merge. Org-wide value lists (Lead Source, Opportunity Stage, Quote Status) are deployed as
// "the target org's current list + the values Max Trans needs", so nothing already in the org gets deactivated.
//   node merge-values.js <package-copy-dir> <retrieved-target-dir>
'use strict';
const fs = require('fs'), path = require('path');
const [PKG, TGT] = process.argv.slice(2);
const dir = path.join(PKG, 'standardValueSets');
const block = /<standardValue>[\s\S]*?<\/standardValue>/g;
const nameOf = b => (b.match(/<fullName>([^<]*)<\/fullName>/) || [])[1];
// Same keep-order as scripts/merge-value-sets.js (kept in step by hand): <!-- rpdemo:keep-order anchor="X" --> in
// our file puts our open values next to the anchor, in our order, so the Path reads right in a shared org.
const BLOCK = /[ \t]*<standardValue>[\s\S]*?<\/standardValue>\r?\n?/g;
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

for (const file of fs.readdirSync(dir)) {
  const set = file.replace(/\.standardValueSet$/, '');
  const ours = fs.readFileSync(path.join(dir, file), 'utf8');
  const tf = path.join(TGT, 'standardValueSets', `${set}.standardValueSet-meta.xml`);
  if (!fs.existsSync(tf)) {
    // No target list to merge with: leave the set out rather than replace the org's list.
    fs.unlinkSync(path.join(dir, file));
    const pk = path.join(PKG, 'package.xml');
    fs.writeFileSync(pk, fs.readFileSync(pk, 'utf8').replace(new RegExp(`\\s*<members>${set}</members>`), ''));
    console.log(`   ${set}: not found in the target org; left out`);
    continue;
  }
  let t = fs.readFileSync(tf, 'utf8');
  const have = new Map((t.match(block) || []).map(b => [nameOf(b), b]));
  const added = [], reactivated = [];
  let extra = '';
  for (const b of ours.match(block) || []) {
    const n = nameOf(b);
    if (!have.has(n)) { extra += '    ' + b.replace(/<default>true<\/default>/, '<default>false</default>') + '\n'; added.push(n); }
    else if (/<isActive>false<\/isActive>/.test(have.get(n))) {
      t = t.replace(have.get(n), have.get(n).replace(/\s*<isActive>false<\/isActive>/, '')); reactivated.push(n);
    }
  }
  const last = t.lastIndexOf('</standardValue>');
  t = last >= 0 ? t.slice(0, last + 16) + '\n' + extra.replace(/\n$/, '') + t.slice(last + 16) : t.replace(/<\/StandardValueSet>/, extra + '</StandardValueSet>');
  const ko = ours.match(/rpdemo:keep-order\s+anchor="([^"]+)"/);
  let ordered = false;
  if (ko) { const r = keepOrder(t, (ours.match(block) || []).map(nameOf), ko[1]); t = r.text; ordered = r.changed; }
  fs.writeFileSync(path.join(dir, file), t);
  console.log(`   ${set}: kept ${have.size} existing values` + (added.length ? `; added ${added.join(', ')}` : '') + (reactivated.length ? `; reactivated ${reactivated.join(', ')}` : '') + (ordered ? '; ordered for the Max Trans path' : ''));
}

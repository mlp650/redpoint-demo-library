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
  fs.writeFileSync(path.join(dir, file), t);
  console.log(`   ${set}: kept ${have.size} existing values` + (added.length ? `; added ${added.join(', ')}` : '') + (reactivated.length ? `; reactivated ${reactivated.join(', ')}` : ''));
}

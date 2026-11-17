#!/usr/bin/env node
// Add-only merge for org-wide picklists (Opportunity Stage, Quote Status, Lead Source...).
// A demo folder ships only the values it needs. Before the deploy, each staged list becomes
// "the org's current list + the demo's values that are missing", so nothing already in the org is removed,
// deactivated or reordered, and the org keeps its own default value.
//
//   node scripts/merge-value-sets.js <staged-demo-folder> <folder-the-org's-lists-were-retrieved-into>
//
// Used by install.sh for demo folders whose demo.json says  "valueSets": "add-only".
'use strict';
const fs = require('fs'), path = require('path');
const [STAGED, ORG_DIR] = process.argv.slice(2);
if (!STAGED || !ORG_DIR) { console.error('Usage: node scripts/merge-value-sets.js <staged-demo-folder> <retrieved-folder>'); process.exit(1); }
const dir = path.join(STAGED, 'main', 'default', 'standardValueSets');
if (!fs.existsSync(dir)) process.exit(0);
const SUFFIX = '.standardValueSet-meta.xml';
const block = /<standardValue>[\s\S]*?<\/standardValue>/g;
const nameOf = b => (b.match(/<fullName>([^<]*)<\/fullName>/) || [])[1];
function find(root, file) {                  // the retrieve nests its output differently between CLI versions
  if (!fs.existsSync(root)) return null;
  for (const e of fs.readdirSync(root, { withFileTypes: true })) {
    const p = path.join(root, e.name);
    if (e.isDirectory()) { const hit = find(p, file); if (hit) return hit; } else if (e.name === file) return p;
  }
  return null;
}
for (const file of fs.readdirSync(dir).filter(f => f.endsWith(SUFFIX))) {
  const set = file.slice(0, -SUFFIX.length);
  const ours = fs.readFileSync(path.join(dir, file), 'utf8');
  const orgFile = find(ORG_DIR, file);
  if (!orgFile) {
    // Without the org's list there is nothing to merge with. Leave the list out rather than replace the org's.
    fs.unlinkSync(path.join(dir, file));
    const pk = path.join(STAGED, 'manifest', 'package.xml');
    fs.writeFileSync(pk, fs.readFileSync(pk, 'utf8').replace(new RegExp(`\\s*<members>${set}</members>`), ''));
    console.log(`     ! ${set}: could not read this org's list, so it is left as it is. Values this demo needs may be missing.`);
    continue;
  }
  let t = fs.readFileSync(orgFile, 'utf8').replace(/\r\n/g, '\n');
  const have = new Map((t.match(block) || []).map(b => [nameOf(b), b]));
  const added = [], reactivated = [];
  let extra = '', open = '';
  for (const b of ours.match(block) || []) {
    const n = nameOf(b);
    if (!have.has(n)) {
      const add = '    ' + b.replace(/<default>true<\/default>/, '<default>false</default>') + '\n';
      if (/<closed>false<\/closed>/.test(b)) open += add; else extra += add;       // open stages go ahead of the closed ones
      added.push(n);
    } else if (/<isActive>false<\/isActive>/.test(have.get(n))) { t = t.replace(have.get(n), have.get(n).replace(/\s*<isActive>false<\/isActive>/, '')); reactivated.push(n); }
  }
  const firstClosed = [...have.values()].find(b => /<closed>true<\/closed>/.test(b));
  if (open && firstClosed) t = t.replace('    ' + firstClosed, open + '    ' + firstClosed); else extra = open + extra;
  const last = t.lastIndexOf('</standardValue>');
  if (extra) t = last >= 0 ? t.slice(0, last + 16) + '\n' + extra.replace(/\n$/, '') + t.slice(last + 16) : t.replace(/<\/StandardValueSet>/, extra + '</StandardValueSet>');
  fs.writeFileSync(path.join(dir, file), t);
  console.log(`     ${set}: kept this org's ${have.size} values` + (added.length ? `; added ${added.join(', ')}` : '; nothing to add') + (reactivated.length ? `; switched back on ${reactivated.join(', ')}` : ''));
}

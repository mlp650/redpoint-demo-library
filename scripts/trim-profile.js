#!/usr/bin/env node
// Trims an Admin profile file to the only parts a demo ships: layout assignments and record type visibility.
// A retrieved profile carries the org's whole Admin profile (system permissions, login IP ranges, field access).
// Never deploy that into another org.
//
//   node scripts/trim-profile.js <profile-file> [earlier-copy]
//
// earlier-copy (optional): the file as it was before a capture. Entries in it that hide the SDO's own record types
// are kept, because a retrieve only returns the record types named in the manifest.
'use strict';
const fs = require('fs');
const [file, before] = process.argv.slice(2);
if (!file || !fs.existsSync(file)) { console.error('trim-profile: no such file: ' + file); process.exit(1); }
const NL = '\n';
const text = fs.readFileSync(file, 'utf8').replace(/\r\n/g, NL);
const blocks = (t, tag) => [...t.matchAll(new RegExp('    <' + tag + '>[\\s\\S]*?</' + tag + '>\\n', 'g'))].map(m => m[0]);
const layouts = blocks(text, 'layoutAssignments');
const recordTypes = blocks(text, 'recordTypeVisibilities');
const named = new Set(recordTypes.map(b => (b.match(/<recordType>([^<]*)</) || [])[1]));
let hidden = [];
if (before && fs.existsSync(before)) {
  hidden = blocks(fs.readFileSync(before, 'utf8').replace(/\r\n/g, NL), 'recordTypeVisibilities')
    .filter(b => /<visible>false<\/visible>/.test(b) && !named.has((b.match(/<recordType>([^<]*)</) || [])[1]));
}
const out = '<?xml version="1.0" encoding="UTF-8"?>' + NL +
  '<Profile xmlns="http://soap.sforce.com/2006/04/metadata">' + NL +
  layouts.join('') + recordTypes.join('') + hidden.join('') + '</Profile>' + NL;
const changed = out !== text;
if (changed) fs.writeFileSync(file, out);
console.log((changed ? 'Admin profile trimmed' : 'Admin profile already trimmed') + ': ' + layouts.length + ' layout assignments, ' +
  (recordTypes.length + hidden.length) + ' record type entries' + (hidden.length ? ' (' + hidden.length + ' hidden SDO record types kept)' : '') + '.');

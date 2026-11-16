#!/usr/bin/env node
// Shared-org mode: the target org holds another live demo, so the restore leaves that org's own settings alone.
//   - Lead conversion field mapping: left out (deploying it would replace the org's mapping).
//   - Quote Line Item layout: left out (it is the org's only one; Max Trans quote lines are not loaded anyway).
//   - Lead duplicate rule: the ORG'S version is used. It is switched off for the load, then put back as it was found.
//   node shared.js <package-copy-dir> <final-dir> <retrieved-target-dir>
'use strict';
const fs = require('fs'), path = require('path');
const [PKG, FINAL, TGT] = process.argv.slice(2);
const dropType = (file, name) => { if (fs.existsSync(file)) fs.writeFileSync(file, fs.readFileSync(file, 'utf8').replace(new RegExp(`\\s*<types>(?:(?!</types>)[\\s\\S])*<name>${name}</name>\\s*</types>`), '')); };
const dropMember = (file, member) => fs.writeFileSync(file, fs.readFileSync(file, 'utf8').replace(new RegExp(`\\s*<members>${member}</members>`), ''));
const pk = path.join(PKG, 'package.xml'), fpk = path.join(FINAL, 'package.xml');

fs.rmSync(path.join(PKG, 'LeadConvertSettings'), { recursive: true, force: true }); dropType(pk, 'LeadConvertSettings');
fs.rmSync(path.join(PKG, 'layouts', 'QuoteLineItem-Quote Line Item Layout.layout'), { force: true }); dropMember(pk, 'QuoteLineItem-Quote Line Item Layout');

const RULE = 'Lead.Standard_Lead_Duplicate_Rule.duplicateRule';
const orgRule = path.join(TGT, 'duplicateRules', RULE + '-meta.xml');
if (fs.existsSync(orgRule)) {
  const xml = fs.readFileSync(orgRule, 'utf8');
  fs.writeFileSync(path.join(FINAL, 'duplicateRules', RULE), xml);
  fs.writeFileSync(path.join(PKG, 'duplicateRules', RULE), xml.replace('<isActive>true</isActive>', '<isActive>false</isActive>'));
  console.log(`     lead duplicate rule: this org's own (${/<isActive>true/.test(xml) ? 'active' : 'inactive'}); off for the load, then back as found`);
} else {
  fs.rmSync(path.join(PKG, 'duplicateRules'), { recursive: true, force: true }); dropType(pk, 'DuplicateRule');
  fs.rmSync(path.join(FINAL, 'duplicateRules'), { recursive: true, force: true }); dropType(fpk, 'DuplicateRule');
  console.log('     lead duplicate rule: none found in this org; left alone');
}
console.log('     left out: lead conversion mapping, Quote Line Item layout, Opportunity relabel');

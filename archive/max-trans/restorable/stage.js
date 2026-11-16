#!/usr/bin/env node
// Two things in Max Trans were switched off after its data was created, and would block reloading that data:
// the "RFP Pending" Pause Reason (inactive on a restricted picklist, but 10 leads still carry it) and the Standard Lead Duplicate Rule
// (active, but the Southern Pine reset leads are duplicates by design). The restore deploys them switched on/off
// so the data loads, then puts them back exactly as built.
//   node stage.js <package-dir> <final-dir>
'use strict';
const fs = require('fs'), path = require('path');
const [PKG, FINAL] = process.argv.slice(2);
const lead = path.join(PKG, 'objects', 'Lead.object'), rule = path.join(PKG, 'duplicateRules', 'Lead.Standard_Lead_Duplicate_Rule.duplicateRule');
let t = fs.readFileSync(lead, 'utf8');
const field = t.match(/<fields>\s*<fullName>Pause_Reason__c<\/fullName>[\s\S]*?<\/fields>/)[0];
const ruleXml = fs.readFileSync(rule, 'utf8');
// As built, for after the load
fs.mkdirSync(path.join(FINAL, 'objects'), { recursive: true }); fs.mkdirSync(path.join(FINAL, 'duplicateRules'), { recursive: true });
fs.writeFileSync(path.join(FINAL, 'objects', 'Lead.object'), `<?xml version="1.0" encoding="UTF-8"?>\n<CustomObject xmlns="http://soap.sforce.com/2006/04/metadata">\n    ${field}\n</CustomObject>\n`);
fs.writeFileSync(path.join(FINAL, 'duplicateRules', path.basename(rule)), ruleXml);
fs.writeFileSync(path.join(FINAL, 'package.xml'), `<?xml version="1.0" encoding="UTF-8"?>\n<Package xmlns="http://soap.sforce.com/2006/04/metadata">\n    <types>\n        <members>Lead.Pause_Reason__c</members>\n        <name>CustomField</name>\n    </types>\n    <types>\n        <members>Lead.Standard_Lead_Duplicate_Rule</members>\n        <name>DuplicateRule</name>\n    </types>\n    <version>62.0</version>\n</Package>\n`);
// For the load: RFP Pending active, duplicate rule off
// Leaving isActive out does not switch an inactive value back on, so it is set to true outright. The picklist is also
// unrestricted for the load, so the 10 leads load even if the org is slow to pick up the reactivated value.
const openField = field.replace(/(<fullName>RFP Pending<\/fullName>[\s\S]*?<isActive>)false(<\/isActive>)/, '$1true$2')
  .replace('<restricted>true</restricted>', '<restricted>false</restricted>');
if (openField === field) { console.error('stage.js: could not open up Pause_Reason__c for the load'); process.exit(1); }
fs.writeFileSync(lead, t.replace(field, openField));
fs.writeFileSync(rule, ruleXml.replace('<isActive>true</isActive>', '<isActive>false</isActive>'));
console.log('     staged: RFP Pending on and the lead duplicate rule off for the load; both go back as built afterwards');

#!/usr/bin/env node
// Every demo (demo type, prospect, archive restorable) ships list views scoped to its own records for every object
// it loads, so its records can be found without going through the org's pages or other demos' records.
//
//   node scripts/check-list-views.js <demo-folder>        e.g. demo-types/manufacturing, archive/honc/restorable
//
// Reads <demo>/data/load-plan.json for the objects loaded, then looks for list views in
// <demo>/main/default/objects/<Object>/listViews/. A list view counts only if it has a filter (an unfiltered
// "All" view shows every demo's records), except on the demo's own RPDemo__c objects. A custom object also needs a
// tab, or its list views can't be opened. Exits 1 and names the gaps if any object has none.
'use strict';
const fs = require('fs');
const path = require('path');

// Objects with no list view of their own in Lightning, or only reached through a parent record.
const EXEMPT = new Set(['Task', 'Event', 'OpportunityContactRole', 'PricebookEntry', 'QuoteLineItem',
  'OpportunityLineItem', 'Pricebook2', 'ContentVersion', 'ContentDocumentLink', 'AccountContactRelation',
  // Field Service records reached only through their parent (operating hours, work plan template, work order).
  'TimeSlot', 'WorkPlanTemplateEntry', 'WorkPlanSelectionRule', 'WorkOrderLineItem', 'WorkPlan', 'WorkStep']);

const demo = process.argv[2];
if (!demo) { console.error('Usage: node scripts/check-list-views.js <demo-folder>'); process.exit(2); }
const plan = path.join(demo, 'data', 'load-plan.json');
if (!fs.existsSync(plan)) {
  console.log(`LIST VIEWS  ${demo}: no data/load-plan.json, nothing to check`);
  process.exit(0);
}
const objects = [...new Set(JSON.parse(fs.readFileSync(plan, 'utf8')).steps.map(s => s.object))]
  .filter(o => !EXEMPT.has(o)).sort();

const gaps = [];
const found = [];
for (const obj of objects) {
  const dir = path.join(demo, 'main', 'default', 'objects', obj, 'listViews');
  const views = fs.existsSync(dir) ? fs.readdirSync(dir).filter(f => f.endsWith('.listView-meta.xml')) : [];
  // A demo's own custom object (API name ending RPDemo__c) holds only that demo's records, so "All" is enough there.
  const own = /RPDemo__c$/.test(obj);
  const scoped = views.filter(f => own || /<filters>/.test(fs.readFileSync(path.join(dir, f), 'utf8')));
  // A custom object's list views can only be opened from a tab.
  const tab = !obj.endsWith('__c') || fs.existsSync(path.join(demo, 'main', 'default', 'tabs', `${obj}.tab-meta.xml`));
  if (!tab) gaps.push(`${obj} (no tab)`);
  else if (scoped.length) found.push(`${obj} (${scoped.length})`); else gaps.push(obj);
}
if (gaps.length) {
  console.log(`LIST VIEWS  ${demo}: MISSING for ${gaps.join(', ')}`);
  console.log('            Add at least one list view per object, filtered to this demo\'s records ' +
              '(record type, or RPDemo_Key__c starts with the key prefix).');
  process.exit(1);
}
console.log(`LIST VIEWS  ${demo}: OK  ${found.join(', ')}`);

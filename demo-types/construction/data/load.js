#!/usr/bin/env node
// Construction demo data loader (RPDemo).
//
//   node demo-types/construction/data/load.js <org-alias> --check   validate files only, touches nothing
//   node demo-types/construction/data/load.js <org-alias>           load (safe to rerun: upserts by RPDemo key)
//   node demo-types/construction/data/load.js <org-alias> --reset   delete all construction-* demo records
//
// Data files store dates relative to the day you load ("D+14", "D-30", "D+3T15:00:00Z"),
// so the demo is always current. Relationships are stored as RPDemo keys and resolved
// to Salesforce Ids at load time, so no org-specific Ids live in the files.
'use strict';
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const ORG = process.argv[2];
const MODE = process.argv[3] || '';
if (!ORG || ORG.startsWith('--')) { console.error('Usage: node load.js <org-alias> [--check|--reset]'); process.exit(1); }

const DIR = __dirname;
const TMP = path.join(DIR, '.tmp');
fs.mkdirSync(TMP, { recursive: true });
const PREFIX = 'construction-';
const RT = 'Construction_RPDemo';

// ---------- CSV helpers ----------
function parseCsv(text) {
  const rows = []; let row = []; let f = ''; let q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; }
    else if (c !== '\r') f += c;
  }
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  const head = rows.shift();
  return rows.filter(r => r.length > 1 || r[0] !== '').map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
}
function toCsv(records, cols) {
  const esc = v => '"' + String(v ?? '').replace(/"/g, '""') + '"';
  // Salesforce CLI bulk jobs default to CRLF line endings on Windows and LF elsewhere.
  const EOL = process.platform === 'win32' ? '\r\n' : '\n';
  return [cols.join(','), ...records.map(r => cols.map(c => esc(r[c])).join(','))].join(EOL) + EOL;
}
const read = n => parseCsv(fs.readFileSync(path.join(DIR, n), 'utf8'));

// ---------- relative dates ----------
const pad = n => String(n).padStart(2, '0');
function shift(v) {
  const m = /^D([+-]\d+)(T(\d\d:\d\d:\d\d)Z)?$/.exec(v);
  if (!m) return v;
  const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + Number(m[1]));
  const day = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  return m[2] ? `${day}T${m[3]}.000Z` : day;
}
const shiftAll = r => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, shift(v)]));

// ---------- sf helpers ----------
function sf(args, allowFail = false) {
  try {
    return execSync(`sf ${args} --target-org ${ORG} --json`, { encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (e) {
    if (allowFail) return e.stdout || '';
    console.error(`\nCommand failed: sf ${args}\n${e.stdout || ''}${e.stderr || ''}`);
    process.exit(1);
  }
}
function query(soql) {
  const f = path.join(TMP, 'q.soql'); fs.writeFileSync(f, soql);
  const out = JSON.parse(sf(`data query --file "${f}"`));
  return out.result.records;
}
function keyMap(obj) {
  const m = {};
  for (const r of query(`SELECT Id, RPDemo_Key__c FROM ${obj} WHERE RPDemo_Key__c LIKE '${PREFIX}%'`)) m[r.RPDemo_Key__c] = r.Id;
  return m;
}
function bulk(kind, obj, records, cols) {
  if (!records.length) return;
  const f = path.join(TMP, `${obj}.csv`); fs.writeFileSync(f, toCsv(records, cols));
  const cmd = kind === 'upsert' ? `data upsert bulk --sobject ${obj} --file "${f}" --external-id RPDemo_Key__c --wait 30`
    : kind === 'insert' ? `data import bulk --sobject ${obj} --file "${f}" --wait 30`
    : `data delete bulk --sobject ${obj} --file "${f}" --wait 30`;
  const out = sf(cmd, true);
  let failed = null;
  try { const j = JSON.parse(out); failed = j.result?.jobInfo?.numberRecordsFailed ?? j.result?.numberRecordsFailed ?? null; if (j.status && j.status !== 0) console.log(`   ! ${obj} ${kind}: ${j.message || 'see message above'}`); } catch { /* fall through */ }
  console.log(`   ${kind.padEnd(6)} ${obj.padEnd(24)} ${records.length} sent${failed ? `, ${failed} FAILED` : ''}`);
}
function deleteWhere(obj, where) {
  const ids = query(`SELECT Id FROM ${obj} WHERE ${where}`).map(r => ({ Id: r.Id }));
  if (ids.length) bulk('delete', obj, ids, ['Id']);
}

// ---------- load files ----------
const acc = read('01_Account.csv').map(shiftAll);
const con = read('02_Contact.csv').map(shiftAll);
const opp = read('03_Opportunity.csv').map(shiftAll);
const ocr = read('04_OpportunityContactRole.csv');
const tsk = read('05_Task.csv').map(shiftAll);
const evt = read('06_Event.csv').map(shiftAll);

if (MODE === '--check') {
  console.log(`Files OK: ${acc.length} accounts, ${con.length} contacts, ${opp.length} opportunities, ${ocr.length} contact roles, ${tsk.length} tasks, ${evt.length} events.`);
  const s = opp.find(o => o.Name.includes('Village Hall Renovation'));
  console.log(`Date check (hero opportunity): close ${s?.CloseDate}, construction start ${s?.Construction_Start_RPDemo__c}`);
  console.log('Nothing was sent to Salesforce.');
  process.exit(0);
}

if (MODE === '--reset') {
  console.log(`Deleting construction demo records from ${ORG}...`);
  deleteWhere('Task', `RPDemo_Key__c LIKE '${PREFIX}%'`);
  deleteWhere('Event', `RPDemo_Key__c LIKE '${PREFIX}%'`);
  deleteWhere('OpportunityContactRole', `Opportunity.RPDemo_Key__c LIKE '${PREFIX}%'`);
  deleteWhere('Opportunity', `RPDemo_Key__c LIKE '${PREFIX}%'`);
  deleteWhere('Contact', `RPDemo_Key__c LIKE '${PREFIX}%'`);
  deleteWhere('Account', `RPDemo_Key__c LIKE '${PREFIX}%'`);
  console.log('Reset complete.');
  process.exit(0);
}

console.log(`Loading Construction demo data into ${ORG}...`);
const rt = {};
for (const r of query(`SELECT Id, SobjectType FROM RecordType WHERE DeveloperName = '${RT}'`)) rt[r.SobjectType] = r.Id;
for (const o of ['Account', 'Contact', 'Opportunity']) if (!rt[o]) { console.error(`Record type ${RT} not found on ${o}. Deploy the Construction metadata first.`); process.exit(1); }

// Resolve "Field@Object" key columns to Ids; "WhatId@" holds "Object:key".
function resolve(rows, maps) {
  return rows.map(r => {
    const out = {};
    for (const [k, v] of Object.entries(r)) {
      if (!k.includes('@')) { out[k] = v; continue; }
      const [field, obj] = k.split('@');
      if (!v) { out[field] = ''; continue; }
      if (obj) out[field] = maps[obj][v] || '';
      else { const [o, key] = v.split(':'); out[field] = maps[o][key] || ''; }
    }
    return out;
  });
}
const colsOf = rows => Object.keys(rows[0]);

// Orgs differ: some have State/Country picklists (BillingStateCode), some only text fields (BillingState).
// Adapt columns to what this org actually has; drop anything it doesn't, with a note.
const describeCache = {};
function fieldsOf(obj) {
  if (!describeCache[obj]) describeCache[obj] = new Set(JSON.parse(sf(`sobject describe --sobject ${obj}`)).result.fields.map(f => f.name));
  return describeCache[obj];
}
function adapt(obj, rows) {
  const have = fieldsOf(obj);
  const plan = {};
  for (const c of Object.keys(rows[0])) {
    if (have.has(c)) { plan[c] = c; continue; }
    const alt = c.replace(/StateCode(__s)?$/, 'State$1').replace(/CountryCode(__s)?$/, 'Country$1');
    if (alt !== c && have.has(alt)) { plan[c] = alt; continue; }
    console.log(`   note: ${obj}.${c} doesn't exist in this org; skipped`);
  }
  return rows.map(r => {
    const o = {};
    for (const [c, t] of Object.entries(plan)) o[t] = (t !== c && /Country(__s)?$/.test(t) && r[c] === 'US') ? 'United States' : r[c];
    return o;
  });
}
const maps = {};

const accR = adapt('Account', acc).map(r => ({ ...r, RecordTypeId: rt.Account }));
bulk('upsert', 'Account', accR, colsOf(accR));
maps.Account = keyMap('Account');

const conR = adapt('Contact', resolve(con, maps)).map(r => ({ ...r, RecordTypeId: rt.Contact }));
bulk('upsert', 'Contact', conR, colsOf(conR));
maps.Contact = keyMap('Contact');

const oppR = adapt('Opportunity', resolve(opp, maps)).map(r => ({ ...r, RecordTypeId: rt.Opportunity }));
bulk('upsert', 'Opportunity', oppR, colsOf(oppR));
maps.Opportunity = keyMap('Opportunity');

// Contact roles: replace the demo set; blank any role value the org doesn't have.
const desc = JSON.parse(sf('sobject describe --sobject OpportunityContactRole'));
const roles = new Set((desc.result.fields.find(f => f.name === 'Role')?.picklistValues || []).filter(p => p.active).map(p => p.value));
const missing = new Set();
const ocrR = resolve(ocr, maps).map(r => { if (r.Role && !roles.has(r.Role)) { missing.add(r.Role); r.Role = ''; } return r; });
deleteWhere('OpportunityContactRole', `Opportunity.RPDemo_Key__c LIKE '${PREFIX}%'`);
bulk('insert', 'OpportunityContactRole', ocrR, colsOf(ocrR));
if (missing.size) console.log(`   note: contact role values not in this org were left blank: ${[...missing].join(', ')}`);

// Activities: replace the demo set (activity keys can't be upserted).
deleteWhere('Task', `RPDemo_Key__c LIKE '${PREFIX}%'`);
deleteWhere('Event', `RPDemo_Key__c LIKE '${PREFIX}%'`);
const tR = adapt('Task', resolve(tsk, maps)); bulk('insert', 'Task', tR, colsOf(tR));
const eR = adapt('Event', resolve(evt, maps)); bulk('insert', 'Event', eR, colsOf(eR));

// Verify
console.log('\nVerification (records in the org with a construction key):');
const checks = [['Account', acc.length], ['Contact', con.length], ['Opportunity', opp.length], ['Task', tsk.length], ['Event', evt.length]];
for (const [obj, expected] of checks) {
  const n = Object.keys(keyMap(obj)).length;
  console.log(`   ${obj.padEnd(12)} ${String(n).padStart(4)} of ${expected}${n === expected ? '' : '   <-- MISMATCH'}`);
}
const nOcr = query(`SELECT Id FROM OpportunityContactRole WHERE Opportunity.RPDemo_Key__c LIKE '${PREFIX}%'`).length;
console.log(`   ${'ContactRole'.padEnd(12)} ${String(nOcr).padStart(4)} of ${ocr.length}${nOcr === ocr.length ? '' : '   <-- MISMATCH'}`);
console.log('\nDone.');

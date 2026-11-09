#!/usr/bin/env node
// Loads the Max Trans sample records into an org where the restorable package is deployed.
// Safe to rerun: upserts on the legacy External_ID__c.
//   node archive/max-trans/restorable/data/load-sample.js <org-alias>
'use strict';
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const ORG = process.argv[2];
if (!ORG) { console.error('Usage: node load-sample.js <org-alias>'); process.exit(1); }
const DIR = __dirname;
const TMP = path.resolve(DIR, '../../../../.tmp/restore/max-trans/load'); fs.mkdirSync(TMP, { recursive: true });

function parseCsv(text) {
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; } else if (c !== '\r') f += c;
  }
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  const head = rows.shift();
  return rows.filter(r => r.length > 1).map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
}
const EOL = process.platform === 'win32' ? '\r\n' : '\n';
const toCsv = (recs, cols) => [cols.join(','), ...recs.map(r => cols.map(c => '"' + String(r[c] ?? '').replace(/"/g, '""') + '"').join(','))].join(EOL) + EOL;
function sf(args) {
  try { return execSync(`sf ${args} --target-org ${ORG} --json`, { encoding: 'utf8', maxBuffer: 1 << 26, stdio: ['ignore', 'pipe', 'pipe'] }); }
  catch (e) { return e.stdout || '{}'; }
}
function query(soql) { const f = path.join(TMP, 'q.soql'); fs.writeFileSync(f, soql); return JSON.parse(sf(`data query --file "${f}"`)).result?.records || []; }
const read = n => parseCsv(fs.readFileSync(path.join(DIR, n), 'utf8'));
// State/Country columns adapt to orgs with or without state and country picklists.
function adapt(obj, rows) {
  const have = new Set(JSON.parse(sf(`sobject describe --sobject ${obj}`)).result.fields.map(f => f.name));
  const keep = Object.keys(rows[0]).filter(c => {
    if (c.includes('.')) return true;
    if (have.has(c)) return true;
    console.log(`   note: ${obj}.${c} not in this org; skipped`); return false;
  });
  return rows.map(r => Object.fromEntries(keep.map(c => [c, r[c]])));
}
function upsert(obj, rows) {
  if (!rows.length) return;
  const f = path.join(TMP, `${obj}.csv`); fs.writeFileSync(f, toCsv(rows, Object.keys(rows[0])));
  const out = sf(`data upsert bulk --sobject ${obj} --file "${f}" --external-id External_ID__c --wait 15`);
  let j = {}; try { j = JSON.parse(out); } catch {}
  const info = j.result?.jobInfo || j.result || {};
  const failed = Number(info.numberRecordsFailed || 0), processed = Number(info.numberRecordsProcessed || rows.length);
  console.log(`   upsert ${obj.padEnd(16)} ${rows.length} sent, ${processed - failed} ok, ${failed} failed`);
  if (j.status !== 0 || failed) {
    console.log('   ' + (j.message || ''));
    const id = info.id || j.result?.jobId || j.data?.jobId;
    if (id) console.log(sf(`data bulk results --job-id ${id}`).slice(0, 3000));
  }
}

const rt = {};
for (const r of query("SELECT Id, SobjectType FROM RecordType WHERE DeveloperName LIKE 'Max_Trans_%'")) rt[r.SobjectType] = r.Id;
for (const o of ['Account', 'Contact', 'Lead', 'Opportunity']) if (!rt[o]) { console.error(`Max Trans record type not found on ${o}. Run restore.sh first.`); process.exit(1); }
const pool = query("SELECT Id FROM Group WHERE Type = 'Queue' AND DeveloperName = 'Prospect_Pool'")[0]?.Id;
console.log(`Loading Max Trans sample records into ${ORG}...`);
upsert('Account', adapt('Account', read('01_Account.csv')).map(r => ({ ...r, RecordTypeId: rt.Account })));
upsert('Contact', adapt('Contact', read('02_Contact.csv')).map(r => ({ ...r, RecordTypeId: rt.Contact })));
const me = JSON.parse(sf('org display')).result?.username;
const meId = me ? query(`SELECT Id FROM User WHERE Username = '${me}'`)[0]?.Id : '';
const owners = read('03_Lead.csv').map(r => (r.Owner === 'QUEUE' && pool) ? pool : meId);
upsert('Lead', adapt('Lead', read('03_Lead.csv').map(({ Owner, ...r }) => r))
  .map((r, i) => ({ ...r, OwnerId: owners[i], RecordTypeId: rt.Lead })));
upsert('Opportunity', adapt('Opportunity', read('04_Opportunity.csv')).map(r => ({ ...r, RecordTypeId: rt.Opportunity })));
upsert('McLeod_Order__c', read('05_McLeod_Order__c.csv'));
const n = o => query(`SELECT Id FROM ${o} WHERE External_ID__c LIKE 'MT%'`).length;
console.log(`\nIn the org: ${n('Account')} account, ${n('Contact')} contacts, ${n('Lead')} leads, ${n('Opportunity')} RFP, ${n('McLeod_Order__c')} McLeod Orders (expected 1, 3, 4, 1, 147)`);

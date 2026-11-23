#!/usr/bin/env node
// Loads the Camosy pursuits (and their accounts; no people) into an org where the restorable
// Camosy package is deployed. Safe to rerun: upserts on External_ID__c.
//   node archive/camosy/restorable/data/load-sample.js <org-alias>
'use strict';
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const ORG = process.argv[2];
if (!ORG) { console.error('Usage: node load-sample.js <org-alias>'); process.exit(1); }
const DIR = __dirname, TMP = path.join(DIR, '.tmp'); fs.mkdirSync(TMP, { recursive: true });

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
function adapt(obj, rows) {
  const have = new Set(JSON.parse(sf(`sobject describe --sobject ${obj}`)).result.fields.map(f => f.name));
  const plan = {};
  for (const c of Object.keys(rows[0])) {
    if (c.includes('.') || have.has(c)) { plan[c] = c; continue; }
    const alt = c.replace(/StateCode(__s)?$/, 'State$1').replace(/CountryCode(__s)?$/, 'Country$1');
    if (alt !== c && have.has(alt)) plan[c] = alt; else console.log(`   note: ${obj}.${c} not in this org; skipped`);
  }
  return rows.map(r => Object.fromEntries(Object.entries(plan).map(([c, t]) => [t, (t !== c && /Country(__s)?$/.test(t) && r[c] === 'US') ? 'United States' : r[c]])));
}
function upsert(obj, rows) {
  const f = path.join(TMP, `${obj}.csv`); fs.writeFileSync(f, toCsv(rows, Object.keys(rows[0])));
  const out = sf(`data upsert bulk --sobject ${obj} --file "${f}" --external-id External_ID__c --wait 15`);
  let j = {}; try { j = JSON.parse(out); } catch {}
  const info = j.result?.jobInfo || j.result || {};
  const failed = Number(info.numberRecordsFailed || 0), processed = Number(info.numberRecordsProcessed || 0);
  console.log(`   upsert ${obj.padEnd(12)} ${rows.length} sent, ${processed - failed} ok, ${failed} failed`);
  if (j.status !== 0 || failed || processed === 0) {
    console.log(`   --- ${obj} details ---`);
    console.log('   ' + (j.message || '') );
    const id = info.id || j.result?.jobId || j.data?.jobId;
    if (id) {
      const r = sf(`data bulk results --job-id ${id}`);
      console.log(r.slice(0, 3000));
    } else console.log(out.slice(0, 3000));
  }
}

const rt = {};
for (const r of query("SELECT Id, SobjectType FROM RecordType WHERE DeveloperName IN ('Camosey_Account_Record','Camosey_Contruction_Record')")) rt[r.SobjectType] = r.Id;
if (!rt.Account || !rt.Opportunity) { console.error('Camosy record types not found. Run restore.sh first.'); process.exit(1); }
console.log(`Loading Camosy sample records into ${ORG}...`);
upsert('Account', adapt('Account', parseCsv(fs.readFileSync(path.join(DIR, '01_Account.csv'), 'utf8'))).map(r => ({ ...r, RecordTypeId: rt.Account })));
upsert('Opportunity', adapt('Opportunity', parseCsv(fs.readFileSync(path.join(DIR, '02_Opportunity.csv'), 'utf8'))).map(r => ({ ...r, RecordTypeId: rt.Opportunity })));
const expected = parseCsv(fs.readFileSync(path.join(DIR, '02_Opportunity.csv'), 'utf8')).length;
const n = query("SELECT Id FROM Opportunity WHERE RecordType.DeveloperName = 'Camosey_Contruction_Record'").length;
console.log(`\nCamosy opportunities in the org: ${n} (expected ${expected})`);
if (n >= expected) fs.rmSync(TMP, { recursive: true, force: true }); else { console.log(`(kept ${TMP} for troubleshooting)`); process.exit(1); }

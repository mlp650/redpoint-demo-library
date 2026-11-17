#!/usr/bin/env node
// Shared demo data loader (RPDemo). Works for any demo folder that has data/load-plan.json.
//
//   node scripts/load.js <demo-folder> <org-alias> --check   validate the files offline, touches nothing
//   node scripts/load.js <demo-folder> <org-alias>           load (safe to rerun: upserts by RPDemo key)
//   node scripts/load.js <demo-folder> <org-alias> --reset   delete this demo's records
//
// Data files store dates relative to the load day ("D+14", "D-30", "D+3T15:00:00Z"), relationships as
// RPDemo keys ("Field@Object" columns), record types by developer name, and owners by user alias
// ("OwnerId@User") or by queue developer name ("OwnerId@Queue"; blank = the user running the load).
// Nothing org-specific lives in the files.
'use strict';
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const [FOLDER_ARG, ORG, MODE = ''] = process.argv.slice(2);
if (!FOLDER_ARG || !ORG || ORG.startsWith('--')) {
  console.error('Usage: node scripts/load.js <demo-folder> <org-alias> [--check|--reset]');
  process.exit(1);
}
const ROOT = path.resolve(__dirname, '..');
const DEMO = path.resolve(ROOT, FOLDER_ARG);
const DATA = path.join(DEMO, 'data');
const die = msg => { console.error(`\nLOAD STOPPED: ${msg}`); process.exit(1); };
if (!fs.existsSync(path.join(DATA, 'load-plan.json'))) die(`no data/load-plan.json in ${FOLDER_ARG}`);
const plan = JSON.parse(fs.readFileSync(path.join(DATA, 'load-plan.json'), 'utf8'));
const PREFIX = plan.keyPrefix || die('load-plan.json needs a keyPrefix');
// Temporary files live outside every package folder (a stray file inside one once broke a deploy).
const TMP = path.join(ROOT, '.tmp', 'load', path.basename(DEMO));
fs.mkdirSync(TMP, { recursive: true });
const where = s => (s.replaceWhere || "RPDemo_Key__c LIKE '{prefix}%'").replace(/\{prefix\}/g, PREFIX);

// ---------- CSV ----------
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
  const head = rows.shift() || [];
  return rows.filter(r => r.length > 1 || r[0] !== '').map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
}
function toCsv(records, cols) {
  const esc = v => '"' + String(v ?? '').replace(/"/g, '""') + '"';
  // Salesforce CLI bulk jobs expect CRLF line endings on Windows and LF elsewhere.
  const EOL = process.platform === 'win32' ? '\r\n' : '\n';
  return [cols.join(','), ...records.map(r => cols.map(c => esc(r[c])).join(','))].join(EOL) + EOL;
}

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

const steps = plan.steps.map(s => {
  const file = path.join(DATA, s.file);
  if (!fs.existsSync(file)) die(`missing data file ${s.file}`);
  return { ...s, rows: parseCsv(fs.readFileSync(file, 'utf8')).map(shiftAll) };
});

// ---------- offline check: counts, broken keys, sample dates ----------
function offlineCheck() {
  const keysByObject = {};
  for (const s of steps) {
    if (!s.rows[0] || !('RPDemo_Key__c' in s.rows[0])) continue;
    keysByObject[s.object] = keysByObject[s.object] || new Set();
    for (const r of s.rows) keysByObject[s.object].add(r.RPDemo_Key__c);
  }
  let problems = 0;
  for (const s of steps) {
    const dupes = new Set(); const seen = new Set();
    for (const r of s.rows) { if (r.RPDemo_Key__c) { if (seen.has(r.RPDemo_Key__c)) dupes.add(r.RPDemo_Key__c); seen.add(r.RPDemo_Key__c); } }
    if (dupes.size) { problems++; console.log(`   ${s.file}: duplicate keys ${[...dupes].slice(0, 5).join(', ')}`); }
    for (const col of Object.keys(s.rows[0] || {})) {
      if (!col.includes('@')) continue;
      const obj = col.split('@')[1];
      if (['RecordType', 'User', 'Queue', 'Pricebook2'].includes(obj) && !keysByObject[obj]) continue;
      const broken = s.rows.filter(r => {
        const v = r[col]; if (!v || (obj === 'Pricebook2' && v === 'STANDARD')) return false;
        if (!obj) { const [o, k] = v.split(':'); return !(keysByObject[o] && keysByObject[o].has(k)); }
        return !(keysByObject[obj] && keysByObject[obj].has(v));
      });
      if (broken.length) { problems++; console.log(`   ${s.file}: ${broken.length} rows point at keys that don't exist (${col})`); }
    }
  }
  return problems;
}

if (MODE === '--check') {
  console.log(`Checking ${FOLDER_ARG} data files (nothing is sent to Salesforce):`);
  for (const s of steps) console.log(`   ${s.file.padEnd(34)} ${String(s.rows.length).padStart(5)} rows -> ${s.object}`);
  for (const c of plan.check || []) {
    const s = steps.find(x => x.file === c.file);
    const r = s && s.rows.find(x => Object.entries(c.match).every(([k, v]) => String(x[k] || '').includes(v)));
    console.log(`   ${c.label}: ${r ? c.fields.map(f => `${f} ${r[f]}`).join(', ') : 'NOT FOUND'}`);
  }
  const problems = offlineCheck();
  console.log(problems ? `\n${problems} problem(s) found. Fix the files before loading.` : '\nAll keys resolve. Files are ready to load.');
  process.exit(problems ? 1 : 0);
}

// ---------- Salesforce helpers ----------
function sf(args, allowFail = false, cwd = undefined) {
  try {
    return execSync(`sf ${args} --target-org ${ORG} --json`, { encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'pipe'], cwd });
  } catch (e) {
    if (allowFail) return e.stdout || '';
    die(`command failed: sf ${args}\n${e.stdout || ''}${e.stderr || ''}`);
  }
}
function query(soql) {
  const f = path.join(TMP, 'q.soql'); fs.writeFileSync(f, soql);
  return JSON.parse(sf(`data query --file "${f}"`)).result.records;
}
function count(obj, filter) {
  const f = path.join(TMP, 'q.soql'); fs.writeFileSync(f, `SELECT COUNT() FROM ${obj} WHERE ${filter}`);
  return JSON.parse(sf(`data query --file "${f}"`)).result.totalSize;
}
function keyMap(obj) {
  const m = {};
  for (const r of query(`SELECT Id, RPDemo_Key__c FROM ${obj} WHERE RPDemo_Key__c LIKE '${PREFIX}%'`)) m[r.RPDemo_Key__c] = r.Id;
  return m;
}
function showFailures(jobId) {
  if (!jobId) return;
  sf(`data bulk results --job-id ${jobId}`, true, TMP);
  const f = fs.readdirSync(TMP).find(n => n.includes(jobId) && /fail/i.test(n));
  if (!f) { console.log(`     (see job ${jobId} in Setup > Bulk Data Load Jobs for the errors)`); return; }
  const lines = fs.readFileSync(path.join(TMP, f), 'utf8').split(/\r?\n/).filter(Boolean);
  const rows = parseCsv(lines.join('\n'));
  const errs = {};
  for (const r of rows) { const e = r.sf__Error || r.Error || JSON.stringify(r).slice(0, 120); errs[e] = (errs[e] || 0) + 1; }
  for (const [e, n] of Object.entries(errs).slice(0, 5)) console.log(`     ${n} x ${e}`);
}
function bulk(kind, obj, records, cols) {
  if (!records.length) return;
  const f = path.join(TMP, `${obj}.csv`); fs.writeFileSync(f, toCsv(records, cols));
  const cmd = kind === 'upsert' ? `data upsert bulk --sobject ${obj} --file "${f}" --external-id RPDemo_Key__c --wait 30`
    : kind === 'insert' ? `data import bulk --sobject ${obj} --file "${f}" --wait 30`
    : `data delete bulk --sobject ${obj} --file "${f}" --wait 30`;
  const out = sf(cmd, true);
  let failed = null; let jobId = null;
  try {
    const j = JSON.parse(out);
    failed = j.result?.jobInfo?.numberRecordsFailed ?? j.result?.numberRecordsFailed ?? j.result?.failedRecords ?? j.result?.numberFailedRecords ?? null;
    jobId = j.result?.jobInfo?.id ?? j.result?.jobId ?? j.result?.id ?? null;
    if (j.status && j.status !== 0) {
      // A partly failed job comes back as an error: pull the failed count and job id out of it.
      const m = /failed to process (\d+) records?/i.exec(j.message || '');
      if (m) failed = Number(m[1]);
      jobId = jobId || j.data?.jobId || j.data?.id || (/(750[A-Za-z0-9]{12,15})/.exec(out) || [])[1] || null;
      if (!m) console.log(`   ! ${obj} ${kind}: ${j.message || 'see message above'}`);
    }
  } catch { /* fall through */ }
  const ok = failed == null ? '?' : records.length - Number(failed);
  console.log(`   ${kind.padEnd(6)} ${obj.padEnd(26)} ${records.length} sent, ${ok} ok${failed ? `, ${failed} FAILED` : ''}`);
  if (failed) showFailures(jobId);
}
function deleteWhere(obj, filter) {
  const ids = query(`SELECT Id FROM ${obj} WHERE ${filter}`).map(r => ({ Id: r.Id }));
  if (ids.length) bulk('delete', obj, ids, ['Id']);
}

// ---------- notes (ContentNote) through the REST API ----------
let auth = null;
function getAuth() {
  if (!auth) {
    // The CLI only reveals the session token with --verbose.
    const r = JSON.parse(sf('org display --verbose')).result;
    auth = { token: r.accessToken, url: r.instanceUrl };
    if (!auth.token || !auth.url) die('could not read the session for the REST API (sf org display --verbose)');
  }
  return auth;
}
async function rest(method, pathPart, body) {
  if (typeof fetch !== 'function') die('this Node.js is too old for notes (needs version 18 or later)');
  const { token, url } = getAuth();
  const res = await fetch(`${url}/services/data/v62.0${pathPart}`, { method, headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  const text = await res.text();
  if (!res.ok) die(`REST ${method} ${pathPart} failed: ${res.status} ${text.slice(0, 300)}`);
  return text ? JSON.parse(text) : null;
}
const chunk = (a, n) => Array.from({ length: Math.ceil(a.length / n) }, (_, i) => a.slice(i * n, i * n + n));
function linkedNoteIds(entityIds) {
  const ids = new Set();
  for (const c of chunk([...new Set(entityIds)], 100)) {
    for (const r of query(`SELECT ContentDocumentId FROM ContentDocumentLink WHERE LinkedEntityId IN ('${c.join("','")}') AND ContentDocument.FileType = 'SNOTE'`)) ids.add(r.ContentDocumentId);
  }
  return [...ids];
}
async function deleteDocs(ids) {
  for (const c of chunk(ids, 200)) await rest('DELETE', `/composite/sobjects?ids=${c.join(',')}&allOrNone=false`);
}
const htmlEsc = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
async function loadNotes(s, rows) {
  const links = rows.map(r => r.LinkedEntityId).filter(Boolean);
  const old = linkedNoteIds(links);
  if (old.length) { await deleteDocs(old); console.log(`   delete ContentNote                ${old.length} sent`); }
  let ok = 0; let failed = 0;
  for (const c of chunk(rows.filter(r => r.LinkedEntityId), 200)) {
    const made = await rest('POST', '/composite/sobjects', { allOrNone: false, records: c.map(r => ({ attributes: { type: 'ContentNote' }, Title: r.Title,
      Content: Buffer.from(`<p>${htmlEsc(r.Body)}</p>`).toString('base64') })) });
    const linksToMake = [];
    made.forEach((m, i) => { if (m.success) linksToMake.push({ attributes: { type: 'ContentDocumentLink' }, ContentDocumentId: m.id, LinkedEntityId: c[i].LinkedEntityId, ShareType: 'I', Visibility: 'AllUsers' }); else failed++; });
    const linked = await rest('POST', '/composite/sobjects', { allOrNone: false, records: linksToMake });
    linked.forEach(l => { if (l.success) ok++; else { failed++; if (failed < 4) console.log(`     ${JSON.stringify(l.errors).slice(0, 200)}`); } });
  }
  console.log(`   insert ContentNote                ${rows.length} sent, ${ok} ok${failed ? `, ${failed} FAILED` : ''}`);
  s.noteLinks = links;
}

if (MODE === '--reset') {
  console.log(`Deleting ${FOLDER_ARG} demo records from ${ORG}...`);
  (async () => {
    for (const s of [...steps].reverse()) {
      if (s.mode === 'notes') {
        const accts = query(`SELECT Id FROM Account WHERE RPDemo_Key__c LIKE '${PREFIX}%'`).map(r => r.Id);
        const ids = linkedNoteIds(accts); if (ids.length) await deleteDocs(ids);
        console.log(`   delete ContentNote                ${ids.length} sent`);
      } else deleteWhere(s.object, where(s));
    }
    console.log('Reset complete.');
    process.exit(0);
  })().catch(e => die(e.stack || String(e)));
}

// ---------- load ----------
(async () => {
console.log(`Loading ${FOLDER_ARG} demo data into ${ORG}...`);

// Record types by developer name: a step-wide default ("recordType") or per row ("RecordTypeId@RecordType").
const rtNames = new Set();
for (const s of steps) {
  if (s.recordType) rtNames.add(s.recordType);
  for (const r of s.rows) if (r['RecordTypeId@RecordType']) rtNames.add(r['RecordTypeId@RecordType']);
}
const rt = {};
if (rtNames.size) {
  for (const r of query(`SELECT Id, SobjectType, DeveloperName FROM RecordType WHERE DeveloperName IN ('${[...rtNames].join("','")}')`)) rt[`${r.SobjectType}.${r.DeveloperName}`] = r.Id;
}
for (const s of steps) if (s.recordType && !rt[`${s.object}.${s.recordType}`]) die(`record type ${s.recordType} not found on ${s.object}. Deploy the metadata first.`);

// Users by alias ("OwnerId@User" = "rep-1"); load-plan.json maps aliases to user names in this org.
// Anyone not found falls back to the user running the load.
const maps = { User: {} };
const me = JSON.parse(sf('org display')).result.username;
const meId = query(`SELECT Id FROM User WHERE Username = '${me}'`)[0].Id;
const userNames = Object.values(plan.users || {});
const byName = {};
if (userNames.length) for (const u of query(`SELECT Id, Name FROM User WHERE IsActive = true AND Name IN ('${userNames.map(n => n.replace(/'/g, "\\'")).join("','")}')`)) byName[u.Name] = u.Id;
for (const [alias, name] of Object.entries(plan.users || {})) {
  maps.User[alias] = byName[name] || meId;
  if (!byName[name]) console.log(`   note: user "${name}" (${alias}) not found; using ${me}`);
}

// Queues by developer name ("OwnerId@Queue" = "Prospect_Pool_RPDemo"). A queue the org doesn't have falls back to the user running the load.
const queues = {};
function queueId(name) {
  if (!(name in queues)) {
    const q = query(`SELECT Id FROM Group WHERE Type = 'Queue' AND DeveloperName = '${name.replace(/'/g, "\\'")}'`)[0];
    queues[name] = q ? q.Id : meId;
    if (!q) console.log(`   note: queue "${name}" not found; using ${me}`);
  }
  return queues[name];
}

let unresolved = 0;
function resolve(s) {
  return s.rows.map(r => {
    const out = {};
    for (const [k, v] of Object.entries(r)) {
      if (!k.includes('@')) { out[k] = v; continue; }
      const [field, obj] = k.split('@');
      let id = '';
      if (!v) id = '';
      else if (obj === 'RecordType') id = rt[`${s.object}.${v}`] || '';
      else if (obj === 'User') id = maps.User[v] || meId;
      else if (obj === 'Queue') id = queueId(v);
      else if (obj === 'Pricebook2' && v === 'STANDARD') id = maps.StandardPricebook || (maps.StandardPricebook = query('SELECT Id FROM Pricebook2 WHERE IsStandard = true')[0].Id);
      else if (!obj) { const [o, key] = v.split(':'); id = (maps[o] || {})[key] || ''; }
      else id = (maps[obj] || {})[v] || '';
      if (v && !id) unresolved++;
      out[field] = id;
    }
    if (s.recordType) out.RecordTypeId = rt[`${s.object}.${s.recordType}`];
    return out;
  });
}

// Orgs differ: some have State/Country picklists (BillingStateCode), some only text fields (BillingState).
const describeCache = {};
function describe(obj) {
  if (!describeCache[obj]) describeCache[obj] = JSON.parse(sf(`sobject describe --sobject ${obj}`)).result.fields;
  return describeCache[obj];
}
function adapt(obj, rows) {
  if (!rows.length) return rows;
  const have = new Set(describe(obj).map(f => f.name));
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
// Picklist values the org doesn't have (e.g. contact roles) are blanked instead of failing the record.
function guardPicklists(obj, rows, fields) {
  for (const fName of fields || []) {
    const def = describe(obj).find(f => f.name === fName);
    const ok = new Set((def?.picklistValues || []).filter(p => p.active).map(p => p.value));
    const missing = new Set();
    for (const r of rows) if (r[fName] && !ok.has(r[fName])) { missing.add(r[fName]); r[fName] = ''; }
    if (missing.size) console.log(`   note: ${obj}.${fName} values not in this org were left blank: ${[...missing].join(', ')}`);
  }
  return rows;
}

for (const s of steps) {
  if (!s.rows.length) continue;
  if (s.mode === 'notes') { await loadNotes(s, resolve(s)); continue; }
  const rows = guardPicklists(s.object, adapt(s.object, resolve(s)), s.blankUnknownPicklists);
  const cols = Object.keys(rows[0]);
  if (s.mode === 'upsert') {
    // Fields like a quote's opportunity or a master-detail parent can be set on create but not changed,
    // so rows that already exist (a rerun) go in a second job without them.
    const existing = keyMap(s.object);
    const locked = new Set(describe(s.object).filter(f => f.createable && !f.updateable).map(f => f.name));
    const fresh = rows.filter(r => !existing[r.RPDemo_Key__c]);
    const old = rows.filter(r => existing[r.RPDemo_Key__c]);
    bulk('upsert', s.object, fresh, cols);
    const updCols = cols.filter(c => !locked.has(c));
    bulk('upsert', s.object, old.map(r => Object.fromEntries(updCols.map(c => [c, r[c]]))), updCols);
    maps[s.object] = keyMap(s.object);
  } else if (s.mode === 'replace') {
    deleteWhere(s.object, where(s));
    bulk('insert', s.object, rows, cols);
  } else die(`unknown mode "${s.mode}" for ${s.file}`);
}
if (unresolved) console.log(`   note: ${unresolved} lookups could not be resolved and were left blank`);

console.log('\nVerification (records in the org for this demo):');
let mismatch = 0;
// Two files can load the same object (customers, then their locations under them). The org count covers both, so
// steps that count the same records are checked together against their combined rows.
const checks = [];
for (const s of steps) {
  const key = s.mode === 'notes' ? null : `${s.object}|${where(s)}`;
  const same = key && checks.find(c => c.key === key);
  if (same) same.want += s.rows.length; else checks.push({ key, s, want: s.rows.length });
}
for (const { s, want } of checks) {
  const n = s.mode === 'notes' ? linkedNoteIds(s.noteLinks || []).length : count(s.object, where(s));
  if (n !== want) mismatch++;
  console.log(`   ${s.object.padEnd(26)} ${String(n).padStart(5)} of ${want}${n === want ? '' : '   <-- MISMATCH'}`);
}
console.log(mismatch ? '\nDone, with mismatches. Scroll up for the errors.' : '\nDone. Everything loaded.');
process.exit(mismatch ? 1 : 0);
})().catch(e => die(e.stack || String(e)));

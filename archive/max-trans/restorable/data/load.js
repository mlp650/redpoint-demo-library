#!/usr/bin/env node
// Loads the full Max Trans data set (archive/max-trans/data) into an org where the restorable package is deployed.
// Dates are shifted so the load day plays the part of the demo day (Oct 14, 2026); every relative view
// ("due in 3 days", "90 days since contact") reads the way it did in the live demo.
// Safe to rerun: records upsert on the legacy External_ID__c; activities are replaced.
//   node archive/max-trans/restorable/data/load.js <org-alias>
'use strict';
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const ORG = process.argv[2];
if (!ORG) { console.error('Usage: node load.js <org-alias>'); process.exit(1); }
const SRC = path.resolve(__dirname, '../../data');
const TMP = path.resolve(__dirname, '../../../../.tmp/restore/max-trans/load'); fs.mkdirSync(TMP, { recursive: true });
const DEMO_DAY = Date.UTC(2026, 9, 14);
const now = new Date(), today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
const SHIFT = Math.round((today - DEMO_DAY) / 86400000);

function parseCsv(text) {
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; } else if (c !== '\r') f += c;
  }
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  const head = rows.shift() || [];
  return rows.filter(r => r.length > 1).map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
}
const read = n => fs.existsSync(path.join(SRC, n)) ? parseCsv(fs.readFileSync(path.join(SRC, n), 'utf8')) : (console.log(`   note: ${n} not found; skipped`), []);
const EOL = process.platform === 'win32' ? '\r\n' : '\n';
const toCsv = (recs, cols) => [cols.join(','), ...recs.map(r => cols.map(c => '"' + String(r[c] ?? '').replace(/"/g, '""') + '"').join(','))].join(EOL) + EOL;
function sf(args) {
  try { return execSync(`sf ${args} --target-org ${ORG} --json`, { encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'pipe'] }); }
  catch (e) { return e.stdout || '{}'; }
}
function query(soql) { const f = path.join(TMP, 'q.soql'); fs.writeFileSync(f, soql); return JSON.parse(sf(`data query --file "${f}"`)).result?.records || []; }
const day = d => { if (!d) return ''; const t = Date.parse(d.slice(0, 10) + 'T00:00:00Z') + SHIFT * 86400000; return new Date(t).toISOString().slice(0, 10); };
const dt = d => { if (!d) return ''; return new Date(Date.parse(d.replace(/\+0000$/, 'Z')) + SHIFT * 86400000).toISOString(); };
const pick = (r, cols) => Object.fromEntries(cols.map(c => [c, r[c] ?? '']));
const have = {};
function fieldsOf(obj) { return have[obj] ||= new Set(JSON.parse(sf(`sobject describe --sobject ${obj}`)).result?.fields?.map(f => f.name) || []); }
function bulk(op, obj, rows, ext) {
  rows = rows.slice();
  if (!rows.length) return;
  const known = fieldsOf(obj);
  // Orgs with State and Country picklists take codes: IL -> BillingStateCode, USA -> US
  for (const c of ['BillingState', 'BillingCountry', 'MailingState', 'MailingCountry', 'State', 'Country']) {
    const code = c + 'Code';
    if (c in rows[0] && known.has(code)) rows = rows.map(({ [c]: v, ...r }) => ({ ...r, [code]: /^(USA|United States|US)$/i.test(v) ? 'US' : v }));
  }
  const cols = Object.keys(rows[0]).filter(c => c.includes('.') || known.has(c));
  Object.keys(rows[0]).filter(c => !cols.includes(c)).forEach(c => console.log(`   note: ${obj}.${c} not in this org; skipped`));
  const f = path.join(TMP, `${op}-${obj}.csv`); fs.writeFileSync(f, toCsv(rows, cols));
  const cmd = op === 'upsert' ? `data upsert bulk --sobject ${obj} --file "${f}" --external-id ${ext} --wait 30`
    : op === 'insert' ? `data import bulk --sobject ${obj} --file "${f}" --wait 30`
    : `data delete bulk --sobject ${obj} --file "${f}" --wait 30`;
  let j = {}; try { j = JSON.parse(sf(cmd)); } catch {}
  const info = j.result?.jobInfo || j.result || j.data?.jobInfo || j.data || {};
  // When some rows fail the CLI reports an error instead of a result, and the count is only in its message
  const said = /failed to process (\d+) record/.exec(j.message || '');
  const failed = Number(info.failedRecords ?? info.numberRecordsFailed ?? (said ? said[1] : 0)), processed = Number(info.processedRecords ?? info.numberRecordsProcessed ?? rows.length);
  console.log(`   ${op.padEnd(6)} ${obj.padEnd(16)} ${String(rows.length).padStart(4)} sent, ${processed - failed} ok, ${failed} failed`);
  if (j.status !== 0 || failed) {
    if (j.message) console.log('   ' + j.message);
    const id = info.id || j.result?.jobId || j.data?.jobId;
    if (id) { const res = sf(`data bulk results --job-id ${id}`); let fp; try { fp = JSON.parse(res).result?.failedFilePath; } catch {}
      console.log(fp ? `   failed rows and reasons: ${fp} (in the folder you ran from)` : res.slice(0, 2500)); }
  }
}
const idsBy = (obj) => Object.fromEntries(query(`SELECT Id, External_ID__c FROM ${obj} WHERE External_ID__c LIKE 'MT%'`).map(r => [r.External_ID__c, r.Id]));
const uniq = (rows) => [...new Map(rows.map(r => [r.Id, r])).values()];

console.log(`Loading Max Trans into ${ORG}: dates shifted ${SHIFT} days so today plays Oct 14, 2026 (demo day)`);
const rt = {};
for (const r of query("SELECT Id, SobjectType FROM RecordType WHERE DeveloperName LIKE 'Max_Trans_%'")) rt[r.SobjectType] = r.Id;
for (const o of ['Account', 'Contact', 'Lead', 'Opportunity']) if (!rt[o]) { console.error(`Max Trans record type not found on ${o}. Run restore.sh first.`); process.exit(1); }
const pool = query("SELECT Id FROM Group WHERE Type = 'Queue' AND DeveloperName = 'Prospect_Pool'")[0]?.Id;
const me = JSON.parse(sf('org display')).result?.username;
const meId = me ? query(`SELECT Id FROM User WHERE Username = '${me}'`)[0]?.Id : '';

// Old-org Id -> legacy key, so lookups and activities can be re-pointed at the new records
const A = read('01_accounts.csv').filter(r => r.External_ID__c), // rows without a legacy key were scratch records (e.g. TEST DELETE)
      C = uniq([...read('02_contacts.csv'), ...read('02b_contacts_on_accounts.csv')]);
const L = read('03_leads.csv'), O = read('04_opportunities.csv'), Q = read('05_quotes.csv'), M = read('07_mcleod_orders.csv');
C.forEach(c => { if (!c.External_ID__c) c.External_ID__c = 'MT-CON-X' + c.Id.slice(-6); });
const key = {}; for (const r of [...A, ...C, ...L, ...O, ...Q]) key[r.Id] = r.External_ID__c;

console.log('1/4  Accounts, contacts, leads, RFPs');
const accCols = ['External_ID__c', 'Name', 'Type', 'Industry', 'Phone', 'Website', 'BillingStreet', 'BillingCity', 'BillingState', 'BillingPostalCode', 'BillingCountry', 'Description',
  'External_ID_Number__c', 'CompanyType__c', 'Current_Month_Gross_Margin__c', 'Year_to_Date_Gross_Margin__c', 'Last_Load_Date__c', 'Primary_Commodity__c', 'Lane_Compatibility__c', 'Estimated_Annual_Revenue__c', 'Employee_Count__c'];
bulk('upsert', 'Account', A.map(r => ({ ...pick(r, accCols), Last_Load_Date__c: day(r.Last_Load_Date__c), RecordTypeId: rt.Account })), 'External_ID__c');
const kids = A.filter(r => r.ParentId && key[r.ParentId]);
bulk('upsert', 'Account', kids.map(r => ({ External_ID__c: r.External_ID__c, 'Parent.External_ID__c': key[r.ParentId] })), 'External_ID__c');
const conCols = ['External_ID__c', 'FirstName', 'LastName', 'Title', 'Email', 'Phone', 'MobilePhone', 'MailingStreet', 'MailingCity', 'MailingState', 'MailingPostalCode', 'Description'];
bulk('upsert', 'Contact', C.map(r => ({ ...pick(r, conCols), 'Account.External_ID__c': key[r.AccountId] || '', RecordTypeId: rt.Contact })), 'External_ID__c');
const leadCols = ['External_ID__c', 'FirstName', 'LastName', 'Company', 'Title', 'Email', 'Phone', 'LeadSource', 'Street', 'City', 'State', 'PostalCode', 'Country', 'Description',
  'Pause_Reason__c', 'Primary_Commodity__c', 'Lane_Compatibility__c', 'Estimated_Annual_Revenue__c', 'Employee_Count__c', 'Priority_Reason__c'];
bulk('upsert', 'Lead', L.map(r => ({ ...pick(r, leadCols), Status: r.Status === 'Converted' ? 'Working' : r.Status, Expected_RFP_Date__c: day(r.Expected_RFP_Date__c),
  OwnerId: r.OwnerId.startsWith('00G') && pool ? pool : meId, RecordTypeId: rt.Lead })), 'External_ID__c');
const oppCols = ['External_ID__c', 'Name', 'StageName', 'Amount', 'Probability', 'LeadSource', 'Type', 'NextStep', 'Description'];
bulk('upsert', 'Opportunity', O.map(r => ({ ...pick(r, oppCols), 'Account.External_ID__c': key[r.AccountId] || '', CloseDate: day(r.CloseDate), Bid_Due_Date__c: day(r.Bid_Due_Date__c),
  Proposal_Sent_Date__c: day(r.Proposal_Sent_Date__c), RecordTypeId: rt.Opportunity })), 'External_ID__c');

console.log('2/4  Spot quotes and McLeod Orders');
const newId = { ...idsBy('Account'), ...idsBy('Contact'), ...idsBy('Lead'), ...idsBy('Opportunity') };
const quoteCols = ['External_ID__c', 'Name', 'Status', 'Description', 'Quoted_Price__c', 'Lost_Reason__c', 'Missed_Reason__c'];
bulk('upsert', 'Quote', Q.map(r => ({ ...pick(r, quoteCols), QuoteAccountId: newId[key[r.QuoteAccountId]] || '', ContactId: newId[key[r.ContactId]] || '',
  ExpirationDate: day(r.ExpirationDate), Estimate_Date__c: day(r.Estimate_Date__c), Submitted_Date__c: day(r.Submitted_Date__c) })), 'External_ID__c');
bulk('upsert', 'McLeod_Order__c', M.map(r => ({ External_ID__c: r.External_ID__c, 'Account__r.External_ID__c': key[r.Account__c] || '', Ship_Date__c: day(r.Ship_Date__c),
  Revenue__c: r.Revenue__c, Cost__c: r.Cost__c, Origin__c: r.Origin__c, Destination__c: r.Destination__c, Team__c: r.Team__c })), 'External_ID__c');

console.log('3/4  Activities (replacing any from an earlier load)');
const T = uniq(['08_tasks_accounts.csv', '09_tasks_opportunities.csv', '10_tasks_leads.csv', '15_tasks_contacts.csv'].flatMap(read));
const E = uniq(['11_events.csv', '12_events_opportunities.csv', '13_events_leads.csv', '14_events_contacts.csv'].flatMap(read));
const mine = ids => ids.length ? ids : ['000000000000000'];
const accIds = Object.values(idsBy('Account')), oppIds = Object.values(idsBy('Opportunity')), leadIds = Object.values(idsBy('Lead')), conIds = Object.values(idsBy('Contact'));
const inList = ids => mine(ids).map(i => `'${i}'`).join(',');
for (const obj of ['Task', 'Event']) {
  const old = uniq([
    ...query(`SELECT Id FROM ${obj} WHERE WhatId IN (${inList(accIds)})`), ...query(`SELECT Id FROM ${obj} WHERE WhatId IN (${inList(oppIds)})`),
    ...query(`SELECT Id FROM ${obj} WHERE WhoId IN (${inList(leadIds)})`), ...query(`SELECT Id FROM ${obj} WHERE WhoId IN (${inList(conIds)})`)]);
  if (old.length) bulk('delete', obj, old.map(r => ({ Id: r.Id })));
}
const remap = r => ({ WhatId: newId[key[r.WhatId]] || '', WhoId: newId[key[r.WhoId]] || '' });
bulk('insert', 'Task', T.map(r => ({ Subject: r.Subject, Status: r.Status, Priority: r.Priority, ActivityDate: day(r.ActivityDate), TaskSubtype: r.TaskSubtype,
  Description: r.Description, ...remap(r) })).filter(r => r.WhatId || r.WhoId));
bulk('insert', 'Event', E.map(r => ({ Subject: r.Subject, StartDateTime: dt(r.StartDateTime), EndDateTime: dt(r.EndDateTime), Location: r.Location,
  Description: r.Description, ...remap(r) })).filter(r => r.WhatId || r.WhoId));

console.log('4/4  Check');
const n = (o, w = "External_ID__c LIKE 'MT%'") => query(`SELECT Id FROM ${o} WHERE ${w}`).length;
const counts = [['accounts', n('Account'), A.length], ['contacts', n('Contact'), C.length], ['leads', n('Lead'), L.length], ['RFPs', n('Opportunity'), O.length],
  ['quotes', n('Quote'), Q.length], ['McLeod Orders', n('McLeod_Order__c'), M.length]];
console.log('   In the org: ' + counts.map(([l, got, want]) => `${got}/${want} ${l}`).join(', '));
const short = counts.filter(([, got, want]) => got < want);
console.log(short.length ? `   NOT COMPLETE: missing ${short.map(([l, got, want]) => `${want - got} ${l}`).join(', ')}. See the failed-records file named above.` : '   COMPLETE: every record loaded.');

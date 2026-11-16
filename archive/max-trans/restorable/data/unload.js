#!/usr/bin/env node
// Takes the Max Trans records back out of an org (for an org shared with another demo).
// Removes only Max Trans data: records on the Max Trans record types, the MT-QUO spot quotes, McLeod Orders,
// and the tasks and events on them. Configuration (app, fields, pages, reports) stays; it is invisible outside the app.
//   node archive/max-trans/restorable/data/unload.js <org-alias>
'use strict';
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
const ORG = process.argv[2];
if (!ORG) { console.error('Usage: node unload.js <org-alias>'); process.exit(1); }
const TMP = path.resolve(__dirname, '../../../../.tmp/restore/max-trans/unload'); fs.mkdirSync(TMP, { recursive: true });
const EOL = process.platform === 'win32' ? '\r\n' : '\n';
function sf(args) {
  try { return execSync(`sf ${args} --target-org ${ORG} --json`, { encoding: 'utf8', maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'pipe'] }); }
  catch (e) { return e.stdout || '{}'; }
}
function ids(soql) { const f = path.join(TMP, 'q.soql'); fs.writeFileSync(f, soql); return (JSON.parse(sf(`data query --file "${f}"`)).result?.records || []).map(r => r.Id); }
function remove(obj, list) {
  list = [...new Set(list)];
  if (!list.length) { console.log(`   ${obj.padEnd(16)} none`); return; }
  const f = path.join(TMP, `delete-${obj}.csv`); fs.writeFileSync(f, ['Id', ...list].join(EOL) + EOL);
  let j = {}; try { j = JSON.parse(sf(`data delete bulk --sobject ${obj} --file "${f}" --wait 30`)); } catch {}
  const said = /failed to process (\d+) record/.exec(j.message || '');
  const info = j.result?.jobInfo || j.result || {};
  const failed = Number(info.failedRecords ?? info.numberRecordsFailed ?? (said ? said[1] : 0));
  console.log(`   ${obj.padEnd(16)} ${String(list.length).padStart(4)} sent, ${failed} failed${j.status && j.message ? '  ' + j.message : ''}`);
}
const rt = () => `RecordType.DeveloperName LIKE 'Max_Trans_%'`;
const acc = ids(`SELECT Id FROM Account WHERE ${rt()}`), con = ids(`SELECT Id FROM Contact WHERE ${rt()}`),
  lead = ids(`SELECT Id FROM Lead WHERE ${rt()} AND IsConverted = false`), opp = ids(`SELECT Id FROM Opportunity WHERE ${rt()}`);
console.log(`Removing Max Trans records from ${ORG}: ${acc.length} accounts, ${con.length} contacts, ${lead.length} leads, ${opp.length} RFPs`);
const inList = l => (l.length ? l : ['000000000000000']).map(i => `'${i}'`).join(',');
const chunks = (l, n = 300) => l.length ? Array.from({ length: Math.ceil(l.length / n) }, (_, i) => l.slice(i * n, i * n + n)) : [];
for (const obj of ['Task', 'Event']) {
  const found = [];
  for (const c of chunks([...acc, ...opp])) found.push(...ids(`SELECT Id FROM ${obj} WHERE WhatId IN (${inList(c)})`));
  for (const c of chunks([...lead, ...con])) found.push(...ids(`SELECT Id FROM ${obj} WHERE WhoId IN (${inList(c)})`));
  remove(obj, found);
}
remove('Quote', ids("SELECT Id FROM Quote WHERE External_ID__c LIKE 'MT-QUO%'"));
remove('McLeod_Order__c', ids('SELECT Id FROM McLeod_Order__c'));
remove('Opportunity', opp); remove('Lead', lead); remove('Contact', con); remove('Account', acc);
const left = ids(`SELECT Id FROM Account WHERE ${rt()}`).length + ids(`SELECT Id FROM Lead WHERE ${rt()} AND IsConverted = false`).length;
console.log(left ? `NOT COMPLETE: ${left} Max Trans accounts or leads remain (see the failed-records file).` : 'Done: no Max Trans records remain.');

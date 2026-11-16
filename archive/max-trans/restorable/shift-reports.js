#!/usr/bin/env node
// Moves the fixed dates in the Max Trans reports by the same number of days as the data, so a filter like
// "created on or after Oct 6, 2026" still catches what it caught on demo day. Created-date windows are left
// open-ended, because restored records are created on the load day.
//   node shift-reports.js <package-dir>
'use strict';
const fs = require('fs'), path = require('path');
const DEMO_DAY = Date.UTC(2026, 9, 14);
const now = new Date(), SHIFT = Math.round((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - DEMO_DAY) / 86400000);
const move = d => new Date(Date.parse(d + 'T00:00:00Z') + SHIFT * 86400000).toISOString().slice(0, 10);
const root = path.join(process.argv[2], 'reports');
let changed = 0;
for (const dir of fs.readdirSync(root)) {
  const p = path.join(root, dir); if (!fs.statSync(p).isDirectory()) continue;
  for (const f of fs.readdirSync(p)) {
    const file = path.join(p, f); let t = fs.readFileSync(file, 'utf8'); const before = t;
    t = t.replace(/<timeFrameFilter>[\s\S]*?<\/timeFrameFilter>/g, blk => {
      const created = /<dateColumn>[^<]*CREATED[^<]*<\/dateColumn>/i.test(blk);
      blk = blk.replace(/<startDate>(\d{4}-\d{2}-\d{2})<\/startDate>/, (_, d) => `<startDate>${move(d)}</startDate>`);
      return created ? blk.replace(/\s*<endDate>[^<]*<\/endDate>/, '') : blk.replace(/<endDate>(\d{4}-\d{2}-\d{2})<\/endDate>/, (_, d) => `<endDate>${move(d)}</endDate>`);
    });
    t = t.replace(/(<criteriaItems>[\s\S]*?<value>)(\d{4}-\d{2}-\d{2})(<\/value>)/g, (_, a, d, b) => a + move(d) + b);
    if (t !== before) { fs.writeFileSync(file, t); changed++; }
  }
}
console.log(`   ${changed} reports with fixed dates moved ${SHIFT} days`);

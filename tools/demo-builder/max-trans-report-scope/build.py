#!/usr/bin/env python3
"""Max Trans restorable: keep its dashboard reports to Max Trans records in a shared org (Nov 23, 2026). Safe to rerun.

    python3 -I tools/demo-builder/max-trans-report-scope/build.py

In demo-org every lead, RFP and spot quote was Max Trans's, so several reports had no record type filter. In a shared org
(fresh-sdo) they counted every demo's records: Leads by Source showed ~1,000 leads across 20 sources instead of Max
Trans's 263 across 7. This adds the Max Trans record type to each of them:
  leads   Leads by Source, Copy of Leads by Source, Lead Prioritization (8k6), Leads Requiring Follow-up
  RFPs    Active RFP Pipeline (4Ih), RFPs by Stage (ypN): their record type filter was captured blank
  quotes  Max Trans Quotes, Quotes This Week (the account's record type, as Spot Quote Outcome already does)
Quote Volume Over Time stays as is: its report type (quotes without opportunities) has no account record type column.
"""
import os, re

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'archive', 'max-trans', 'restorable', 'package', 'reports', 'MaxTransDemoReports')

def item(column, value):
    return ('        <criteriaItems>\n            <column>%s</column>\n            <columnToColumn>false</columnToColumn>\n            <isUnlocked>true</isUnlocked>\n'
            '            <operator>equals</operator>\n            <value>%s</value>\n        </criteriaItems>\n' % (column, value))

def scope(name, column, value):
    p = os.path.join(R, name + '.report'); t = open(p, encoding='utf-8').read()
    if '<value>%s</value>' % value in t: return
    blank = re.search(r'(<column>%s</column>(?:(?!</criteriaItems>).)*?<value>)(</value>)' % re.escape(column), t, flags=re.S)
    if blank:                                              # captured blank: fill it in
        t = t[:blank.end(1)] + value + t[blank.end(1):]
    elif '<filter>' in t:
        assert '<booleanFilter>' not in t, name
        t = t.replace('        <language>', item(column, value) + '        <language>', 1)
    else:
        t = t.replace('    <format>', '    <filter>\n%s        <language>en_US</language>\n    </filter>\n    <format>' % item(column, value), 1)
    assert '<value>%s</value>' % value in t, name
    open(p, 'w', encoding='utf-8', newline='\n').write(t)

for n in ('Leads_by_Source_csa', 'Copy_of_Leads_by_Source_TNH', 'Lead_Prioritization_8k6', 'Leads_Requiring_Followup_hAy'):
    scope(n, 'RECORDTYPE', 'Lead.Max_Trans_Lead_Record')
for n in ('Active_RFP_Pipeline_4Ih', 'RFPs_by_Stage_ypN'):
    scope(n, 'RECORDTYPE', 'Opportunity.Max_Trans_Opportunity_Record')
for n in ('Max_Trans_Quotes_bs2', 'Quotes_This_Week_oOJ'):
    scope(n, 'Quote$QuoteAccount.RecordType', 'Account.Max_Trans_Account_Record')
print('Max Trans: 8 reports limited to Max Trans records')

#!/usr/bin/env python3
"""Residential Contractor opportunity page (Nov 23, 2026): the Honc page as shown, without the dock fields. Safe to rerun.

    python3 -I tools/demo-builder/residential-opportunity-page/build.py

Edits demo-types/residential-contractor in place (it is curated, so the harvest is not rerun). Until now the app opened
the SDO's own Opportunity_Record_Page. Now: header Amount, Close Date, Opportunity Owner; the stage path; Details with
"Opportunity Summary" and "Job Information"; Related; Activity with Files under it. Same page for jobs and service visits.
"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from opportunity_page import opportunity_page, compact_layout, assign_compact

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
K = os.path.join(ROOT, 'demo-types', 'residential-contractor')
M = os.path.join(K, 'main', 'default')
PAGE, COMPACT = 'Residential_Opportunity_RPDemo', 'Residential_Opportunity_RPDemo'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)

wr(os.path.join(M, 'flexipages/%s.flexipage-meta.xml' % PAGE), opportunity_page(
    'Residential Opportunity (RPDemo)', 'Residential Contractor opportunity page, modeled on the Honc demo (RPDemo).',
    (['Name', 'AccountId', 'Amount', 'StageName', 'Days_Since_Proposal_Sent_RPDemo__c'],
     ['CloseDate', 'ForecastCategoryName', 'Probability', 'Proposal_Sent_Date_RPDemo__c']),
    'Job Information',
    ['Description', 'Line_of_Work_RPDemo__c', 'Project_Dimensions_RPDemo__c', 'Existing_Condition_RPDemo__c', 'Utilities_Notes_RPDemo__c', 'Project_Status_RPDemo__c'],
    ['Approx_Sq_Ft_RPDemo__c', 'Site_Access_RPDemo__c', 'Notes_for_Estimating_RPDemo__c', 'Handoff_Status_RPDemo__c'],
    read_only=('Days_Since_Proposal_Sent_RPDemo__c',)))
wr(os.path.join(M, 'objects/Opportunity/compactLayouts/%s.compactLayout-meta.xml' % COMPACT), compact_layout(COMPACT, 'Residential Opportunity'))
for rt in ('Residential_Job_RPDemo', 'Residential_Service_RPDemo'):
    p = os.path.join(M, 'objects/Opportunity/recordTypes/%s.recordType-meta.xml' % rt)
    wr(p, assign_compact(rd(p), COMPACT))

for f in os.listdir(os.path.join(M, 'applications')):
    p = os.path.join(M, 'applications', f)
    wr(p, rd(p).replace('<content>Opportunity_Record_Page</content>', '<content>%s</content>' % PAGE))

p = os.path.join(K, 'manifest/package.xml'); t = rd(p)
def add_member(t, typ, member):
    m = re.search(r'(<types>\n)((?:\s*<members>[^<]*</members>\n)*)(\s*<name>%s</name>)' % typ, t)
    if m and '<members>%s</members>' % member in m.group(2): return t
    if m:
        mem = sorted(re.findall(r'<members>([^<]*)</members>', m.group(2)) + [member])
        return t[:m.start(2)] + ''.join('        <members>%s</members>\n' % x for x in mem) + t[m.start(3):]
    i = t.index('    <version>')
    return t[:i] + '    <types>\n        <members>%s</members>\n        <name>%s</name>\n    </types>\n' % (member, typ) + t[i:]
t = add_member(t, 'FlexiPage', PAGE); t = add_member(t, 'CompactLayout', 'Opportunity.' + COMPACT)
wr(p, t)
print('Residential Contractor: opportunity page and header written')

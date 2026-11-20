#!/usr/bin/env python3
"""Builds archive/anchor/restorable: the Anchor Medical demo as shown (Aug 2026), installable into any SDO.

    python3 tools/demo-builder/anchor-restorable/build.py
    bash scripts/install.sh archive/anchor/restorable <org-alias>

Reads archive/anchor (captured Nov 19, 2026) and the August work orders in archive/exserv/data (Anchor's dashboard
records, created in the shared org). README.md and demo.json in the restorable folder are written by hand.
The Work Orders report and the Work Order Status dashboard come along once their custom report type
(archive/anchor/force-app/reportTypes/Work_Orders.reportType-meta.xml) is in the repo. Reports name it
Work_Orders__c, but the ReportType itself is retrieved as ReportType:Work_Orders.
"""
import csv, io, json, os, re, shutil, subprocess, sys, glob
from datetime import date, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'archive', 'anchor', 'force-app')
DEST = os.path.join(ROOT, 'archive', 'anchor', 'restorable')
DMAIN = os.path.join(DEST, 'main', 'default')
NS = 'http://soap.sforce.com/2006/04/metadata'
PREFIX = 'anc-'
ANCHOR = date(2026, 8, 21)            # the demo video day
problems = []

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8', newline='\n').write(t)
def src(rel): return rd(os.path.join(SRC, rel))
def out(rel, t): wr(os.path.join(DMAIN, rel), t)
def xml(body, root): return '<?xml version="1.0" encoding="UTF-8"?>\n<%s xmlns="%s">\n%s</%s>\n' % (root, NS, body, root)
def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def drop_blocks(x, tag, test):
    pat = re.compile(r'[ \t]*<%s>(?:(?!<%s>).)*?</%s>\n?' % (tag, tag, tag), re.S)
    return pat.sub(lambda m: '' if test(m.group(0)) else m.group(0), x)

# Anchor used three ExServ work order fields; here they are Anchor's own.
FIELDS = {'Opportunity__c': 'Opportunity_Anchor__c', 'Technician_Notes__c': 'Technician_Notes_Anchor__c',
          'Completion_Outcome__c': 'Completion_Outcome_Anchor__c'}
SHIPPED = set(FIELDS.values()) | {'RPDemo_Key__c', 'Anchor_Work_Orders__c'}
def rename(t):
    for a, b in FIELDS.items(): t = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % a, b, t)
    return t
ORG_ONLY_ACTIONS = ['Create_a_Case', 'Change_Status', 'Needs_Escalation', 'Test_Status', 'Complete_Job']   # quick actions the ExServ org made
def strip(t):
    """Drop anything naming a custom field Anchor doesn't ship, and components a fresh SDO may not have."""
    bad = lambda b: any(f not in SHIPPED and '__' not in f[:-3] for f in re.findall(r'([A-Za-z0-9_]+__c)(?![A-Za-z0-9_])', b))
    t = drop_blocks(t, 'layoutItems', lambda b: '<field>' in b and bad(b))
    t = drop_blocks(t, 'itemInstances', lambda b: ('<fieldItem>' in b and bad(b)) or 'cooper:' in b or 'runtime_sales_merge:' in b)
    t = drop_blocks(t, 'relatedLists', lambda b: bool(re.search(r'<relatedList>[A-Za-z0-9_]+__c\.', b)) or bad(b))
    for tag in ('platformActionListItems', 'quickActionListItems'):
        t = drop_blocks(t, tag, lambda b: any(a in b for a in ORG_ONLY_ACTIONS))
    return t

if os.path.isdir(DEST):
    for n in os.listdir(DEST):
        if n in ('README.md', 'demo.json'): continue
        p = os.path.join(DEST, n); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

# ---- configuration
for rel in ('objects/Account/recordTypes/Anchor_Demo.recordType-meta.xml', 'objects/Opportunity/recordTypes/Anchor_Demo.recordType-meta.xml'):
    x = src(rel)
    # Only the picklists Anchor's records use; the rest of ExServ's org values may not exist in an SDO.
    x = drop_blocks(x, 'picklistValues', lambda b: True)
    out(rel, x)
out('objects/Opportunity/businessProcesses/Anchor Demo.businessProcess-meta.xml', src('objects/Opportunity/businessProcesses/Anchor Demo.businessProcess-meta.xml'))
out('objects/Account/compactLayouts/Anchor_Demo.compactLayout-meta.xml', strip(src('objects/Account/compactLayouts/Anchor_Demo.compactLayout-meta.xml')))
# The org's Work Order Status path sat on the master record type, where an SDO already has one; put it on Anchor's
x = src('pathAssistants/Anchor_Demo.pathAssistant-meta.xml')
x = x.replace('<recordTypeName>__MASTER__<', '<recordTypeName>Anchor_Work_Order<').replace('<masterLabel>Anchor Demo<', '<masterLabel>Anchor Work Order<')
out('pathAssistants/Anchor_Work_Order.pathAssistant-meta.xml', x)
for name in ('Account-Anchor Demo Layout', 'Opportunity-Anchor Demo Layout'):
    out('layouts/%s.layout-meta.xml' % name, strip(rename(src('layouts/%s.layout-meta.xml' % name))))
# Work orders get Anchor's own record type and layout (the archive's layout is the org-wide System Administrator one).
x = strip(rename(src('layouts/WorkOrder-System Administrator Work Order Layout.layout-meta.xml')))
out('layouts/WorkOrder-Anchor Work Order.layout-meta.xml', x)
out('objects/WorkOrder/recordTypes/Anchor_Work_Order.recordType-meta.xml', xml(
    '    <fullName>Anchor_Work_Order</fullName>\n    <active>true</active>\n    <description>Anchor Medical service work.</description>\n'
    '    <label>Anchor Work Order</label>\n', 'RecordType'))
arch = os.path.join(ROOT, 'archive', 'exserv', 'force-app', 'objects', 'WorkOrder', 'fields')
for old, new in FIELDS.items():
    x = rd(os.path.join(arch, old + '.field-meta.xml')).replace('<fullName>%s</fullName>' % old, '<fullName>%s</fullName>' % new)
    x = re.sub(r'<relationshipName>[^<]*', '<relationshipName>Anchor_Work_Orders', x)
    x = re.sub(r'<relationshipLabel>[^<]*', '<relationshipLabel>Anchor Work Orders', x)
    x = re.sub(r'\s*<lookupFilter>.*?</lookupFilter>', '', x, flags=re.S)
    out('objects/WorkOrder/fields/%s.field-meta.xml' % new, x)
key = rd(next(f for f in glob.glob(os.path.join(ROOT, 'foundation', '**', 'Account', 'fields', 'RPDemo_Key__c.field-meta.xml'), recursive=True)))
for obj in ('WorkOrder', 'Asset'):
    out('objects/%s/fields/RPDemo_Key__c.field-meta.xml' % obj, key)

PAGES = {'Account_Record_Page5': ('Anchor_Account', 'Anchor Account'), 'Opportunity_Record_Page1': ('Anchor_Opportunity', 'Anchor Opportunity'),
         'Work_Order_Status_At_a_Glance': ('Anchor_Home', 'Anchor Home'), 'Anchor_Medical_UtilityBar': ('Anchor_Medical_UtilityBar', 'Anchor Medical Utility Bar')}
report_type = os.path.join(SRC, 'reportTypes', 'Work_Orders.reportType-meta.xml')
have_report = os.path.exists(report_type)
for old, (new, label) in PAGES.items():
    x = strip(rename(src('flexipages/%s.flexipage-meta.xml' % old)))
    x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>' + label, x)
    if old == 'Work_Order_Status_At_a_Glance':
        x = x.replace('FSL_Dashboards/BrqvtgImKPnESpDDcPaAwVjOMiDXZe', 'Anchor_Dashboards/Anchor_Work_Order_Status')
        x = x.replace('BrqvtgImKPnESpDDcPaAwVjOMiDXZe', 'Anchor_Work_Order_Status')
        if not have_report: continue           # Home embeds the dashboard; without the report type it waits
    out('flexipages/%s.flexipage-meta.xml' % new, x)

if have_report:
    # The org's report type lists ~140 fields, many of them that org's own (Account.Brand__c, maps__, sma__...).
    # Ship a lean Anchor_Work_Orders with standard Work Order fields, Anchor's fields and the key, so it deploys anywhere.
    RT_KEEP = ['Id', 'Name', 'Owner', 'CreatedDate', 'CreatedBy', 'LastModifiedDate', 'LastModifiedBy', 'Account', 'Contact', 'Asset',
               'Subject', 'Description', 'Status', 'StatusCategory', 'Priority', 'StartDate', 'EndDate', 'IsClosed', 'WorkType',
               'ServiceTerritory', 'Duration', 'DurationType', 'Street', 'City', 'State', 'PostalCode', 'Country']
    orig = re.findall(r'<field>([^<]*)</field>\s*<table>WorkOrder</table>', rd(report_type))
    keep = [f for f in RT_KEEP if f in orig] + [FIELDS[f] for f in FIELDS if f in orig] + ['RPDemo_Key__c']
    cols = ''.join('        <columns>\n            <checkedByDefault>%s</checkedByDefault>\n            <field>%s</field>\n'
                   '            <table>WorkOrder</table>\n        </columns>\n' % ('true' if f == 'Name' else 'false', f) for f in keep)
    out('reportTypes/Anchor_Work_Orders.reportType-meta.xml', xml(
        '    <baseObject>WorkOrder</baseObject>\n    <category>other</category>\n    <deployed>true</deployed>\n'
        '    <description>Anchor Medical work orders</description>\n    <label>Anchor Work Orders</label>\n'
        '    <sections>\n%s        <masterLabel>Work Orders</masterLabel>\n    </sections>\n' % cols, 'ReportType'))
    x = rename(src('reports/unfiled$public/Work_Orders_Report_Vnm.report-meta.xml')).replace('<reportType>Work_Orders__c<', '<reportType>Anchor_Work_Orders__c<')
    # Only Anchor's work orders
    item = ('        <criteriaItems>\n            <column>WorkOrder$RPDemo_Key__c</column>\n            <columnToColumn>false</columnToColumn>\n'
            '            <isUnlocked>true</isUnlocked>\n            <operator>startsWith</operator>\n            <value>%s</value>\n        </criteriaItems>\n' % PREFIX)
    x = x.replace('<filter>\n', '<filter>\n' + item, 1) if '<filter>' in x else x.replace('    <format>', '    <filter>\n%s        <language>en_US</language>\n    </filter>\n    <format>' % item, 1)
    # The org's report was fixed to Aug 21, 2026 (created date); a fresh install's records are created today
    x = re.sub(r'[ \t]*<(startDate|endDate)>[^<]*</\1>\n', '', x)
    x = x.replace('<scope>user</scope>', '<scope>organization</scope>')   # all of Anchor's work orders, not just the viewer's
    out('reports/Anchor_Reports/Anchor_Work_Orders.report-meta.xml', x)
    # Dashboard tables can't show detail columns from a grouped report, so the work order list gets its own tabular report
    lst = re.sub(r'[ \t]*<groupingsDown>.*?</groupingsDown>\n', '', x, flags=re.S).replace('<format>Summary<', '<format>Tabular<')
    lst = lst.replace('<name>Work Orders Report<', '<name>Work Orders List<').replace('    <showSubTotals>true</showSubTotals>\n', '')
    lst = lst.replace('        <field>WorkOrder$Priority</field>', '        <field>WorkOrder$Status</field>\n    </columns>\n    <columns>\n        <field>WorkOrder$Priority</field>', 1)
    out('reports/Anchor_Reports/Anchor_Work_Orders_List.report-meta.xml', lst)
    x = src('dashboards/FSL_Dashboards/BrqvtgImKPnESpDDcPaAwVjOMiDXZe.dashboard-meta.xml').replace('unfiled$public/Work_Orders_Report_Vnm', 'Anchor_Reports/Anchor_Work_Orders')
    # The org's dashboard runs as a user from that org; run as whoever views it instead
    x = re.sub(r'<dashboardType>[^<]*</dashboardType>', '<dashboardType>LoggedInUser</dashboardType>', x)
    # A flex table must list its columns: the report's own
    rcols = re.findall(r'<field>(WorkOrder\$[^<]*)</field>', lst.split('<filter>')[0])
    x = x.replace('<report>Anchor_Reports/Anchor_Work_Orders</report>', '<report>Anchor_Reports/Anchor_Work_Orders_List</report>', 1)   # the table comes first
    ftc = ''.join('                    <flexTableColumn>\n                        <reportColumn>%s</reportColumn>\n'
                  '                        <showSubTotal>false</showSubTotal>\n                        <showTotal>false</showTotal>\n'
                  '                        <type>detail</type>\n                    </flexTableColumn>\n' % c for c in rcols)
    x = x.replace('<flexComponentProperties>\n', '<flexComponentProperties>\n' + ftc, 1) if '<flexTableColumn>' not in x else x
    x = re.sub(r'[ \t]*<(owner|runningUser)>[^<]*</\1>\n', '', x)
    # The deploy can't resolve the table's columns on a custom report type ("WorkOrder$Name column is missing").
    # Ship the donut full width; the table is added by hand on the Work Orders List report (see README).
    blocks = re.findall(r'[ \t]*<dashboardGridComponents>.*?</dashboardGridComponents>\n', x, flags=re.S)
    table = next(b for b in blocks if '<componentType>FlexTable<' in b)
    x = x.replace(table, '')
    donut = next(b for b in blocks if '<componentType>Donut<' in b)
    x = x.replace(donut, re.sub(r'<colSpan>\d+</colSpan>', '<colSpan>12</colSpan>', re.sub(r'<columnIndex>\d+</columnIndex>', '<columnIndex>0</columnIndex>', donut, 1), 1))
    out('dashboards/Anchor_Dashboards/Anchor_Work_Order_Status.dashboard-meta.xml', x)
    for kind, folder, label in (('ReportFolder', 'reports/Anchor_Reports.reportFolder-meta.xml', 'Anchor Medical'),
                                ('DashboardFolder', 'dashboards/Anchor_Dashboards.dashboardFolder-meta.xml', 'Anchor Medical Dashboards')):
        out(folder, xml('    <folderShares>\n        <accessLevel>View</accessLevel>\n        <sharedTo>AllInternalUsers</sharedTo>\n'
                        '        <sharedToType>Organization</sharedToType>\n    </folderShares>\n    <name>%s</name>\n' % label, kind))
else:
    problems.append('NOTE: report type Work_Orders not in the repo yet; report, dashboard and Home page left out')

# App
x = src('applications/Anchor_Medical.app-meta.xml')
x = drop_blocks(x, 'profileActionOverrides', lambda b: True)
x = drop_blocks(x, 'actionOverrides', lambda b: True)
def ov(obj, page, rt=None):
    tag = 'profileActionOverrides' if rt else 'actionOverrides'
    pa = ('        <profile>Admin</profile>\n        <recordType>%s.%s</recordType>\n' % (obj, rt)) if rt else ''
    return ''.join('    <%s>\n        <actionName>View</actionName>\n        <content>%s</content>\n        <formFactor>%s</formFactor>\n'
                   '        <pageOrSobjectType>%s</pageOrSobjectType>\n%s        <type>Flexipage</type>\n    </%s>\n' % (tag, page, ff, obj, pa, tag)
                   for ff in ('Large', 'Small'))
home = ('    <actionOverrides>\n        <actionName>Tab</actionName>\n        <content>Anchor_Home</content>\n        <formFactor>Large</formFactor>\n'
        '        <pageOrSobjectType>standard-home</pageOrSobjectType>\n        <type>Flexipage</type>\n    </actionOverrides>\n') if have_report else ''
first = re.search(r'\n    <(brand|description|formFactors)>', x)
x = x[:first.start() + 1] + home + ov('Account', 'Anchor_Account') + ov('Opportunity', 'Anchor_Opportunity') + x[first.start() + 1:]
last = re.search(r'\n    <setupExperience>', x) or re.search(r'\n    <tabs>', x)
x = x[:last.start() + 1] + ov('Account', 'Anchor_Account', 'Anchor_Demo') + ov('Opportunity', 'Anchor_Opportunity', 'Anchor_Demo') + x[last.start() + 1:]
out('applications/Anchor_Medical.app-meta.xml', x)

# Value sets: add-only (the installer merges them into the org's lists)
VS = os.path.join(ROOT, 'archive', 'exserv', 'force-app', 'standardValueSets')
for vs in ('OpportunityStage', 'WorkOrderStatus', 'WorkOrderPriority'):
    out('standardValueSets/%s.standardValueSet-meta.xml' % vs, rd(os.path.join(VS, vs + '.standardValueSet-meta.xml')))

# List views (one per object loaded)
def lv(obj, name, label, cols, flt):
    out('objects/%s/listViews/%s.listView-meta.xml' % (obj, name), xml(
        '    <fullName>%s</fullName>\n%s    <filterScope>Everything</filterScope>\n%s    <label>%s</label>\n' % (
            name, ''.join('    <columns>%s</columns>\n' % c for c in cols),
            ''.join('    <filters>\n        <field>%s</field>\n        <operation>%s</operation>\n        <value>%s</value>\n    </filters>\n' % f for f in flt),
            esc(label)), 'ListView'))
lv('Account', 'Anchor_Accounts', 'Anchor – Accounts', ['ACCOUNT.NAME', 'ACCOUNT.PHONE1', 'ACCOUNT.ADDRESS1_CITY'], [('ACCOUNT.RECORDTYPE', 'equals', 'Account.Anchor_Demo')])
lv('Opportunity', 'Anchor_Opportunities', 'Anchor – Opportunities', ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT', 'OPPORTUNITY.CLOSE_DATE'],
   [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Anchor_Demo')])
lv('Asset', 'Anchor_Assets', 'Anchor – Assets', ['ASSET.NAME', 'ASSET.SERIAL_NUMBER', 'ASSET.STATUS'], [('RPDemo_Key__c', 'startsWith', PREFIX)])
lv('WorkOrder', 'Anchor_Work_Orders', 'Anchor – Work Orders', ['Name', 'Subject', 'Status', 'Priority', 'StartDate'], [('RPDemo_Key__c', 'startsWith', PREFIX)])

# Profile and permission set
out('profiles/Admin.profile-meta.xml', xml(
    '    <layoutAssignments>\n        <layout>Account-Anchor Demo Layout</layout>\n        <recordType>Account.Anchor_Demo</recordType>\n    </layoutAssignments>\n'
    '    <layoutAssignments>\n        <layout>Opportunity-Anchor Demo Layout</layout>\n        <recordType>Opportunity.Anchor_Demo</recordType>\n    </layoutAssignments>\n'
    '    <layoutAssignments>\n        <layout>WorkOrder-Anchor Work Order</layout>\n        <recordType>WorkOrder.Anchor_Work_Order</recordType>\n    </layoutAssignments>\n'
    + ''.join('    <recordTypeVisibilities>\n        <default>false</default>\n        <recordType>%s</recordType>\n        <visible>true</visible>\n'
              '    </recordTypeVisibilities>\n' % r for r in ('Account.Anchor_Demo', 'Opportunity.Anchor_Demo')), 'Profile'))
perms = [('Asset', 'RPDemo_Key__c', False), ('WorkOrder', 'RPDemo_Key__c', False)] + [('WorkOrder', f, False) for f in FIELDS.values()]
for o in ('Account', 'Opportunity'): perms.append((o, 'RPDemo_Key__c', False))
out('permissionsets/Anchor_Archive_Access.permissionset-meta.xml', xml(
    '    <applicationVisibilities>\n        <application>Anchor_Medical</application>\n        <visible>true</visible>\n    </applicationVisibilities>\n'
    '    <description>Access to the Anchor Medical archive.</description>\n'
    + ''.join('    <fieldPermissions>\n        <editable>true</editable>\n        <field>%s.%s</field>\n        <readable>true</readable>\n    </fieldPermissions>\n' % (o, f) for o, f, _ in sorted(perms))
    + '    <hasActivationRequired>false</hasActivationRequired>\n    <label>Anchor Archive Access</label>\n'
    + ''.join('    <recordTypeVisibilities>\n        <recordType>%s</recordType>\n        <visible>true</visible>\n    </recordTypeVisibilities>\n' % r
              for r in ('Account.Anchor_Demo', 'Opportunity.Anchor_Demo', 'WorkOrder.Anchor_Work_Order')), 'PermissionSet'))

# Manifest
types = {}
SUB = {'fields': 'CustomField', 'recordTypes': 'RecordType', 'compactLayouts': 'CompactLayout', 'listViews': 'ListView', 'businessProcesses': 'BusinessProcess'}
TOP = {'applications': 'CustomApplication', 'flexipages': 'FlexiPage', 'layouts': 'Layout', 'profiles': 'Profile', 'permissionsets': 'PermissionSet',
       'pathAssistants': 'PathAssistant', 'standardValueSets': 'StandardValueSet', 'reportTypes': 'ReportType'}
for root, _, files in os.walk(DMAIN):
    rel = os.path.relpath(root, DMAIN).replace(os.sep, '/'); top = rel.split('/')[0]
    for f in files:
        base = re.sub(r'\.[A-Za-z]+-meta\.xml$', '', f)
        if rel in TOP: types.setdefault(TOP[rel], set()).add(base)
        elif rel in ('dashboards', 'reports'): types.setdefault('Dashboard' if top == 'dashboards' else 'Report', set()).add(base)
        elif top in ('dashboards', 'reports'): types.setdefault('Dashboard' if top == 'dashboards' else 'Report', set()).add(rel.split('/', 1)[1] + '/' + base)
        elif top == 'objects':
            p = rel.split('/'); types.setdefault(SUB[p[2]], set()).add('%s.%s' % (p[1], base))
pkg = ['<?xml version="1.0" encoding="UTF-8"?>', '<Package xmlns="%s">' % NS]
for t in sorted(types): pkg += ['    <types>'] + ['        <members>%s</members>' % m for m in sorted(types[t])] + ['        <name>%s</name>' % t, '    </types>']
wr(os.path.join(DEST, 'manifest', 'package.xml'), '\n'.join(pkg + ['    <version>62.0</version>', '</Package>', '']))

# ---- data, dates relative to Aug 21, 2026
def load(p): return list(csv.DictReader(open(os.path.join(ROOT, p), encoding='utf-8')))
def write(name, cols, rows):
    buf = io.StringIO(); w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
    for r in rows: w.writerow([r.get(c, '') for c in cols])
    wr(os.path.join(DEST, 'data', name), buf.getvalue())
def rel_date(v): return 'D%+d' % (date.fromisoformat(v[:10]) - ANCHOR).days if v else ''
def rel_dt(v):
    if not v: return ''
    d = datetime.strptime(v[:19], '%Y-%m-%dT%H:%M:%S'); return 'D%+dT%s' % ((d.date() - ANCHOR).days, d.strftime('%H:%M:%SZ'))
a = load('archive/anchor/data/01_accounts.csv')[0]
write('01_Account.csv', ['RPDemo_Key__c', 'Name', 'Phone', 'BillingStreet', 'BillingCity', 'BillingState', 'BillingPostalCode', 'BillingCountry',
                         'BillingLatitude', 'BillingLongitude', 'ShippingStreet', 'ShippingCity', 'ShippingState', 'ShippingPostalCode'],
      [dict(a, RPDemo_Key__c='anc-acct-0001')])
s = load('archive/anchor/data/03_assets.csv')[0]
write('02_Asset.csv', ['RPDemo_Key__c', 'Name', 'AccountId@Account', 'SerialNumber', 'Status', 'InstallDate', 'Quantity', 'Description'],
      [{'RPDemo_Key__c': 'anc-asset-0001', 'Name': s['Name'], 'AccountId@Account': 'anc-acct-0001', 'SerialNumber': s['SerialNumber'],
        'Status': s['Status'], 'InstallDate': rel_date(s['InstallDate']), 'Quantity': s['Quantity'], 'Description': s['Description']}])
o = load('archive/anchor/data/04_opportunities.csv')[0]
write('03_Opportunity.csv', ['RPDemo_Key__c', 'Name', 'AccountId@Account', 'StageName', 'Amount', 'CloseDate', 'Type', 'LeadSource', 'NextStep', 'Description'],
      [{'RPDemo_Key__c': 'anc-opp-0001', 'Name': o['Name'], 'AccountId@Account': 'anc-acct-0001', 'StageName': o['StageName'], 'Amount': o['Amount'],
        'CloseDate': rel_date(o['CloseDate']), 'Type': o['Type'], 'LeadSource': o['LeadSource'], 'NextStep': o['NextStep'], 'Description': o['Description']}])
rows = []
for i, w in enumerate(x for x in load('archive/exserv/data/13_work_orders.csv') if x['CreatedDate'] >= '2026-08'):
    hero = w['Account.Name'] == a['Name']
    rows.append({'RPDemo_Key__c': 'anc-wo-%04d' % (i + 1), 'AccountId@Account': 'anc-acct-0001' if hero else '',
                 'AssetId@Asset': 'anc-asset-0001' if hero else '', 'Opportunity_Anchor__c@Opportunity': 'anc-opp-0001' if hero else '',
                 'Status': w['Status'], 'Priority': w['Priority'], 'Subject': w['Subject'], 'Description': w['Description'],
                 'StartDate': rel_dt(w['StartDate']), 'EndDate': rel_dt(w['EndDate']), 'Technician_Notes_Anchor__c': w['Technician_Notes__c'],
                 'Completion_Outcome_Anchor__c': w['Completion_Outcome__c']})
write('04_WorkOrder.csv', ['RPDemo_Key__c', 'AccountId@Account', 'AssetId@Asset', 'Opportunity_Anchor__c@Opportunity', 'Status', 'Priority', 'Subject',
                           'Description', 'StartDate', 'EndDate', 'Technician_Notes_Anchor__c', 'Completion_Outcome_Anchor__c'], rows)
plan = {'keyPrefix': PREFIX, 'steps': [
    {'file': '01_Account.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': 'Anchor_Demo'},
    {'file': '02_Asset.csv', 'object': 'Asset', 'mode': 'upsert', 'blankUnknownPicklists': ['Status']},
    {'file': '03_Opportunity.csv', 'object': 'Opportunity', 'mode': 'upsert', 'recordType': 'Anchor_Demo', 'blankUnknownPicklists': ['Type', 'LeadSource']},
    {'file': '04_WorkOrder.csv', 'object': 'WorkOrder', 'mode': 'upsert', 'recordType': 'Anchor_Work_Order', 'blankUnknownPicklists': ['Status', 'Priority']}],
    'check': [{'label': 'Bayfront Regional (the hero)', 'file': '03_Opportunity.csv', 'match': {'Name': o['Name']}, 'fields': ['StageName', 'Amount']}]}
wr(os.path.join(DEST, 'data', 'load-plan.json'), json.dumps(plan, indent=2) + '\n')

# ---- checks
import xml.dom.minidom
for f in glob.glob(os.path.join(DEST, '**', '*.xml'), recursive=True):
    try: xml.dom.minidom.parse(f)
    except Exception as e: problems.append('%s: %s' % (f, e))
for f in glob.glob(os.path.join(DMAIN, '**', '*.xml'), recursive=True):
    t = rd(f)
    for m in re.findall(r'([A-Za-z0-9_]+__c)(?![A-Za-z0-9_])', t):
        if m not in SHIPPED and '__' not in m[:-3] and not f.endswith('reportType-meta.xml'): problems.append('%s names %s' % (os.path.basename(f), m)); break
chk = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check-list-views.js'), DEST], capture_output=True, text=True)
print(chk.stdout.strip())
if chk.returncode: problems.append('list views')
print('Built archive/anchor/restorable: %d components' % sum(len(v) for v in types.values()))
for p in problems: print('  - ' + p)
if any(not p.startswith('NOTE') for p in problems): sys.exit(1)

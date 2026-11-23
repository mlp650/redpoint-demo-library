#!/usr/bin/env python3
"""Builds archive/honc/restorable from the as-built Honc archive.

    python3 tools/demo-builder/honc-restorable/build.py

The archive (archive/honc/force-app, archive/honc/data) is read, never edited. The output is a demo folder that
scripts/install.sh can install:  bash scripts/install.sh archive/honc/restorable <org-alias>

What changes on the way, and why, is written up in archive/honc/restorable/README.md.
"""
import csv, io, json, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from opportunity_page import opportunity_page, compact_layout, assign_compact
from datetime import date

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'archive', 'honc', 'force-app')
DATA = os.path.join(ROOT, 'archive', 'honc', 'data')
OUT = os.path.join(ROOT, 'archive', 'honc', 'restorable')
MAIN = os.path.join(OUT, 'main', 'default')
DEMO_DAY = date(2026, 7, 9)          # the load day plays July 9, 2026: the reel's "Today" and "Yesterday" tasks
PREFIX = 'honc-'
NS = 'http://soap.sforce.com/2006/04/metadata'
problems = []


def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
def src(rel): return rd(os.path.join(SRC, rel))
def out(rel, t): wr(os.path.join(MAIN, rel), t)
def copy(rel, dest=None): out(dest or rel, src(rel))


def drop_blocks(xml, tag, test):
    """Remove every <tag>...</tag> block (non-nested tags only) whose text makes test(block) true."""
    pat = re.compile(r'[ \t]*<%s>(?:(?!<%s>).)*?</%s>\n?' % (tag, tag, tag), re.S)
    return pat.sub(lambda m: '' if test(m.group(0)) else m.group(0), xml)


# ---------------------------------------------------------------- metadata
if os.path.isdir(OUT):
    for d in ('main', 'manifest', 'data'):
        shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)

# App: own label so it isn't a second "Sales" in the App Launcher; Max Trans's McLeod Orders tab removed;
# the logo (a content asset) is not in the capture yet; Home opens the Honc dashboard page.
app = src('applications/Sales_Honc.app-meta.xml')
app = app.replace('<label>Sales</label>', '<label>Honc Sales</label>')
app = app.replace('    <tabs>McLeod_Order__c</tabs>\n', '')
app = re.sub(r'\s*<logo>[^<]*</logo>\s*<logoVersion>[^<]*</logoVersion>', '', app)
home_override = ('    <profileActionOverrides>\n'
                 '        <actionName>Tab</actionName>\n'
                 '        <content>Honc_Opportunties_and_Projects</content>\n'
                 '        <formFactor>Large</formFactor>\n'
                 '        <pageOrSobjectType>standard-home</pageOrSobjectType>\n'
                 '        <type>Flexipage</type>\n'
                 '        <profile>Admin</profile>\n'
                 '    </profileActionOverrides>\n')
app = app.replace('    <tabs>', home_override + '    <tabs>', 1)
# Opportunity: the captured app opens the org's Opportunity_Record_Page, which Max Trans rebuilt in October and an
# SDO has as its own busy page. Honc gets its own copy of the page as shown in the recording (21:04 - 23:37).
app = app.replace('<content>Opportunity_Record_Page</content>', '<content>Honc_Opportunity_Record_Page</content>')
out('applications/Sales_Honc.app-meta.xml', app)

# Home page: point the embedded dashboard at the Honc dashboard (the captured page names an SDO dashboard).
home = src('flexipages/Honc_Opportunties_and_Projects.flexipage-meta.xml')
home = home.replace('<value>CompanyPerformanceDashboard</value>', '<value>Honc_Opportunties_and_Projects</value>')
out('flexipages/Honc_Opportunties_and_Projects.flexipage-meta.xml', home)
copy('flexipages/Project_Record_Page.flexipage-meta.xml')
out('flexipages/Honc_Opportunity_Record_Page.flexipage-meta.xml', opportunity_page(
    'Honc Opportunity Record Page', 'Honc opportunity page as shown July 9, 2026 (rebuilt from the recording).',
    (['Name', 'AccountId', 'Amount', 'StageName', 'Days_Since_Proposal_Sent__c'],
     ['CloseDate', 'ForecastCategoryName', 'Probability', 'Proposal_Sent_Date__c']),
    'Opportunity Information',
    ['Description', 'Dock_Dimensions__c', 'Lift_Capacity_Required__c', 'Bottom_Condition__c', 'Power_Location_Electrical_Notes__c', 'Project_Status__c'],
    ['Approx_Sq_Ft__c', 'Water_Depth_ft__c', 'Access_Type__c', 'Notes_for_Estimating__c', 'Handoff_Status__c'],
    read_only=('Days_Since_Proposal_Sent__c',)))
copy('flexipages/Sales_UtilityBar.flexipage-meta.xml')

# Dashboard: the copy edited Jul 9 (the one in the reel), into the Honc folder. Folder share to the old user removed.
folder = src('dashboards/HoncDashboards.dashboardFolder-meta.xml')
folder = drop_blocks(folder, 'folderShares', lambda b: True)
out('dashboards/HoncDashboards.dashboardFolder-meta.xml', folder)
copy('dashboards/HoncAsShown/Honc_Opportunties_and_Projects.dashboard-meta.xml',
     'dashboards/HoncDashboards/Honc_Opportunties_and_Projects.dashboard-meta.xml')

# Reports: unchanged.
for f in sorted(os.listdir(os.path.join(SRC, 'reports', 'unfiled$public'))):
    copy('reports/unfiled$public/' + f)

# Layouts: leftovers from other demos and features this org may not have are taken out.
FOREIGN_FIELDS = {
    'Lane_Compatibility__c',                                   # Max Trans (Oct)
    'Bid_Due_Date__c', 'Loss_Reason__c', 'Loss_Reason_Notes__c', 'Notes__c', 'Equipment_Types__c',  # Jan SDO edits
    'Bid_No_Bid__c', 'Pursuit_Lead_Source__c', 'External_ID_Number__c',                             # pursuit demo
    'Territory2Id',                                            # territory management
}
FOREIGN_LISTS = ('Project_Role__c.', 'AccountAssignedTerritory2sRelatedList', 'AccountUserTerritory2RelatedList',
                 '<relatedList>Swarm</relatedList>')
for f in ('Account-Honc Account', 'Contact-Honc Contact', 'Lead-Honc Lead', 'Opportunity-Honc Layout',
          'Project__c-Honc Project Layout'):
    x = src('layouts/%s.layout-meta.xml' % f)
    x = drop_blocks(x, 'layoutItems', lambda b: any('<field>%s</field>' % ff in b for ff in FOREIGN_FIELDS))
    x = drop_blocks(x, 'relatedLists', lambda b: any(s in b for s in FOREIGN_LISTS))
    # Columns from other demos inside the related lists that stay (Bid/No Bid on the Project's Opportunities list).
    x = re.sub(r'[ \t]*<fields>(%s)</fields>\n' % '|'.join(re.escape(ff) for ff in FOREIGN_FIELDS), '', x)
    # Buttons for actions this package doesn't carry (the SheetRocks estimator, added in August).
    # Object-specific quick actions (Opportunity.Create_Quote, .Create_Quote_from_File, the estimator) are not in
    # this package and not in every SDO; global actions (New Task, Log a Call, Send Email) stay.
    x = drop_blocks(x, 'platformActionListItems',
                    lambda b: re.search(r'<actionName>\w+\.\w+</actionName>', b) is not None)
    # A column left with no items needs to stay as an empty column; nothing else to fix.
    out('layouts/%s.layout-meta.xml' % f, x)
    for ff in FOREIGN_FIELDS:
        if '<field>%s</field>' % ff in x: problems.append('%s still uses %s' % (f, ff))

# Objects and fields.
for obj in ('Activity', 'Contact', 'Opportunity', 'Quote', 'PricebookEntry'):
    d = os.path.join(SRC, 'objects', obj, 'fields')
    for f in sorted(os.listdir(d)):
        copy('objects/%s/fields/%s' % (obj, f))
# Opportunity.Project__c (a lookup made before Honc, used by 10 Honc opportunities) is not in the capture.
out('objects/Opportunity/fields/Project__c.field-meta.xml', '''<?xml version="1.0" encoding="UTF-8"?>
<CustomField xmlns="http://soap.sforce.com/2006/04/metadata">
    <fullName>Project__c</fullName>
    <deleteConstraint>SetNull</deleteConstraint>
    <externalId>false</externalId>
    <label>Project</label>
    <referenceTo>Project__c</referenceTo>
    <relationshipLabel>Opportunities</relationshipLabel>
    <relationshipName>Opportunities</relationshipName>
    <required>false</required>
    <trackFeedHistory>false</trackFeedHistory>
    <trackHistory>false</trackHistory>
    <type>Lookup</type>
</CustomField>
''')
# Project__c: the whole object, minus the import-ID field; plus the key field the loader matches on.
copy('objects/Project__c/Project__c.object-meta.xml')
for sub in ('fields', 'recordTypes', 'compactLayouts', 'listViews'):
    for f in sorted(os.listdir(os.path.join(SRC, 'objects', 'Project__c', sub))):
        if f.startswith('External_ID_Number__c'): continue
        copy('objects/Project__c/%s/%s' % (sub, f))
# A tab for Project, so "Honc – All Projects" can be reached (App Launcher > Projects). Not added to the app's
# navigation bar, which stays as it was shown.
out('tabs/Project__c.tab-meta.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<CustomTab xmlns="%s">\n'
    '    <customObject>true</customObject>\n    <motif>Custom24: Building</motif>\n</CustomTab>\n' % NS)
out('objects/Project__c/fields/RPDemo_Key__c.field-meta.xml',
    rd(os.path.join(ROOT, 'foundation', 'main', 'default', 'objects', 'Account', 'fields', 'RPDemo_Key__c.field-meta.xml')))

for rt in ('Account/recordTypes/Honc_Account', 'Contact/recordTypes/Honc_Contact', 'Lead/recordTypes/Honc_Lead',
           'Opportunity/recordTypes/Honc_Opportunity', 'Opportunity/recordTypes/Honc_Service_Check_In'):
    # Picklists tied to org features (gender, pronouns, buyer attributes, marital status) aren't in every SDO.
    x = src('objects/%s.recordType-meta.xml' % rt)
    x = drop_blocks(x, 'picklistValues', lambda b: re.search(
        r'<picklist>(Gender|GenderIdentity|Pronouns|BuyerAttributes|MaritalStatus)</picklist>', b) is not None)
    if rt.startswith('Opportunity/'):
        x = assign_compact(x, 'Honc_Opportunity_Compact')   # header as shown: Amount, Close Date, Opportunity Owner
    out('objects/%s.recordType-meta.xml' % rt, x)
copy('objects/Opportunity/businessProcesses/Honc Demo.businessProcess-meta.xml')
# Lead's "Sales Lead" process belongs to the SDO and is left as the org has it.
copy('objects/Contact/compactLayouts/Honc_Contact_Compact.compactLayout-meta.xml')
copy('objects/Lead/compactLayouts/Honc_Demo_Compact.compactLayout-meta.xml')
out('objects/Opportunity/compactLayouts/Honc_Opportunity_Compact.compactLayout-meta.xml', compact_layout('Honc_Opportunity_Compact', 'Honc Opportunity'))
# Account header: Max Trans swapped in its own fields in October. Rebuilt with fields Honc accounts have.
acc_compact = src('objects/Account/compactLayouts/Honc_Demo_Account_Compact.compactLayout-meta.xml')
acc_compact = re.sub(r'(\s*<fields>Name</fields>)(?:\s*<fields>[^<]*</fields>)+',
                     r'\1\n    <fields>Phone</fields>\n    <fields>BillingAddress</fields>', acc_compact)
out('objects/Account/compactLayouts/Honc_Demo_Account_Compact.compactLayout-meta.xml', acc_compact)
copy('objects/Task/fieldSets/SDO_MAPS_SF_Maps_Checkout_Example.fieldSet-meta.xml')
for p in ('Honc_Demo', 'Honc_Project'):
    copy('pathAssistants/%s.pathAssistant-meta.xml' % p)
for s in ('OpportunityStage', 'LeadSource'):
    copy('standardValueSets/%s.standardValueSet-meta.xml' % s)

# List views: one or more per object the demo loads, scoped to Honc's records, so every Honc record can be found
# without going through the org's pages. Rule for every demo: scripts/check-list-views.js fails the build without them.
def listview(obj, name, label, columns, filters):
    f = ''.join('    <filters>\n        <field>%s</field>\n        <operation>%s</operation>\n        <value>%s</value>\n'
                '    </filters>\n' % flt for flt in filters)
    out('objects/%s/listViews/%s.listView-meta.xml' % (obj, name),
        '<?xml version="1.0" encoding="UTF-8"?>\n<ListView xmlns="%s">\n    <fullName>%s</fullName>\n%s'
        '    <filterScope>Everything</filterScope>\n%s    <label>%s</label>\n</ListView>\n'
        % (NS, name, ''.join('    <columns>%s</columns>\n' % c for c in columns), f, label))

listview('Account', 'Honc_All_Accounts', 'Honc – All Accounts',
         ['ACCOUNT.NAME', 'ACCOUNT.PHONE1', 'ACCOUNT.ADDRESS1_STREET', 'ACCOUNT.ADDRESS1_CITY', 'ACCOUNT.ADDRESS1_STATE',
          'CORE.USERS.ALIAS'],
         [('ACCOUNT.RECORDTYPE', 'equals', 'Account.Honc_Account')])
listview('Contact', 'Honc_All_Contacts', 'Honc – All Contacts',
         ['FULL_NAME', 'ACCOUNT.NAME', 'CONTACT.PHONE1', 'CONTACT.EMAIL', 'Preferred_Contact_Channel__c',
          'Seasonal_Resident__c'],
         [('CONTACT.RECORDTYPE', 'equals', 'Contact.Honc_Contact')])
listview('Lead', 'Honc_All_Leads', 'Honc – All Leads',
         ['FULL_NAME', 'LEAD.COMPANY', 'LEAD.CITY', 'LEAD.PHONE', 'LEAD.STATUS', 'LEAD.LEAD_SOURCE', 'LEAD.RATING'],
         [('LEAD.RECORDTYPE', 'equals', 'Lead.Honc_Lead')])
OPP_COLS = ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT', 'OPPORTUNITY.CLOSE_DATE',
            'Proposal_Sent_Date__c', 'Days_Since_Proposal_Sent__c', 'Project_Status__c']
listview('Opportunity', 'Honc_All_Opportunities', 'Honc – All Opportunities', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Honc_Opportunity')])
listview('Opportunity', 'Honc_Quoted', 'Honc – Quoted (Proposal Sent)', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Honc_Opportunity'),
          ('OPPORTUNITY.STAGE_NAME', 'equals', 'Proposal/Quote')])
listview('Opportunity', 'Honc_Active_Builds', 'Honc – Active Builds', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Honc_Opportunity'),
          ('Project_Status__c', 'equals', 'Active')])
listview('Opportunity', 'Honc_Service_Check_Ins', 'Honc – Service Check-Ins',
         ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.CLOSE_DATE', 'Buiness_Line__c'],
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Honc_Service_Check_In')])
listview('Project__c', 'Honc_All_Projects', 'Honc – All Projects',
         ['NAME', 'Account__c', 'Status__c', 'Project_Type__c', 'Start_Date__c', 'Completion_Date__c', 'Project_Value__c'],
         [('RECORDTYPE', 'equals', 'Project__c.Honc_Project')])
listview('Quote', 'Honc_All_Quotes', 'Honc – All Quotes',
         ['QUOTE.NAME', 'QUOTE.QUOTENUMBER', 'QUOTE.STATUS', 'QUOTE.SUBTOTAL', 'QUOTE.EXPIRATIONDATE'],
         [('RPDemo_Key__c', 'startsWith', PREFIX)])
listview('Product2', 'Honc_All_Products', 'Honc – All Products',
         ['PRODUCT2.NAME', 'PRODUCT2.CUSTOMER_PRODUCT_ID', 'PRODUCT2.FAMILY', 'PRODUCT2.ACTIVE'],
         [('RPDemo_Key__c', 'startsWith', PREFIX)])

# Admin profile: Honc layouts and record types only. Honc_Opportunity's assignment pointed elsewhere by the time of
# the capture; the reel shows the Honc layout on Bennet, so both opportunity record types get it.
profile = '''<?xml version="1.0" encoding="UTF-8"?>
<Profile xmlns="http://soap.sforce.com/2006/04/metadata">
%s%s</Profile>
'''
la = [('Account-Honc Account', 'Account.Honc_Account'), ('Contact-Honc Contact', 'Contact.Honc_Contact'),
      ('Lead-Honc Lead', 'Lead.Honc_Lead'), ('Opportunity-Honc Layout', 'Opportunity.Honc_Opportunity'),
      ('Opportunity-Honc Layout', 'Opportunity.Honc_Service_Check_In'), ('Project__c-Honc Project Layout', None),
      ('Project__c-Honc Project Layout', 'Project__c.Honc_Project')]
la_xml = ''.join('    <layoutAssignments>\n        <layout>%s</layout>\n%s    </layoutAssignments>\n'
                 % (l, '        <recordType>%s</recordType>\n' % r if r else '') for l, r in la)
rts = ['Account.Honc_Account', 'Contact.Honc_Contact', 'Lead.Honc_Lead', 'Opportunity.Honc_Opportunity',
       'Opportunity.Honc_Service_Check_In', 'Project__c.Honc_Project']
rt_xml = ''.join('    <recordTypeVisibilities>\n        <default>%s</default>\n        <recordType>%s</recordType>\n'
                 '        <visible>true</visible>\n    </recordTypeVisibilities>\n'
                 % ('true' if r.startswith('Project__c') else 'false', r) for r in rts)
out('profiles/Admin.profile-meta.xml', profile % (la_xml, rt_xml))

# Access: one permission set with every Honc field, the Project object and the record types.
fields = []
for root, _, files in os.walk(os.path.join(MAIN, 'objects')):
    for f in files:
        if f.endswith('.field-meta.xml'):
            obj = os.path.basename(os.path.dirname(root))
            x = rd(os.path.join(root, f))
            if '<required>true</required>' in x or '<type>MasterDetail</type>' in x or '<formula>' in x and False: pass
            fields.append((obj, f[:-len('.field-meta.xml')], '<formula>' in x or '<type>Summary</type>' in x))
# The loader matches records on RPDemo_Key__c. The foundation deploys that field without access, so grant it here
# for every object Honc loads (in build-sdo another demo's permission set happened to cover the standard objects).
for obj in ('Account', 'Contact', 'Lead', 'Opportunity', 'Pricebook2', 'Product2', 'PricebookEntry', 'Quote',
            'QuoteLineItem', 'Activity'):
    fields.append((obj, 'RPDemo_Key__c', False))
fields = sorted(set(fields))
fp = ''.join('    <fieldPermissions>\n        <editable>%s</editable>\n        <field>%s.%s</field>\n'
             '        <readable>true</readable>\n    </fieldPermissions>\n'
             % ('false' if ro else 'true', 'Task' if o == 'Activity' else o, n) for o, n, ro in fields)
ps = '''<?xml version="1.0" encoding="UTF-8"?>
<PermissionSet xmlns="http://soap.sforce.com/2006/04/metadata">
    <applicationVisibilities>
        <application>Sales_Honc</application>
        <visible>true</visible>
    </applicationVisibilities>
    <description>Field and object access for the restored Honc archive.</description>
%s    <hasActivationRequired>false</hasActivationRequired>
    <label>Honc Archive Access</label>
    <objectPermissions>
        <allowCreate>true</allowCreate>
        <allowDelete>true</allowDelete>
        <allowEdit>true</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>true</modifyAllRecords>
        <object>Project__c</object>
        <viewAllRecords>true</viewAllRecords>
    </objectPermissions>
%s    <tabSettings>
        <tab>Project__c</tab>
        <visibility>Visible</visibility>
    </tabSettings>
</PermissionSet>
''' % (fp, ''.join('    <recordTypeVisibilities>\n        <recordType>%s</recordType>\n        <visible>true</visible>\n'
                   '    </recordTypeVisibilities>\n' % r for r in rts))
out('permissionsets/Honc_Archive_Access.permissionset-meta.xml', ps)

# ---------------------------------------------------------------- manifest
types = {}
def add(t, m): types.setdefault(t, set()).add(m)
for root, _, files in os.walk(MAIN):
    rel = os.path.relpath(root, MAIN).replace(os.sep, '/')
    for f in files:
        if rel == 'applications': add('CustomApplication', f.split('.')[0])
        elif rel == 'flexipages': add('FlexiPage', f.split('.')[0])
        elif rel == 'tabs': add('CustomTab', f.split('.')[0])
        elif rel == 'dashboards': add('Dashboard', f.split('.')[0])
        elif rel.startswith('dashboards/'): add('Dashboard', rel.split('/', 1)[1] + '/' + f.split('.')[0])
        elif rel.startswith('reports/'): add('Report', rel.split('/', 1)[1] + '/' + f.split('.')[0])
        elif rel == 'layouts': add('Layout', f[:-len('.layout-meta.xml')])
        elif rel == 'profiles': add('Profile', f.split('.')[0])
        elif rel == 'permissionsets': add('PermissionSet', f.split('.')[0])
        elif rel == 'pathAssistants': add('PathAssistant', f.split('.')[0])
        elif rel == 'standardValueSets': add('StandardValueSet', f.split('.')[0])
        elif rel.startswith('objects/'):
            parts = rel.split('/')
            obj = parts[1]
            if len(parts) == 2:
                add('CustomObject', obj)
                continue
            name = f.split('.')[0] if parts[2] != 'businessProcesses' else f[:-len('.businessProcess-meta.xml')]
            add({'fields': 'CustomField', 'recordTypes': 'RecordType', 'compactLayouts': 'CompactLayout',
                 'listViews': 'ListView', 'businessProcesses': 'BusinessProcess', 'fieldSets': 'FieldSet'}[parts[2]],
                '%s.%s' % (obj, name))
pkg = ['<?xml version="1.0" encoding="UTF-8"?>', '<Package xmlns="%s">' % NS]
for t in sorted(types):
    pkg.append('    <types>')
    pkg += ['        <members>%s</members>' % m for m in sorted(types[t])]
    pkg += ['        <name>%s</name>' % t, '    </types>']
pkg += ['    <version>62.0</version>', '</Package>', '']
wr(os.path.join(OUT, 'manifest', 'package.xml'), '\n'.join(pkg))

wr(os.path.join(OUT, 'demo.json'), json.dumps({
    'name': 'Honc archive (as shown Jul 9, 2026)',
    'buildOrg': 'demo-org',
    'permissionSets': ['Honc_Archive_Access'],
    'postInstall': [
        "App Launcher > Honc Sales. Home shows the Honc Opportunties and Projects dashboard; click Refresh on it once.",
        "Maps layers: build the three layers in archive/honc/restorable/README.md (Projects Underway, Opportunities - Working, Opportunities - Quoted).",
    ],
}, indent=2) + '\n')

# ---------------------------------------------------------------- data
def load(name):
    return list(csv.DictReader(open(os.path.join(DATA, name), encoding='utf-8-sig')))

def rel(d):
    """A date as an offset from demo day, so the load day plays July 9."""
    if not d: return ''
    y, m, dd = map(int, d[:10].split('-'))
    n = (date(y, m, dd) - DEMO_DAY).days
    return 'D%+d' % n

keys = {}
def key(kind, rid, n):
    k = '%s%s-%04d' % (PREFIX, kind, n)
    keys[rid] = k
    return k

def write(name, cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator='\n')
    w.writerow(cols)
    for r in rows: w.writerow([r.get(c, '') for c in cols])
    wr(os.path.join(OUT, 'data', name), buf.getvalue())

accounts = load('01_accounts.csv')
A_COLS = ['RPDemo_Key__c', 'Name', 'Type', 'Phone', 'BillingStreet', 'BillingCity', 'BillingStateCode',
          'BillingPostalCode', 'BillingCountryCode', 'BillingLatitude', 'BillingLongitude', 'Description']

def country(v):
    # Honc's export holds "USA" and "United States"; codes work with or without State/Country picklists (load.js adapts).
    return 'US' if v in ('USA', 'United States', 'US') else v

rows = []
for i, a in enumerate(accounts, 1):
    r = {c: a.get(c, '') for c in A_COLS}; r['RPDemo_Key__c'] = key('acct', a['Id'], i)
    r['BillingStateCode'] = a['BillingState']; r['BillingCountryCode'] = country(a['BillingCountry'])
    rows.append(r)
write('01_Account.csv', A_COLS, rows)

contacts = load('02_contacts.csv')
C_COLS = ['RPDemo_Key__c', 'FirstName', 'LastName', 'Salutation', 'Title', 'Email', 'Phone', 'MobilePhone',
          'AccountId@Account', 'MailingStreet', 'MailingCity', 'MailingState', 'MailingPostalCode', 'Description',
          'Preferred_Contact_Channel__c', 'Preferred__c', 'Seasonal_Resident__c']
rows = []
for i, c in enumerate(contacts, 1):
    r = {k: c.get(k, '') for k in C_COLS}; r['RPDemo_Key__c'] = key('con', c['Id'], i)
    r['AccountId@Account'] = keys.get(c['AccountId'], '')
    if c['AccountId'] and not r['AccountId@Account']: problems.append('contact %s: account not exported' % c['Id'])
    rows.append(r)
write('02_Contact.csv', C_COLS, rows)

leads = load('03_leads.csv')
L_COLS = ['RPDemo_Key__c', 'FirstName', 'LastName', 'Company', 'Title', 'Email', 'Phone', 'MobilePhone', 'Street',
          'City', 'StateCode', 'PostalCode', 'CountryCode', 'Latitude', 'Longitude', 'Status', 'LeadSource', 'Rating',
          'Description']
rows = []
for i, l in enumerate(leads, 1):
    r = {k: l.get(k, '') for k in L_COLS}; r['RPDemo_Key__c'] = key('lead', l['Id'], i)
    r['StateCode'] = l['State']; r['CountryCode'] = country(l['Country'])
    # Ten leads have no company (homeowners). Lead needs one unless the org runs Person Accounts; use their name.
    if not r['Company']: r['Company'] = '%s %s Residence' % (l['FirstName'], l['LastName'])
    rows.append(r)
write('03_Lead.csv', L_COLS, rows)

projects = load('05_projects.csv')
P_COLS = ['RPDemo_Key__c', 'Name', 'Project_Name__c', 'Address__c', 'Status__c', 'Project_Type__c', 'Source__c',
          'Start_Date__c', 'Completion_Date__c', 'Bid_Date__c', 'Project_Value__c', 'Account__c@Account']
rows = []
for i, p in enumerate(projects, 1):
    r = {k: p.get(k, '') for k in P_COLS}; r['RPDemo_Key__c'] = key('proj', p['Id'], i)
    for d in ('Start_Date__c', 'Completion_Date__c', 'Bid_Date__c'): r[d] = rel(p[d])
    r['Account__c@Account'] = keys.get(p['Account__c'], '')
    rows.append(r)
write('04_Project.csv', P_COLS, rows)

pbs = load('06_price_books.csv')
write('05_Pricebook2.csv', ['RPDemo_Key__c', 'Name', 'IsActive', 'Description'],
      [{'RPDemo_Key__c': key('pb', p['Id'], i), 'Name': p['Name'], 'IsActive': p['IsActive'],
        'Description': p['Description']} for i, p in enumerate(pbs, 1)])

products = load('07_products.csv')
pbes = load('08_price_book_entries.csv')
lines = load('10_quote_lines.csv')
# Four quote lines (three on Bennet Dock Quote, from Jul 8) use products made before the HONC- codes, so the export
# missed them. They are rebuilt from the quote lines: same name, a Standard Price Book entry at the quoted price.
known_pbe = {p['Id'] for p in pbes}
for l in lines:
    if l['PricebookEntryId'] in known_pbe: continue
    if l['Product2Id'] not in {p['Id'] for p in products}:
        products.append({'Id': l['Product2Id'], 'Name': l['Product2.Name'], 'ProductCode': l['Product2.ProductCode'],
                         'Family': '', 'Description': '', 'IsActive': 'true', 'QuantityUnitOfMeasure': ''})
    pbes.append({'Id': l['PricebookEntryId'], 'Pricebook2Id': 'STANDARD', 'Product2Id': l['Product2Id'],
                 'UnitPrice': l['UnitPrice'], 'IsActive': 'true', 'UseStandardPrice': 'false', 'Parse_Match_Key__c': ''})
    known_pbe.add(l['PricebookEntryId'])
write('06_Product2.csv', ['RPDemo_Key__c', 'Name', 'ProductCode', 'Family', 'Description', 'IsActive',
                          'QuantityUnitOfMeasure'],
      [dict({k: p[k] for k in ('Name', 'ProductCode', 'Family', 'Description', 'IsActive', 'QuantityUnitOfMeasure')},
            RPDemo_Key__c=key('prod', p['Id'], i)) for i, p in enumerate(products, 1)])

std, cus = [], []
for p in pbes:
    is_std = p['Pricebook2Id'] not in keys
    r = {'Pricebook2Id@Pricebook2': 'STANDARD' if is_std else keys[p['Pricebook2Id']],
         'Product2Id@Product2': keys[p['Product2Id']], 'UnitPrice': p['UnitPrice'], 'IsActive': p['IsActive'],
         'Parse_Match_Key__c': p['Parse_Match_Key__c']}
    if not is_std: r['UseStandardPrice'] = p['UseStandardPrice']
    (std if is_std else cus).append((p, r))
PBE_COLS = ['RPDemo_Key__c', 'Pricebook2Id@Pricebook2', 'Product2Id@Product2', 'UnitPrice', 'IsActive',
            'Parse_Match_Key__c']
write('07_PricebookEntry_Standard.csv', PBE_COLS,
      [dict(r, RPDemo_Key__c=key('pbestd', p['Id'], i)) for i, (p, r) in enumerate(std, 1)])
write('08_PricebookEntry.csv', PBE_COLS + ['UseStandardPrice'],
      [dict(r, RPDemo_Key__c=key('pbe', p['Id'], i)) for i, (p, r) in enumerate(cus, 1)])

quotes = load('09_quotes.csv')
opp_pb = {}
for q in quotes:
    if q['Pricebook2Id']:
        opp_pb[q['OpportunityId']] = keys.get(q['Pricebook2Id'], 'STANDARD')

opps = load('04_opportunities.csv')
O_COLS = ['RPDemo_Key__c', 'Name', 'AccountId@Account', 'RecordTypeId@RecordType', 'StageName', 'Amount', 'CloseDate',
          'Probability', 'Type', 'LeadSource', 'NextStep', 'Description', 'Pricebook2Id@Pricebook2', 'Project__c@Project__c',
          'Buiness_Line__c', 'Proposal_Sent_Date__c', 'Dock_Dimensions__c', 'Approx_Sq_Ft__c', 'Lift_Capacity_Required__c',
          'Water_Depth_ft__c', 'Bottom_Condition__c', 'Access_Type__c', 'Power_Location_Electrical_Notes__c',
          'Notes_for_Estimating__c', 'Handoff_Status__c', 'Handoff_Sent_Date__c', 'BuilderTrend_Job__c',
          'Project_Status__c']
STAGE_FIX = {'Estimating': 'On-Site Complete'}   # added after the demo, not in the Honc Demo sales process
rows = []
for i, o in enumerate(opps, 1):
    r = {k: o.get(k, '') for k in O_COLS}; r['RPDemo_Key__c'] = key('opp', o['Id'], i)
    r['AccountId@Account'] = keys.get(o['AccountId'], '')
    r['RecordTypeId@RecordType'] = o['RecordType.DeveloperName']
    r['StageName'] = STAGE_FIX.get(o['StageName'], o['StageName'])
    r['CloseDate'] = rel(o['CloseDate'])
    for d in ('Proposal_Sent_Date__c', 'Handoff_Sent_Date__c'): r[d] = rel(o[d])
    r['Project__c@Project__c'] = keys.get(o['Project__c'], '')
    r['Pricebook2Id@Pricebook2'] = opp_pb.get(o['Id'], '')
    if not r['AccountId@Account']: problems.append('opportunity %s: account not exported' % o['Name'])
    rows.append(r)
write('09_Opportunity.csv', O_COLS, rows)

Q_COLS = ['RPDemo_Key__c', 'Name', 'OpportunityId@Opportunity', 'Pricebook2Id@Pricebook2', 'Status', 'ExpirationDate',
          'Description', 'Estimate_Version__c', 'Estimate_Date__c']
rows = []
for i, q in enumerate(quotes, 1):
    r = {k: q.get(k, '') for k in Q_COLS}; r['RPDemo_Key__c'] = key('quote', q['Id'], i)
    r['OpportunityId@Opportunity'] = keys[q['OpportunityId']]
    r['Pricebook2Id@Pricebook2'] = keys.get(q['Pricebook2Id'], 'STANDARD') if q['Pricebook2Id'] else ''
    r['ExpirationDate'] = rel(q['ExpirationDate']); r['Estimate_Date__c'] = rel(q['Estimate_Date__c'])
    rows.append(r)
write('10_Quote.csv', Q_COLS, rows)

QL_COLS = ['RPDemo_Key__c', 'QuoteId@Quote', 'PricebookEntryId@PricebookEntry', 'Quantity', 'UnitPrice', 'Discount',
           'Description', 'ServiceDate']
rows = []
for i, l in enumerate(lines, 1):
    r = {k: l.get(k, '') for k in QL_COLS}; r['RPDemo_Key__c'] = key('qli', l['Id'], i)
    r['QuoteId@Quote'] = keys[l['QuoteId']]; r['PricebookEntryId@PricebookEntry'] = keys[l['PricebookEntryId']]
    r['ServiceDate'] = rel(l['ServiceDate'])
    rows.append(r)
write('11_QuoteLineItem.csv', QL_COLS, rows)

T_COLS = ['RPDemo_Key__c', 'Subject', 'Status', 'Priority', 'ActivityDate', 'TaskSubtype', 'Type', 'WhatId@', 'WhoId@',
          'Description', 'Access_Type__c', 'Approx_Sq_Ft__c', 'Bottom_Condition__c', 'Dock_Dimensions__c',
          'Lift_Capacity_Needed__c', 'Notes_for_Estimating__c', 'Power_Location_Electrical_Notes__c', 'Water_Depth_ft__c']
OBJ = {'006': 'Opportunity', '001': 'Account', '00Q': 'Lead', '003': 'Contact'}
rows = []
n = 0
for fname in ('11_tasks_accounts.csv', '12_tasks_opportunities.csv', '13_tasks_leads.csv', '14_tasks_contacts.csv'):
    for t in load(fname):
        n += 1
        r = {k: t.get(k, '') for k in T_COLS}; r['RPDemo_Key__c'] = '%stask-%04d' % (PREFIX, n)
        r['ActivityDate'] = rel(t['ActivityDate'])
        for col, fld in (('WhatId@', 'WhatId'), ('WhoId@', 'WhoId')):
            v = t[fld]
            r[col] = '%s:%s' % (OBJ[v[:3]], keys[v]) if v and v in keys else ''
            if v and v not in keys: problems.append('task %s: %s not exported' % (t['Subject'], v))
        rows.append(r)
write('12_Task.csv', T_COLS, rows)

plan = {
    'keyPrefix': PREFIX,
    'steps': [
        {'file': '01_Account.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': 'Honc_Account'},
        {'file': '02_Contact.csv', 'object': 'Contact', 'mode': 'upsert', 'recordType': 'Honc_Contact'},
        {'file': '03_Lead.csv', 'object': 'Lead', 'mode': 'upsert', 'recordType': 'Honc_Lead'},
        {'file': '04_Project.csv', 'object': 'Project__c', 'mode': 'upsert', 'recordType': 'Honc_Project'},
        {'file': '05_Pricebook2.csv', 'object': 'Pricebook2', 'mode': 'upsert'},
        {'file': '06_Product2.csv', 'object': 'Product2', 'mode': 'upsert'},
        {'file': '07_PricebookEntry_Standard.csv', 'object': 'PricebookEntry', 'mode': 'upsert',
         'replaceWhere': "RPDemo_Key__c LIKE 'honc-pbestd-%'"},
        {'file': '08_PricebookEntry.csv', 'object': 'PricebookEntry', 'mode': 'upsert',
         'replaceWhere': "RPDemo_Key__c LIKE 'honc-pbe-%'"},
        {'file': '09_Opportunity.csv', 'object': 'Opportunity', 'mode': 'upsert'},
        {'file': '10_Quote.csv', 'object': 'Quote', 'mode': 'upsert'},
        {'file': '11_QuoteLineItem.csv', 'object': 'QuoteLineItem', 'mode': 'upsert'},
        {'file': '12_Task.csv', 'object': 'Task', 'mode': 'replace'},
    ],
    'check': [
        {'label': 'Bennet (the opportunity in the reel)', 'file': '09_Opportunity.csv',
         'match': {'Name': 'Bennet — Dock + 10k Lift'},
         'fields': ['StageName', 'Access_Type__c', 'Handoff_Status__c', 'Water_Depth_ft__c']},
    ],
}
wr(os.path.join(OUT, 'data', 'load-plan.json'), json.dumps(plan, indent=2, ensure_ascii=False) + '\n')

counts = {f: sum(1 for _ in open(os.path.join(OUT, 'data', f), encoding='utf-8')) - 1
          for f in sorted(os.listdir(os.path.join(OUT, 'data'))) if f.endswith('.csv')}
print('Built archive/honc/restorable')
print('  metadata: %d components' % sum(len(v) for v in types.values()))
for f, c in counts.items(): print('  %-34s %4d rows' % (f, c))
import subprocess
chk = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check-list-views.js'), OUT], capture_output=True, text=True)
print(chk.stdout.rstrip())
if chk.returncode: problems.append('list views missing (see above)')
if problems:
    print('PROBLEMS:'); [print('  - ' + p) for p in problems]; sys.exit(1)

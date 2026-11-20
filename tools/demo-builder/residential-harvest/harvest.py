#!/usr/bin/env python3
"""Harvests the Honc archive into the generic Residential Contractor demo type.

    python3 tools/demo-builder/residential-harvest/harvest.py

Reads archive/honc/restorable (the copy that installs clean) and writes demo-types/residential-contractor.
README.md, demo.json, maps-setup.md and demo-script.md in the demo type are written by hand and left alone.

Decided Nov 19, 2026: generalize, don't just rename. Honc built docks and boat lifts; the demo type is a residential
remodeler/builder (kitchens and baths, decks and outdoor living, additions, roofing and exterior, service).
  - Every Honc API name gets a generic name with the RPDemo ending; the app is "Residential Contractor".
  - Marine-only fields go (Water Depth, Lift Capacity, Parse Match Key, the Project fields from older demos).
    The rest are renamed: Dock Dimensions -> Project Dimensions, Access Type -> Site Access, Bottom Condition ->
    Existing Condition, Power Location -> Utilities / Electrical Notes, BuilderTrend Job -> Production Job #,
    Business Line -> Line of Work.
  - Project__c (shared with an older demo) becomes the demo's own object, Residential_Project_RPDemo__c, with a tab.
  - The Maps check-out form is the demo's own field set (Site_Visit_Check_Out_RPDemo), so the SDO's stays as it is.
  - Every name, description, note, task, product and quote in the data is rewritten for the new trades. Customer
    names, addresses, amounts, stages and dates are kept.
  - Record keys honc-... -> res-...
Checks at the end fail the run if Honc or a marine word survives, an API name passes 40 characters, or a loaded
object has no list view.
"""
import csv, io, json, os, re, shutil, subprocess, sys
from urllib.parse import quote

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'archive', 'honc', 'restorable')
SMAIN = os.path.join(SRC, 'main', 'default')
DEST = os.path.join(ROOT, 'demo-types', 'residential-contractor')
DMAIN = os.path.join(DEST, 'main', 'default')
HAND_WRITTEN = {'README.md', 'demo.json', 'maps-setup.md', 'demo-script.md'}
NS = 'http://soap.sforce.com/2006/04/metadata'
PREFIX = 'res-'
problems = []


def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)


def drop_blocks(xml, tag, test):
    pat = re.compile(r'[ \t]*<%s>(?:(?!<%s>).)*?</%s>\n?' % (tag, tag, tag), re.S)
    return pat.sub(lambda m: '' if test(m.group(0)) else m.group(0), xml)


# =============================================================== 1. names
OBJ = 'Residential_Project_RPDemo__c'
# Field renames, by object. None = dropped.
OPP_FIELDS = {
    'Access_Type__c': 'Site_Access_RPDemo__c', 'Approx_Sq_Ft__c': 'Approx_Sq_Ft_RPDemo__c',
    'Bottom_Condition__c': 'Existing_Condition_RPDemo__c', 'BuilderTrend_Job__c': 'Production_Job_RPDemo__c',
    'Buiness_Line__c': 'Line_of_Work_RPDemo__c', 'Days_Since_Proposal_Sent__c': 'Days_Since_Proposal_Sent_RPDemo__c',
    'Dock_Dimensions__c': 'Project_Dimensions_RPDemo__c', 'Handoff_Sent_Date__c': 'Handoff_Sent_Date_RPDemo__c',
    'Handoff_Status__c': 'Handoff_Status_RPDemo__c', 'Notes_for_Estimating__c': 'Notes_for_Estimating_RPDemo__c',
    'Power_Location_Electrical_Notes__c': 'Utilities_Notes_RPDemo__c', 'Project_Status__c': 'Project_Status_RPDemo__c',
    'Project__c': 'Project_RPDemo__c', 'Proposal_Sent_Date__c': 'Proposal_Sent_Date_RPDemo__c',
    'Lift_Capacity_Required__c': None, 'Water_Depth_ft__c': None,
}
ACT_FIELDS = {
    'Access_Type__c': 'Site_Access_RPDemo__c', 'Approx_Sq_Ft__c': 'Approx_Sq_Ft_RPDemo__c',
    'Bottom_Condition__c': 'Existing_Condition_RPDemo__c', 'Dock_Dimensions__c': 'Project_Dimensions_RPDemo__c',
    'Notes_for_Estimating__c': 'Notes_for_Estimating_RPDemo__c',
    'Power_Location_Electrical_Notes__c': 'Utilities_Notes_RPDemo__c',
    'Lift_Capacity_Needed__c': None, 'Water_Depth_ft__c': None,
}
CON_FIELDS = {'Preferred_Contact_Channel__c': 'Preferred_Contact_Channel_RPDemo__c',
              'Preferred__c': 'Preferred_Contact_Time_RPDemo__c', 'Seasonal_Resident__c': 'Seasonal_Resident_RPDemo__c'}
QUOTE_FIELDS = {'Estimate_Date__c': 'Estimate_Date_RPDemo__c', 'Estimate_Version__c': 'Estimate_Version_RPDemo__c'}
PROJ_FIELDS = {'Account__c': 'Account_RPDemo__c', 'Address__c': 'Address_RPDemo__c', 'Status__c': 'Status_RPDemo__c',
               'Start_Date__c': 'Start_Date_RPDemo__c', 'Completion_Date__c': 'Completion_Date_RPDemo__c',
               'Project_Value__c': 'Project_Value_RPDemo__c', 'RPDemo_Key__c': 'RPDemo_Key__c',
               'Bid_Date__c': None, 'Latitude__c': None, 'Longitude__c': None, 'Project_Name__c': None,
               'Project_Type__c': None, 'Source__c': None}
LABELS = {  # new field labels (by new API name)
    'Site_Access_RPDemo__c': 'Site Access', 'Existing_Condition_RPDemo__c': 'Existing Condition',
    'Production_Job_RPDemo__c': 'Production Job #', 'Line_of_Work_RPDemo__c': 'Line of Work',
    'Project_Dimensions_RPDemo__c': 'Project Dimensions', 'Utilities_Notes_RPDemo__c': 'Utilities / Electrical Notes',
    'Preferred_Contact_Time_RPDemo__c': 'Preferred Contact Time',
}
# Picklist values that change (field -> {old: new}); a value missing from the map is kept.
VALUES = {
    'Site_Access_RPDemo__c': {'Barge Only': 'Backyard Only', 'Land Crane': 'Equipment Required',
                              'Vacant Lot Adjacent': 'Easy Driveway Access'},
    'Existing_Condition_RPDemo__c': {'Soft': 'Poor', 'Sandy': 'Fair', 'Rocky': 'Good'},
    'Handoff_Status_RPDemo__c': {'Sent to BuilderTrend': 'Sent to Production'},
    'Line_of_Work_RPDemo__c': {'Dock': 'Kitchen & Bath', 'Lift': 'Deck & Outdoor Living',
                               'Dock + Lift': 'Addition', 'Seawall': 'Roofing & Exterior'},
}
LINE_VALUES = ['Kitchen & Bath', 'Deck & Outdoor Living', 'Addition', 'Roofing & Exterior', 'Service']

RT = {'Honc_Account': ('Residential_Customer_RPDemo', 'Residential Customer'),
      'Honc_Contact': ('Residential_Contact_RPDemo', 'Residential Contact'),
      'Honc_Lead': ('Residential_Lead_RPDemo', 'Residential Lead'),
      'Honc_Opportunity': ('Residential_Job_RPDemo', 'Residential Job'),
      'Honc_Service_Check_In': ('Residential_Service_RPDemo', 'Service Visit'),
      'Honc_Project': ('Residential_Project_RPDemo', 'Residential Project')}
LAYOUTS = {'Account-Honc Account': 'Account-Residential Customer (RPDemo)',
           'Contact-Honc Contact': 'Contact-Residential Contact (RPDemo)',
           'Lead-Honc Lead': 'Lead-Residential Lead (RPDemo)',
           'Opportunity-Honc Layout': 'Opportunity-Residential Job (RPDemo)',
           'Project__c-Honc Project Layout': OBJ + '-Project Layout'}
COMPACT = {'Honc_Demo_Account_Compact': ('Residential_Account_Compact_RPDemo', 'Residential Customer'),
           'Honc_Contact_Compact': ('Residential_Contact_Compact_RPDemo', 'Residential Contact'),
           'Honc_Demo_Compact': ('Residential_Lead_Compact_RPDemo', 'Residential Lead'),
           'Custom_Compact_Layout': ('Residential_Project_Compact_RPDemo', 'Residential Project')}
REPORTS = {'Active_Build_I0h': ('Residential_Active_Builds_RPDemo', 'Active Builds'),
           'Open_Pipeline_by_Stage_fFf': ('Residential_Pipeline_by_Stage_RPDemo', 'Open Pipeline by Stage'),
           'Quotes_From_Over_60_Days_Ago_GCj': ('Residential_Quotes_Over_60_Days_RPDemo', 'Quotes Over 60 Days Old'),
           'Quotes_Out_Aging_ZfE': ('Residential_Quotes_Aging_RPDemo', 'Quotes Out - Aging'),
           'Quotes_Untouched_30_Days_fDe': ('Residential_Quotes_Untouched_30_RPDemo', 'Quotes Untouched 30+ Days'),
           'Sales_Year_to_Date_hJz': ('Residential_Sales_YTD_RPDemo', 'Sales - Year to Date'),
           'Service_Pipeline_Rs3': ('Residential_Service_Pipeline_RPDemo', 'Service Pipeline'),
           'WinLoss_This_Year_MM6': ('Residential_Win_Loss_RPDemo', 'Win/Loss This Year')}
REPORT_FOLDER = 'Residential_RPDemo'
DASH_FOLDER = 'Residential_Dashboards_RPDemo'
DASH = 'Residential_Pipeline_RPDemo'
HOME = 'Residential_Home_RPDemo'
APP = 'Residential_RPDemo'
UTIL = 'Residential_UtilityBar_RPDemo'
PROJ_PAGE = 'Residential_Project_RPDemo'
FIELDSET = 'Site_Visit_Check_Out_RPDemo'
PROCESS = 'Residential Sales RPDemo'
PATHS = {'Honc_Demo': ('Residential_Job_Path_RPDemo', 'Residential Job'),
         'Honc_Project': ('Residential_Project_Path_RPDemo', 'Residential Project')}
PERMSET = 'Residential_Access_RPDemo'


def field_map_for(obj):
    return {'Opportunity': OPP_FIELDS, 'Activity': ACT_FIELDS, 'Task': ACT_FIELDS, 'Contact': CON_FIELDS,
            'Quote': QUOTE_FIELDS, 'Project__c': PROJ_FIELDS}.get(obj, {})


def rename_fields(text, fmap, prefix=''):
    for old, new in sorted(fmap.items(), key=lambda kv: -len(kv[0])):
        if new: text = re.sub(r'(?<![A-Za-z0-9_])%s%s(?![A-Za-z0-9_])' % (re.escape(prefix), re.escape(old)),
                              prefix + new, text)
    return text


def common(text):
    """Renames that apply in every configuration file."""
    for old, (new, _) in RT.items():
        text = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % old, new, text)
    for old, (new, _) in COMPACT.items():
        text = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % old, new, text)
    for old, new in LAYOUTS.items():
        text = text.replace('<layout>%s</layout>' % old, '<layout>%s</layout>' % new)
    text = text.replace('Honc Demo', PROCESS)
    for old, (new, _) in REPORTS.items():
        text = text.replace('unfiled$public/' + old, REPORT_FOLDER + '/' + new)
    text = text.replace('Honc_Opportunties_and_Projects', HOME)
    text = text.replace('Sales_UtilityBar', UTIL).replace('Project_Record_Page', PROJ_PAGE)
    # The Project object: only where the object is meant. Opportunity's lookup field is also called Project__c,
    # and that one is renamed with the Opportunity fields.
    text = re.sub(r'(?<![A-Za-z0-9_.])Project__c(?=\.)', OBJ, text)
    text = re.sub(r'<(referenceTo|sobjectType|entityName|object|tab)>Project__c<', r'<\1>%s<' % OBJ, text)
    text = rename_fields(text, PROJ_FIELDS, OBJ + '.')
    return text


def strip_dropped(text, names, prefix=''):
    """Remove one-line elements that name a dropped field (search columns, compact layout fields, list columns)."""
    for n in names:
        text = re.sub(r'\n[ \t]*<(\w+)>%s%s</\1>' % (re.escape(prefix), re.escape(n)), '', text)
    return text

DROPPED_OPP = [k for k, v in OPP_FIELDS.items() if v is None]
DROPPED_PROJ = [k for k, v in PROJ_FIELDS.items() if v is None]


def picklist_values(text, fname):
    for old, new in VALUES.get(fname, {}).items():
        text = text.replace('<fullName>%s</fullName>' % old, '<fullName>%s</fullName>' % new)
        text = text.replace('<label>%s</label>' % old, '<label>%s</label>' % new)
    return text


# =============================================================== 2. configuration
if os.path.isdir(DEST):
    for name in os.listdir(DEST):
        if name in HAND_WRITTEN: continue
        p = os.path.join(DEST, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)


def src(rel): return rd(os.path.join(SMAIN, rel))
def out(rel, t): wr(os.path.join(DMAIN, rel), t)


# Fields
for obj, fmap in (('Opportunity', OPP_FIELDS), ('Activity', ACT_FIELDS), ('Contact', CON_FIELDS),
                  ('Quote', QUOTE_FIELDS), ('Project__c', PROJ_FIELDS)):
    for f in sorted(os.listdir(os.path.join(SMAIN, 'objects', obj, 'fields'))):
        old = f[:-len('.field-meta.xml')]
        new = fmap.get(old, old)
        if new is None: continue
        x = src('objects/%s/fields/%s' % (obj, f))
        x = x.replace('<fullName>%s</fullName>' % old, '<fullName>%s</fullName>' % new, 1)
        x = rename_fields(x, fmap)                 # formulas that name other fields
        x = common(x)
        if new in LABELS: x = re.sub(r'<label>[^<]*</label>', '<label>%s</label>' % LABELS[new], x, count=1)
        x = picklist_values(x, new)
        if new == 'Line_of_Work_RPDemo__c':        # one value per trade, in a sensible order
            vals = ''.join('            <value>\n                <fullName>%s</fullName>\n                <default>false</default>\n'
                           '                <label>%s</label>\n            </value>\n' % (v.replace('&', '&amp;'), v.replace('&', '&amp;'))
                           for v in LINE_VALUES)
            x = re.sub(r'(<valueSetDefinition>\s*(?:<sorted>[^<]*</sorted>\s*)?)(?:<value>.*?</value>\s*)+',
                       lambda m: m.group(1) + '\n' + vals + '        ', x, flags=re.S)
        if obj == 'Project__c' and new == 'Account_RPDemo__c':
            x = re.sub(r'<relationshipName>[^<]*', '<relationshipName>Residential_Projects', x)
            x = re.sub(r'<relationshipLabel>[^<]*', '<relationshipLabel>Residential Projects', x)
        if obj == 'Opportunity' and new == 'Project_RPDemo__c':
            x = x.replace('<relationshipName>Opportunities<', '<relationshipName>Residential_Jobs<')
            # The field rename above also caught the target object's name; point it at the demo's Project object.
            x = re.sub(r'<referenceTo>[^<]*</referenceTo>', '<referenceTo>%s</referenceTo>' % OBJ, x)
        dest_obj = OBJ if obj == 'Project__c' else obj
        out('objects/%s/fields/%s.field-meta.xml' % (dest_obj, new), x)

# The demo's own Project object, with a tab.
x = strip_dropped(src('objects/Project__c/Project__c.object-meta.xml'), DROPPED_PROJ)
x = rename_fields(common(x), PROJ_FIELDS)
out('objects/%s/%s.object-meta.xml' % (OBJ, OBJ), x)
out('tabs/%s.tab-meta.xml' % OBJ, '<?xml version="1.0" encoding="UTF-8"?>\n<CustomTab xmlns="%s">\n'
    '    <customObject>true</customObject>\n    <motif>Custom24: Building</motif>\n</CustomTab>\n' % NS)

# Record types, business process, compact layouts, paths
for rel in ['objects/Account/recordTypes/Honc_Account', 'objects/Contact/recordTypes/Honc_Contact',
            'objects/Lead/recordTypes/Honc_Lead', 'objects/Opportunity/recordTypes/Honc_Opportunity',
            'objects/Opportunity/recordTypes/Honc_Service_Check_In', 'objects/Project__c/recordTypes/Honc_Project']:
    obj, old = rel.split('/')[1], rel.split('/')[-1]
    new, label = RT[old]
    x = common(src(rel + '.recordType-meta.xml'))
    x = re.sub(r'<label>[^<]*</label>', '<label>%s</label>' % label, x, count=1)
    fmap = field_map_for(obj)
    x = drop_blocks(x, 'picklistValues', lambda b: any('<picklist>%s</picklist>' % d in b for d, v in fmap.items() if v is None))
    x = rename_fields(x, fmap)

    def fix_values(m):
        b = m.group(0)
        pk = re.search(r'<picklist>([^<]*)</picklist>', b).group(1)
        if pk == 'Line_of_Work_RPDemo__c':
            vals = ''.join('        <values>\n            <fullName>%s</fullName>\n            <default>false</default>\n'
                           '        </values>\n' % quote(v, safe=' ') for v in LINE_VALUES)   # record types URL-encode values
            return re.sub(r'(\s*<values>.*</values>)', '\n' + vals.rstrip('\n'), b, count=1, flags=re.S)
        for o, n in VALUES.get(pk, {}).items():
            b = b.replace('<fullName>%s</fullName>' % o, '<fullName>%s</fullName>' % n)
        return b
    x = re.sub(r'<picklistValues>.*?</picklistValues>', fix_values, x, flags=re.S)
    out('objects/%s/recordTypes/%s.recordType-meta.xml' % (OBJ if obj == 'Project__c' else obj, new), x)
out('objects/Opportunity/businessProcesses/%s.businessProcess-meta.xml' % PROCESS,
    common(src('objects/Opportunity/businessProcesses/Honc Demo.businessProcess-meta.xml')))
for rel, obj in (('objects/Account/compactLayouts/Honc_Demo_Account_Compact', 'Account'),
                 ('objects/Contact/compactLayouts/Honc_Contact_Compact', 'Contact'),
                 ('objects/Lead/compactLayouts/Honc_Demo_Compact', 'Lead'),
                 ('objects/Project__c/compactLayouts/Custom_Compact_Layout', 'Project__c')):
    old = rel.split('/')[-1]
    new, label = COMPACT[old]
    x = strip_dropped(src(rel + '.compactLayout-meta.xml'), [k for k, v in field_map_for(obj).items() if v is None])
    x = rename_fields(common(x), field_map_for(obj))
    x = x.replace('<fullName>%s</fullName>' % old, '<fullName>%s</fullName>' % new)
    x = re.sub(r'<label>[^<]*</label>', '<label>%s</label>' % label, x, count=1)
    out('objects/%s/compactLayouts/%s.compactLayout-meta.xml' % (OBJ if obj == 'Project__c' else obj, new), x)
for old, (new, label) in PATHS.items():
    x = rename_fields(common(src('pathAssistants/%s.pathAssistant-meta.xml' % old)), PROJ_FIELDS)
    x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>' + label, x)
    out('pathAssistants/%s.pathAssistant-meta.xml' % new, x)

# Layouts
for old, new in LAYOUTS.items():
    obj = old.split('-')[0]
    x = common(src('layouts/%s.layout-meta.xml' % old))
    fmap = field_map_for(obj)
    dropped = [k for k, v in fmap.items() if v is None]
    x = drop_blocks(x, 'layoutItems', lambda b: any('<field>%s</field>' % d in b for d in dropped))
    x = rename_fields(x, fmap)
    x = strip_dropped(x, DROPPED_OPP, 'Opportunity.')
    x = strip_dropped(x, DROPPED_OPP)
    x = rename_fields(x, OPP_FIELDS, 'Opportunity.')         # columns of opportunity related lists
    out('layouts/%s.layout-meta.xml' % new, x)

# Task field set for the Maps check-out: the demo's own, so the SDO's stays as it is.
x = src('objects/Task/fieldSets/SDO_MAPS_SF_Maps_Checkout_Example.fieldSet-meta.xml')
x = drop_blocks(x, 'displayedFields', lambda b: any('<field>%s</field>' % d in b for d, v in ACT_FIELDS.items() if v is None))
x = rename_fields(x, ACT_FIELDS)
x = x.replace('SDO_MAPS_SF_Maps_Checkout_Example', FIELDSET)
x = re.sub(r'<label>[^<]*</label>', '<label>Site Visit Check-Out</label>', x, count=1)
x = re.sub(r'<description>[^<]*</description>', '<description>Fields captured at check-out of a site visit in Salesforce Maps.</description>', x)
if '<fullName>' not in x:
    x = x.replace('<FieldSet xmlns="%s">' % NS, '<FieldSet xmlns="%s">\n    <fullName>%s</fullName>' % (NS, FIELDSET))
out('objects/Task/fieldSets/%s.fieldSet-meta.xml' % FIELDSET, x)

# Pages and app
x = common(src('flexipages/Honc_Opportunties_and_Projects.flexipage-meta.xml'))
x = x.replace('<value>%s</value>' % HOME, '<value>%s</value>' % DASH)       # the embedded dashboard
x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>Residential Home', x)
out('flexipages/%s.flexipage-meta.xml' % HOME, x)
x = rename_fields(common(src('flexipages/Project_Record_Page.flexipage-meta.xml')), PROJ_FIELDS, 'Record.')
x = re.sub(r'Record(Account|Address|Status|Start_Date|Completion_Date|Project_Value)_cField',
           lambda m: 'Record%s_RPDemo_cField' % m.group(1), x)
x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>Residential Project', x)
out('flexipages/%s.flexipage-meta.xml' % PROJ_PAGE, x)
x = common(src('flexipages/Sales_UtilityBar.flexipage-meta.xml'))
x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>Residential Utility Bar', x)
out('flexipages/%s.flexipage-meta.xml' % UTIL, x)

x = common(src('applications/Sales_Honc.app-meta.xml'))
x = x.replace('<label>Honc Sales</label>', '<label>Residential Contractor</label>')
x = re.sub(r'<headerColor>[^<]*', '<headerColor>#2F5D50', x)
x = re.sub(r'<description>[^<]*</description>\s*', '', x)
x = x.replace('    <tabs>standard-Opportunity</tabs>\n',
              '    <tabs>standard-Opportunity</tabs>\n    <tabs>standard-Quote</tabs>\n    <tabs>%s</tabs>\n' % OBJ)
out('applications/%s.app-meta.xml' % APP, x)

# Reports and dashboard
for old, (new, label) in REPORTS.items():
    x = common(src('reports/unfiled$public/%s.report-meta.xml' % old))
    x = rename_fields(x, OPP_FIELDS, 'Opportunity.')
    x = re.sub(r'<name>[^<]*</name>', '<name>%s</name>' % label.replace('&', '&amp;'), x, count=1) \
        if re.search(r'^\s*<name>', x, re.M) else x
    # Every report is scoped to the demo's record types (one report wasn't, in the original).
    if '<column>RECORDTYPE</column>' not in x:
        x = x.replace('        <criteriaItems>', '        <criteriaItems>\n            <column>RECORDTYPE</column>\n'
                      '            <columnToColumn>false</columnToColumn>\n            <isUnlocked>true</isUnlocked>\n'
                      '            <operator>equals</operator>\n            <value>Opportunity.Residential_Job_RPDemo,'
                      'Opportunity.Residential_Service_RPDemo</value>\n        </criteriaItems>\n        <criteriaItems>', 1)
    out('reports/%s/%s.report-meta.xml' % (REPORT_FOLDER, new), x)
out('reports/%s.reportFolder-meta.xml' % REPORT_FOLDER, '<?xml version="1.0" encoding="UTF-8"?>\n<ReportFolder xmlns="%s">\n'
    '    <folderShares>\n        <accessLevel>View</accessLevel>\n        <sharedTo>AllInternalUsers</sharedTo>\n'
    '        <sharedToType>Organization</sharedToType>\n    </folderShares>\n    <name>Residential</name>\n</ReportFolder>\n' % NS)
out('dashboards/%s.dashboardFolder-meta.xml' % DASH_FOLDER, '<?xml version="1.0" encoding="UTF-8"?>\n<DashboardFolder xmlns="%s">\n'
    '    <folderShares>\n        <accessLevel>View</accessLevel>\n        <sharedTo>AllInternalUsers</sharedTo>\n'
    '        <sharedToType>Organization</sharedToType>\n    </folderShares>\n    <name>Residential Dashboards</name>\n</DashboardFolder>\n' % NS)
x = common(src('dashboards/HoncDashboards/Honc_Opportunties_and_Projects.dashboard-meta.xml'))
x = rename_fields(x, OPP_FIELDS, 'Opportunity.')
x = re.sub(r'<title>Honc[^<]*</title>', '<title>Residential Pipeline &amp; Projects</title>', x)
out('dashboards/%s/%s.dashboard-meta.xml' % (DASH_FOLDER, DASH), x)

for s in ('OpportunityStage', 'LeadSource'):
    out('standardValueSets/%s.standardValueSet-meta.xml' % s, src('standardValueSets/%s.standardValueSet-meta.xml' % s))

# List views
def listview(obj, name, label, columns, filters):
    f = ''.join('    <filters>\n        <field>%s</field>\n        <operation>%s</operation>\n        <value>%s</value>\n'
                '    </filters>\n' % flt for flt in filters)
    out('objects/%s/listViews/%s.listView-meta.xml' % (obj, name),
        '<?xml version="1.0" encoding="UTF-8"?>\n<ListView xmlns="%s">\n    <fullName>%s</fullName>\n%s'
        '    <filterScope>Everything</filterScope>\n%s    <label>%s</label>\n</ListView>\n'
        % (NS, name, ''.join('    <columns>%s</columns>\n' % c for c in columns), f, label))

listview('Account', 'Residential_All_Customers_RPDemo', 'Residential – All Customers',
         ['ACCOUNT.NAME', 'ACCOUNT.PHONE1', 'ACCOUNT.ADDRESS1_STREET', 'ACCOUNT.ADDRESS1_CITY', 'ACCOUNT.ADDRESS1_STATE',
          'CORE.USERS.ALIAS'], [('ACCOUNT.RECORDTYPE', 'equals', 'Account.Residential_Customer_RPDemo')])
listview('Contact', 'Residential_All_Contacts_RPDemo', 'Residential – All Contacts',
         ['FULL_NAME', 'ACCOUNT.NAME', 'CONTACT.PHONE1', 'CONTACT.EMAIL', 'Preferred_Contact_Channel_RPDemo__c',
          'Seasonal_Resident_RPDemo__c'], [('CONTACT.RECORDTYPE', 'equals', 'Contact.Residential_Contact_RPDemo')])
listview('Lead', 'Residential_All_Leads_RPDemo', 'Residential – All Leads',
         ['FULL_NAME', 'LEAD.COMPANY', 'LEAD.CITY', 'LEAD.PHONE', 'LEAD.STATUS', 'LEAD.LEAD_SOURCE', 'LEAD.RATING'],
         [('LEAD.RECORDTYPE', 'equals', 'Lead.Residential_Lead_RPDemo')])
OPP_COLS = ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'Line_of_Work_RPDemo__c', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT',
            'OPPORTUNITY.CLOSE_DATE', 'Days_Since_Proposal_Sent_RPDemo__c', 'Project_Status_RPDemo__c']
listview('Opportunity', 'Residential_All_Jobs_RPDemo', 'Residential – All Jobs', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Residential_Job_RPDemo')])
listview('Opportunity', 'Residential_Quoted_RPDemo', 'Residential – Quoted (Proposal Sent)', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Residential_Job_RPDemo'),
          ('OPPORTUNITY.STAGE_NAME', 'equals', 'Proposal/Quote')])
listview('Opportunity', 'Residential_Active_Builds_RPDemo', 'Residential – Active Builds', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Residential_Job_RPDemo'),
          ('Project_Status_RPDemo__c', 'equals', 'Active')])
listview('Opportunity', 'Residential_Service_Visits_RPDemo', 'Residential – Service Visits',
         ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT', 'OPPORTUNITY.CLOSE_DATE'],
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Residential_Service_RPDemo')])
listview(OBJ, 'Residential_All_Projects_RPDemo', 'Residential – All Projects',
         ['NAME', 'Account_RPDemo__c', 'Status_RPDemo__c', 'Start_Date_RPDemo__c', 'Completion_Date_RPDemo__c',
          'Project_Value_RPDemo__c'], [])
listview(OBJ, 'Residential_Underway_RPDemo', 'Residential – Projects Underway',
         ['NAME', 'Account_RPDemo__c', 'Status_RPDemo__c', 'Start_Date_RPDemo__c', 'Completion_Date_RPDemo__c',
          'Project_Value_RPDemo__c'], [('Status_RPDemo__c', 'equals', 'Project Underway')])
listview('Quote', 'Residential_All_Quotes_RPDemo', 'Residential – All Quotes',
         ['QUOTE.NAME', 'QUOTE.QUOTENUMBER', 'QUOTE.STATUS', 'QUOTE.SUBTOTAL', 'QUOTE.EXPIRATIONDATE',
          'Estimate_Version_RPDemo__c'], [('RPDemo_Key__c', 'startsWith', PREFIX)])
listview('Product2', 'Residential_Price_List_RPDemo', 'Residential – Price List',
         ['PRODUCT2.NAME', 'PRODUCT2.CUSTOMER_PRODUCT_ID', 'PRODUCT2.FAMILY', 'PRODUCT2.ACTIVE'],
         [('RPDemo_Key__c', 'startsWith', PREFIX)])

# Admin profile and permission set
la = [('Account-Residential Customer (RPDemo)', 'Account.Residential_Customer_RPDemo'),
      ('Contact-Residential Contact (RPDemo)', 'Contact.Residential_Contact_RPDemo'),
      ('Lead-Residential Lead (RPDemo)', 'Lead.Residential_Lead_RPDemo'),
      ('Opportunity-Residential Job (RPDemo)', 'Opportunity.Residential_Job_RPDemo'),
      ('Opportunity-Residential Job (RPDemo)', 'Opportunity.Residential_Service_RPDemo'),
      (OBJ + '-Project Layout', None), (OBJ + '-Project Layout', OBJ + '.Residential_Project_RPDemo')]
rts = [r for _, r in la if r]
rts = sorted(set(rts))
out('profiles/Admin.profile-meta.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Profile xmlns="%s">\n%s%s</Profile>\n' % (
    NS, ''.join('    <layoutAssignments>\n        <layout>%s</layout>\n%s    </layoutAssignments>\n'
                % (l, '        <recordType>%s</recordType>\n' % r if r else '') for l, r in la),
    ''.join('    <recordTypeVisibilities>\n        <default>%s</default>\n        <recordType>%s</recordType>\n'
            '        <visible>true</visible>\n    </recordTypeVisibilities>\n' % ('true' if r.startswith(OBJ) else 'false', r)
            for r in rts)))
fields = set()
for root, _, files in os.walk(os.path.join(DMAIN, 'objects')):
    for f in files:
        if f.endswith('.field-meta.xml'):
            obj = os.path.basename(os.path.dirname(root))
            x = rd(os.path.join(root, f))
            fields.add(('Task' if obj == 'Activity' else obj, f[:-len('.field-meta.xml')], '<formula>' in x))
for obj in ('Account', 'Contact', 'Lead', 'Opportunity', 'Pricebook2', 'Product2', 'PricebookEntry', 'Quote',
            'QuoteLineItem', 'Task'):
    fields.add((obj, 'RPDemo_Key__c', False))
out('permissionsets/%s.permissionset-meta.xml' % PERMSET, '''<?xml version="1.0" encoding="UTF-8"?>
<PermissionSet xmlns="%s">
    <applicationVisibilities>
        <application>%s</application>
        <visible>true</visible>
    </applicationVisibilities>
    <description>Access to the Residential Contractor demo: app, fields, the Project object and record types.</description>
%s    <hasActivationRequired>false</hasActivationRequired>
    <label>Residential Access (RPDemo)</label>
    <objectPermissions>
        <allowCreate>true</allowCreate>
        <allowDelete>true</allowDelete>
        <allowEdit>true</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>true</modifyAllRecords>
        <object>%s</object>
        <viewAllRecords>true</viewAllRecords>
    </objectPermissions>
%s    <tabSettings>
        <tab>%s</tab>
        <visibility>Visible</visibility>
    </tabSettings>
</PermissionSet>
''' % (NS, APP, ''.join('    <fieldPermissions>\n        <editable>%s</editable>\n        <field>%s.%s</field>\n'
                         '        <readable>true</readable>\n    </fieldPermissions>\n' % ('false' if ro else 'true', o, n)
                         for o, n, ro in sorted(fields)), OBJ,
       ''.join('    <recordTypeVisibilities>\n        <recordType>%s</recordType>\n        <visible>true</visible>\n'
               '    </recordTypeVisibilities>\n' % r for r in rts), OBJ))

# Manifest
types = {}
def add(t, m): types.setdefault(t, set()).add(m)
SUB = {'fields': 'CustomField', 'recordTypes': 'RecordType', 'compactLayouts': 'CompactLayout', 'listViews': 'ListView',
       'businessProcesses': 'BusinessProcess', 'fieldSets': 'FieldSet'}
for root, _, files in os.walk(DMAIN):
    rel = os.path.relpath(root, DMAIN).replace(os.sep, '/')
    for f in files:
        base = re.sub(r'\.[A-Za-z]+-meta\.xml$', '', f)
        top = rel.split('/')[0]
        if rel == 'applications': add('CustomApplication', base)
        elif rel == 'flexipages': add('FlexiPage', base)
        elif rel == 'tabs': add('CustomTab', base)
        elif rel in ('dashboards', 'reports'): add('Dashboard' if top == 'dashboards' else 'Report', base)
        elif top in ('dashboards', 'reports'): add('Dashboard' if top == 'dashboards' else 'Report', rel.split('/', 1)[1] + '/' + base)
        elif rel == 'layouts': add('Layout', base)
        elif rel == 'profiles': add('Profile', base)
        elif rel == 'permissionsets': add('PermissionSet', base)
        elif rel == 'pathAssistants': add('PathAssistant', base)
        elif rel == 'standardValueSets': add('StandardValueSet', base)
        elif top == 'objects':
            parts = rel.split('/')
            if len(parts) == 2: add('CustomObject', parts[1])
            else: add(SUB[parts[2]], '%s.%s' % (parts[1], base))
pkg = ['<?xml version="1.0" encoding="UTF-8"?>', '<Package xmlns="%s">' % NS]
for t in sorted(types):
    pkg += ['    <types>'] + ['        <members>%s</members>' % m for m in sorted(types[t])] + ['        <name>%s</name>' % t, '    </types>']
pkg += ['    <version>62.0</version>', '</Package>', '']
wr(os.path.join(DEST, 'manifest', 'package.xml'), '\n'.join(pkg))

# =============================================================== 3. data
def load(name): return list(csv.DictReader(open(os.path.join(SRC, 'data', name), encoding='utf-8')))
def write(name, cols, rows):
    buf = io.StringIO(); w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
    for r in rows: w.writerow([r.get(c, '') for c in cols])
    wr(os.path.join(DEST, 'data', name), buf.getvalue())
def rekey(v): return re.sub(r'(?<![A-Za-z])honc-', PREFIX, v) if v else v
def pick(lst, n): return lst[n % len(lst)]
def num(key): return int(re.search(r'(\d+)$', key).group(1))

# Each job is a scope and a matching description, so the name and the story agree.
JOBS = {
    'Kitchen & Bath': [
        ('Kitchen Remodel', '{sq} sq ft kitchen. Wants an island, new cabinets and quartz tops.'),
        ('Primary Bath Remodel', 'Dated primary bath. Curbless shower, double vanity, heated floor.'),
        ('Kitchen + Pantry Refresh', 'New fronts, counters and lighting; turning a closet into a walk-in pantry.'),
        ('Guest Bath Update', 'Guest bath: tub to walk-in shower, new tile and vanity.'),
        ('Open-Concept Kitchen', 'Opening the kitchen to the family room; one wall may be load-bearing.'),
        ('Two-Bath Remodel', 'Both hall baths at once, same finishes. Bought the house this spring.')],
    'Deck & Outdoor Living': [
        ('Composite Deck', '{sq} sq ft composite deck off the back slider, with stairs to the yard.'),
        ('Screened Lanai', 'Wants the lanai screened, with a ceiling fan and lights.'),
        ('Deck + Pergola', 'New deck with a pergola over the seating area.'),
        ('Outdoor Kitchen', 'Outdoor kitchen with grill, sink and bar seating by the pool.'),
        ('Covered Patio', 'Roof over the existing patio, tied into the house.'),
        ('Deck Rebuild + Railing', 'Existing wood deck is soft in places. Rebuild in composite with new railing.')],
    'Addition': [
        ('Bedroom Addition', '{sq} sq ft bedroom and bath addition at the back of the house.'),
        ('Garage Conversion', 'Convert the two-car garage into living space with a half bath.'),
        ('Sunroom Addition', 'Sunroom on the existing slab; needs a structural check of the slab first.'),
        ('In-Law Suite', 'In-law suite with its own entrance. Parents moving in next year.'),
        ('Second-Story Addition', 'Second story over the garage: two bedrooms and a bath.')],
    'Roofing & Exterior': [
        ('Roof Replacement', 'Shingle roof at end of life; insurance asked for a replacement.'),
        ('Impact Windows + Doors', 'Impact windows and doors, whole house, before storm season.'),
        ('Siding + Trim', 'Siding and trim replacement on the street side; HOA approval needed.'),
        ('Roof + Gutters', 'Roof replacement plus seamless gutters.')],
    'Service': [
        ('Annual Maintenance Visit', 'Job completed last year. Follow-up visit: propose an annual maintenance agreement.'),
        ('Warranty Walkthrough', 'Warranty walkthrough at the one-year mark; check caulking, grout and finishes.'),
        ('Service Agreement Renewal', 'Past customer on the service plan; renewal due.'),
        ('Punch-List Visit', 'A few punch-list items after the final walkthrough.')],
}
UTIL_NOTES = ['Panel in garage, 200A. Room for two new circuits.', 'Panel is 100A; likely upgrade for the new circuits.',
              'Gas line at the kitchen wall. Water heater in the garage.', 'Exterior outlet near the work area; GFCI needed.',
              'New construction: coordinate with the builder\'s electrician.', 'Existing service adequate.']
EST_NOTES = {
    'Kitchen & Bath': ['Price cabinets in two tiers. Confirm the island plumbing route.',
                       'Tile allowance $12/sq ft. Check for subfloor rot at the toilet.'],
    'Deck & Outdoor Living': ['Footings to code; check setback from the property line.',
                              'Price composite and PVC options. Include a railing upgrade line.'],
    'Addition': ['Needs engineered plans and a permit. Match the existing roofline.',
                 'Confirm the slab and add a dedicated HVAC zone.'],
    'Roofing & Exterior': ['Tear-off of one layer. Check the decking once exposed.',
                           'Measure every opening; two windows are non-standard sizes.'],
}
DIMS = {'Kitchen & Bath': ["14' x 16' kitchen", "10' x 12' bath", "12' x 18' kitchen + pantry"],
        'Deck & Outdoor Living': ["16' x 24' deck", "14' x 20' lanai", "12' x 16' pergola + kitchen"],
        'Addition': ["20' x 18' addition", "22' x 22' garage", "14' x 16' sunroom"],
        'Roofing & Exterior': ['2,400 sq ft roof, 6/12 pitch', '18 openings', '1,100 sq ft of siding']}

accounts = load('01_Account.csv'); contacts = load('02_Contact.csv'); leads = load('03_Lead.csv')
projects = load('04_Project.csv'); opps = load('09_Opportunity.csv'); quotes = load('10_Quote.csv')
lines = load('11_QuoteLineItem.csv'); tasks = load('12_Task.csv')
pb = load('05_Pricebook2.csv'); products = load('06_Product2.csv')
pbe_std = load('07_PricebookEntry_Standard.csv'); pbe = load('08_PricebookEntry.csv')

HERO = 'honc-opp-0005'          # Bennet: the opportunity the Honc demo walked through
line_of = {}
for o in opps:
    n = num(o['RPDemo_Key__c'])
    if o['RecordTypeId@RecordType'] == 'Honc_Service_Check_In': line = 'Service'
    elif o['RPDemo_Key__c'] == HERO: line = 'Kitchen & Bath'
    else: line = pick(LINE_VALUES[:4], n)
    line_of[o['RPDemo_Key__c']] = line

def surname(name):
    return re.split(r'\s+[—–-]\s+', name)[0].strip()

opp_name = {}
for o in opps:
    k = o['RPDemo_Key__c']; n = num(k); line = line_of[k]
    scope = pick(JOBS[line], n // 4)[0]
    if k == HERO: scope = 'Kitchen Remodel + Pantry'
    opp_name[k] = '%s — %s' % ('Bennett' if k == HERO else surname(o['Name']), scope)

proj_name = {}
rows = []
for o in opps:
    k = o['RPDemo_Key__c']; n = num(k); line = line_of[k]
    r = {}
    for col, v in o.items():
        new = OPP_FIELDS.get(col, col) if col.endswith('__c') or col.endswith('__c@Project__c') else col
        if col == 'Project__c@Project__c': new = 'Project_RPDemo__c@' + OBJ
        if new is None: continue
        r[new] = v
    r['RPDemo_Key__c'] = rekey(k); r['AccountId@Account'] = rekey(o['AccountId@Account'])
    r['RecordTypeId@RecordType'] = RT[o['RecordTypeId@RecordType']][0]
    r['Pricebook2Id@Pricebook2'] = rekey(o['Pricebook2Id@Pricebook2'])
    r['Project_RPDemo__c@' + OBJ] = rekey(o['Project__c@Project__c'])
    r['Name'] = opp_name[k]
    r['Line_of_Work_RPDemo__c'] = line
    sq = o['Approx_Sq_Ft__c'] or str(180 + (n * 37) % 420)
    r['Description'] = pick(JOBS[line], n // 4)[1].format(sq=sq)
    if k == HERO: r['Description'] = 'Website inquiry. Bought the house in May; wants the kitchen opened up with an island and a walk-in pantry.'
    r['Project_Dimensions_RPDemo__c'] = pick(DIMS[line], n) if o['Dock_Dimensions__c'] and line != 'Service' else ''
    r['Utilities_Notes_RPDemo__c'] = pick(UTIL_NOTES, n) if o['Power_Location_Electrical_Notes__c'] else ''
    r['Notes_for_Estimating_RPDemo__c'] = pick(EST_NOTES[line], n) if o['Notes_for_Estimating__c'] and line != 'Service' else ''
    for f, m in VALUES.items():
        if f in r and r[f] in m: r[f] = m[r[f]]
    if r.get('Production_Job_RPDemo__c'): r['Production_Job_RPDemo__c'] = r['Production_Job_RPDemo__c'].replace('BT-', 'JOB-')
    if o['Project__c@Project__c']: proj_name[o['Project__c@Project__c']] = opp_name[k].replace(' — ', ' ')
    rows.append(r)
O_COLS = [c for c in rows[0]]
write('09_Opportunity.csv', O_COLS, rows)

# Accounts: descriptions written from their main job.
acct_jobs = {}
for o in opps: acct_jobs.setdefault(o['AccountId@Account'], []).append(o)
STAGE_NOTE = {'Prospecting': 'new inquiry', 'Qualification': 'qualifying', 'On-Site Scheduled': 'site visit scheduled',
              'On-Site Complete': 'site visit done, estimate in progress', 'Proposal/Quote': 'proposal out',
              'Negotiation/Review': 'reviewing the proposal', 'Closed Won': 'signed', 'Closed Lost': 'went another way'}
rows = []
for a in accounts:
    r = dict(a); r['RPDemo_Key__c'] = rekey(a['RPDemo_Key__c'])
    jobs = [o for o in acct_jobs.get(a['RPDemo_Key__c'], []) if o['RecordTypeId@RecordType'] == 'Honc_Opportunity']
    if jobs:
        j = jobs[0]
        r['Description'] = '%s: %s.' % (opp_name[j['RPDemo_Key__c']].split(' — ')[1], STAGE_NOTE.get(j['StageName'], j['StageName'].lower()))
    else:
        r['Description'] = 'Past customer. Good candidate for a service visit or a referral ask.'
    rows.append(r)
write('01_Account.csv', list(accounts[0].keys()), rows)

rows = []
for c in contacts:
    r = {}
    for col, v in c.items():
        r[CON_FIELDS.get(col, col)] = v
    r['RPDemo_Key__c'] = rekey(c['RPDemo_Key__c']); r['AccountId@Account'] = rekey(c['AccountId@Account'])
    r['Description'] = ''
    rows.append(r)
write('02_Contact.csv', list(rows[0].keys()), rows)

LEAD_DESCS = [
    'Wants a quote on a kitchen remodel; cabinets and counters, keep the layout.',
    'Asking about a composite deck, roughly 300 sq ft, off the back of the house.',
    'Primary bath remodel. Walk-in shower instead of the tub.',
    'Roof is 20 years old; insurance renewal asked for an inspection.',
    'Thinking about a sunroom or screened lanai. Early research.',
    'Garage conversion for a home office and guest room.',
    'Impact windows before hurricane season. Whole house.',
    'Outdoor kitchen and pergola by the pool.',
]
rows = []
for l in leads:
    r = dict(l); n = num(l['RPDemo_Key__c']); r['RPDemo_Key__c'] = rekey(l['RPDemo_Key__c'])
    r['Description'] = pick(LEAD_DESCS, n)
    r['Email'] = r['Email'].replace('.boats@', '.home@')
    rows.append(r)
write('03_Lead.csv', list(leads[0].keys()), rows)

rows = []
for p in projects:
    r = {}
    for col, v in p.items():
        base = col.split('@')[0]
        new = PROJ_FIELDS.get(base, base)
        if new is None: continue
        r[new + ('@Account' if '@' in col else '')] = v
    r['RPDemo_Key__c'] = rekey(p['RPDemo_Key__c']); r['Account_RPDemo__c@Account'] = rekey(p['Account__c@Account'])
    r['Name'] = proj_name.get(p['RPDemo_Key__c'], 'Residential Project %d' % num(p['RPDemo_Key__c']))
    r['Address_RPDemo__c'] = ''
    rows.append(r)
write('04_Project.csv', list(rows[0].keys()), rows)

write('05_Pricebook2.csv', list(pb[0].keys()), [dict(p, RPDemo_Key__c=rekey(p['RPDemo_Key__c']), Name='Residential Price Book',
                                                     Description='Standard residential pricing') for p in pb])
PRODUCTS = {  # old name -> (new name, code, family)
    'Custom Scope Item': ('Custom Scope Item', 'RES-ALLOW', 'Allowance'),
    'Barge Mobilization': ('Equipment & Dumpster', 'RES-EQUIP', 'Site'),
    'Decking Upgrade': ('Premium Finish Upgrade', 'RES-FIN-UPG', 'Upgrade'),
    'Existing Dock Demolition': ('Demolition & Haul-Away', 'RES-DEMO', 'Site'),
    'Dock Construction': ('Construction - Base Scope', 'RES-BUILD', 'Construction'),
    'Boat Lift': ('Cabinetry & Fixtures Package', 'RES-FIXT', 'Construction'),
    'Boat Lift Upgrade': ('Appliance Package Upgrade', 'RES-APPL', 'Upgrade'),
    'Permitting and Survey': ('Permitting & Design', 'RES-PERMIT', 'Permitting'),
    'Handrail': ('Railing', 'RES-RAIL', 'Construction'),
    'Permitting': ('Permitting', 'RES-PERMIT-B', 'Permitting'),
    'Dock Spec': ('Design Spec', 'RES-SPEC', 'Permitting'),
    'Steel Cable Hand Rail': ('Cable Railing', 'RES-RAIL-CBL', 'Construction'),
}
rows = []
for p in products:
    name, code, fam = PRODUCTS[p['Name']]
    rows.append(dict(p, RPDemo_Key__c=rekey(p['RPDemo_Key__c']), Name=name, ProductCode=code, Family=fam, Description=''))
write('06_Product2.csv', list(products[0].keys()), rows)
cols = [c for c in pbe_std[0].keys() if c != 'Parse_Match_Key__c']
write('07_PricebookEntry_Standard.csv', cols, [{c: rekey(r[c]) for c in cols} for r in pbe_std])
cols = [c for c in pbe[0].keys() if c != 'Parse_Match_Key__c']
write('08_PricebookEntry.csv', cols, [{c: rekey(r[c]) for c in cols} for r in pbe])

QUOTE_NAMES = {'Dock Estimate B': ('Estimate B', 'Estimate for the kitchen and pantry scope.'),
               'Bennet Dock Quote': ('Bennett Kitchen Quote', '')}
rows = []
for q in quotes:
    r = {}
    for col, v in q.items(): r[QUOTE_FIELDS.get(col, col)] = rekey(v) if '@' in col or col == 'RPDemo_Key__c' else v
    if q['Name'] in QUOTE_NAMES: r['Name'], r['Description'] = QUOTE_NAMES[q['Name']]
    else: r['Description'] = ''
    rows.append(r)
write('10_Quote.csv', list(rows[0].keys()), rows)
rows = []
for l in lines:
    r = {c: rekey(v) if '@' in c or c == 'RPDemo_Key__c' else v for c, v in l.items()}
    r['Description'] = ''
    rows.append(r)
write('11_QuoteLineItem.csv', list(lines[0].keys()), rows)

TASK_SUBJECT = {'Website Inquiry Recieved': 'Website inquiry received',
                'Sent intro packet + nearby project photos': 'Sent intro packet + photos of nearby projects'}
rows = []
for t in tasks:
    r = {}
    for col, v in t.items():
        new = ACT_FIELDS.get(col, col)
        if new is None: continue
        r[new] = v
    r['RPDemo_Key__c'] = rekey(t['RPDemo_Key__c']); r['WhatId@'] = rekey(t['WhatId@']); r['WhoId@'] = rekey(t['WhoId@'])
    what = t['WhatId@'].split(':')[-1]
    if t['Subject'].startswith('Check In @') and what in opp_name: r['Subject'] = 'Check In @ ' + opp_name[what]
    r['Subject'] = TASK_SUBJECT.get(r['Subject'], r['Subject'])
    if t['Description']:
        r['Description'] = ('Spoke 15 min. Bought the house in May. Wants the kitchen opened up, an island and a '
                            'walk-in pantry. Budget around $60k. Site visit booked.')
    for f, m in VALUES.items():
        if f in r and r[f] in m: r[f] = m[r[f]]
    if r.get('Project_Dimensions_RPDemo__c'): r['Project_Dimensions_RPDemo__c'] = "14' x 16' kitchen"
    rows.append(r)
write('12_Task.csv', list(rows[0].keys()), rows)

plan = json.load(open(os.path.join(SRC, 'data', 'load-plan.json'), encoding='utf-8'))
plan['keyPrefix'] = PREFIX
for s in plan['steps']:
    if 'recordType' in s: s['recordType'] = RT[s['recordType']][0]
    if s['object'] == 'Project__c': s['object'] = OBJ
    if 'replaceWhere' in s: s['replaceWhere'] = s['replaceWhere'].replace("'honc-", "'" + PREFIX)
plan['check'] = [{'label': 'Bennett (the hero job)', 'file': '09_Opportunity.csv',
                  'match': {'Name': opp_name[HERO]},
                  'fields': ['StageName', 'Line_of_Work_RPDemo__c', 'Site_Access_RPDemo__c', 'Handoff_Status_RPDemo__c']}]
wr(os.path.join(DEST, 'data', 'load-plan.json'), json.dumps(plan, indent=2, ensure_ascii=False) + '\n')

# =============================================================== 4. checks
BANNED = re.compile(r'honc|dock|boat|barge|seawall|marine|piling|canopy|tiki|buildertrend|whaler|sea ray|'
                    r'water depth|lift capacity|lift\b|\blifts\b', re.I)
for root, _, files in os.walk(DEST):
    for f in files:
        if f in HAND_WRITTEN: continue
        p = os.path.join(root, f)
        t = rd(p)
        for m in BANNED.finditer(t + ' ' + f):
            ctx = (t + ' ' + f)[max(0, m.start() - 40):m.end() + 40].replace('\n', ' ')
            if 'Upgrade' in ctx and m.group(0).lower() == 'lift': continue
            problems.append('%s: "%s" in ...%s...' % (os.path.relpath(p, DEST), m.group(0), ctx))
            break
for t, ms in types.items():
    for m in ms:
        name = m.split('/')[-1].split('.')[-1]
        if t in ('CustomField', 'CustomObject', 'ListView', 'RecordType', 'Report', 'Dashboard', 'CompactLayout',
                 'FlexiPage', 'PathAssistant', 'CustomApplication', 'PermissionSet', 'FieldSet') and len(name) > 40:
            problems.append('%s %s is over 40 characters' % (t, m))
for root, _, files in os.walk(os.path.join(DMAIN, 'objects')):
    for f in files:
        if f.endswith('.listView-meta.xml'):
            lbl = re.search(r'<label>([^<]*)', rd(os.path.join(root, f))).group(1)
            if len(lbl) > 40: problems.append('list view label over 40: ' + lbl)
chk = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check-list-views.js'), DEST], capture_output=True, text=True)
print(chk.stdout.rstrip())
if chk.returncode: problems.append('list views missing')

print('Harvested demo-types/residential-contractor: %d components' % sum(len(v) for v in types.values()))
for f in sorted(os.listdir(os.path.join(DEST, 'data'))):
    if f.endswith('.csv'):
        print('  %-34s %4d rows' % (f, sum(1 for _ in open(os.path.join(DEST, 'data', f), encoding='utf-8')) - 1))
if problems:
    print('PROBLEMS:'); [print('  - ' + p) for p in problems[:60]]; sys.exit(1)

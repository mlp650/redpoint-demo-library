#!/usr/bin/env python3
"""Harvests the ExServ archive into the generic Commercial Services demo type.

    python3 tools/demo-builder/commercial-services-harvest/harvest.py

Reads archive/exserv (force-app and data, captured Nov 19, 2026) and writes demo-types/commercial-services.
README.md, demo.json and maps-setup.md in the demo type are written by hand and left alone.

Keep/cut agreed Nov 19, 2026:
  - App "Commercial Services"; record keys cs-; every API name ends in RPDemo; demo company "Summit".
  - Account record types Building, Tenant and Property Company (ExServ's management and owner companies had the
    Customer record type). Building and tenant fields kept; Building_Class__c (which held Number of Floors) is renamed
    Number_of_Floors_RPDemo__c. Lookup relationship names are the demo's own (CS_...).
  - Opportunity record type Commercial Project with ExServ's six-step Path; estimating fields kept.
  - Closed Won -> work order flow kept, limited to the demo's record type; building address flow kept; escalation and
    completed-with-issues emails go to the user who triggered them, with generic text. "Needs Escalation" is added as
    a Work Step status (ExServ relabelled "Not Applicable"). Completed-with-issues fires on update only, so loading
    data never sends mail.
  - Cut: Job Items, the Test Status and Needs Escalation (Create Case) actions, the FSL mobile page templates, ExServ's
    Demo ID and Data Quality fields, the theme, May sample data, Anchor.
  - Field Service setup loaded as records (work type, work plan template and steps, selection rule, operating hours,
    time slots, territory). Service resources are not loaded: they need licensed users (post-install step).
  - Data: ExServ's June-July records. Work orders are generated for recent Closed Won deals, with appointments staged
    around load day. Dates are relative to the demo day, Jul 21, 2026.
Checks at the end fail the run if ExServ survives, an API name passes 40 characters, or a loaded object has no list view.
"""
import csv, io, json, os, re, shutil, subprocess, sys
from datetime import date, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'archive', 'exserv')
SMAIN = os.path.join(SRC, 'force-app')
DEST = os.environ.get('HARVEST_DEST') or os.path.join(ROOT, 'demo-types', 'commercial-services')   # exserv-restorable builds into a temp folder
DMAIN = os.path.join(DEST, 'main', 'default')
HAND_WRITTEN = {'README.md', 'demo.json', 'maps-setup.md', 'demo-script.md'}
NS = 'http://soap.sforce.com/2006/04/metadata'
PREFIX = 'cs-'
ANCHOR = date(2026, 7, 21)           # demo day: every date is stored relative to it
problems = []


def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
def src(rel): return rd(os.path.join(SMAIN, rel))
def out(rel, t): wr(os.path.join(DMAIN, rel), t)
def xml(body, root): return '<?xml version="1.0" encoding="UTF-8"?>\n<%s xmlns="%s">\n%s</%s>\n' % (root, NS, body, root)
def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def drop_blocks(x, tag, test):
    pat = re.compile(r'[ \t]*<%s>(?:(?!<%s>).)*?</%s>\n?' % (tag, tag, tag), re.S)
    return pat.sub(lambda m: '' if test(m.group(0)) else m.group(0), x)


# =============================================================== 1. names
FIELDS = {  # old API name -> new (same name on every object it appears on); None = dropped
    'CoStar_Property_Id__c': 'CoStar_Property_Id_RPDemo__c', 'Building_CoStar_Property_Id__c': 'CoStar_Property_Id_RPDemo__c',
    'Building_Class__c': 'Number_of_Floors_RPDemo__c', 'Number_of_Floors__c': 'Number_of_Floors_RPDemo__c',
    'Elevator_Dimensions__c': 'Elevator_Dimensions_RPDemo__c', 'Loading_Dock_Access__c': 'Loading_Dock_Access_RPDemo__c',
    'Security_Requirements__c': 'Security_Requirements_RPDemo__c', 'Current_Tenant__c': 'Current_Tenant_RPDemo__c',
    'Property_Manager__c': 'Property_Manager_RPDemo__c', 'Building_Owner__c': 'Building_Owner_RPDemo__c',
    'Current_Building__c': 'Current_Building_RPDemo__c', 'Current_Suite__c': 'Current_Suite_RPDemo__c',
    'Lease_Commencement__c': 'Lease_Commencement_RPDemo__c', 'Lease_Expiration__c': 'Lease_Expiration_RPDemo__c',
    'Account_Grade__c': 'Account_Grade_RPDemo__c', 'Account_Tier__c': 'Account_Tier_RPDemo__c',
    'Target_Move_Date__c': 'Target_Move_Date_RPDemo__c',
    'Relationship_Status__c': 'Relationship_Status_RPDemo__c', 'Relationship_Start_Date__c': 'Relationship_Start_RPDemo__c',
    'Relationship_End_Date__c': 'Relationship_End_RPDemo__c', 'Start_Date__c': None, 'End_Date__c': None,
    'Building__c': 'Building_RPDemo__c', 'Crew_Size__c': 'Crew_Size_RPDemo__c', 'Estimated_Days__c': 'Estimated_Days_RPDemo__c',
    'Trucks_Required__c': 'Trucks_Required_RPDemo__c', 'On_Site_Dimensions__c': 'On_Site_Dimensions_RPDemo__c',
    'Site_Visit_Notes__c': 'Site_Visit_Notes_RPDemo__c',
    'Opportunity__c': 'Opportunity_RPDemo__c', 'Completion_Outcome__c': 'Completion_Outcome_RPDemo__c',
    'Technician_Notes__c': 'Technician_Notes_RPDemo__c', 'Product_Name__c': 'Product_Name_RPDemo__c',
    'Quantity__c': 'Quantity_RPDemo__c',
    'Demo_Account_ID__c': None, 'Demo_Contact_ID__c': None, 'Demo_Opportunity_ID__c': None,
    'Data_Quality_Score__c': None, 'Data_Quality_Description__c': None,
}
KEEP_FIELDS = {  # object -> fields the demo type ships (old names, from the archive)
    'Account': ['CoStar_Property_Id__c', 'Building_Class__c', 'Elevator_Dimensions__c', 'Loading_Dock_Access__c',
                'Security_Requirements__c', 'Current_Tenant__c', 'Property_Manager__c', 'Building_Owner__c',
                'Current_Building__c', 'Current_Suite__c', 'Lease_Commencement__c', 'Lease_Expiration__c',
                'Account_Grade__c', 'Account_Tier__c', 'Target_Move_Date__c'],
    'AccountContactRelation': ['Relationship_Status__c', 'Relationship_Start_Date__c', 'Relationship_End_Date__c'],
    'Lead': ['Building_CoStar_Property_Id__c'],
    'Opportunity': ['Building__c', 'Crew_Size__c', 'Estimated_Days__c', 'Trucks_Required__c', 'On_Site_Dimensions__c',
                    'Site_Visit_Notes__c'],
    'OpportunityLineItem': ['Product_Name__c'],
    'WorkOrder': ['Opportunity__c', 'Completion_Outcome__c', 'Number_of_Floors__c', 'Elevator_Dimensions__c',
                  'Loading_Dock_Access__c', 'Security_Requirements__c', 'Technician_Notes__c'],
    'WorkOrderLineItem': ['Product_Name__c', 'Quantity__c'],
}
RELATIONSHIPS = {  # new field -> (relationship name, related list label)
    'Current_Building_RPDemo__c': ('CS_Tenants', 'Tenants'),
    'Property_Manager_RPDemo__c': ('CS_Managed_Buildings', 'Managed Buildings'),
    'Building_Owner_RPDemo__c': ('CS_Owned_Buildings', 'Owned Buildings'),
    'Current_Tenant_RPDemo__c': ('CS_Occupied_Buildings', 'Occupied Buildings'),
    'Building_RPDemo__c': ('CS_Building_Opportunities', 'Building Opportunities'),
    'Opportunity_RPDemo__c': ('CS_Work_Orders', 'Work Orders'),
}
RELATED_LISTS = {'Accounts__r': 'CS_Tenants__r', 'Accounts1__r': 'CS_Managed_Buildings__r',
                 'Accounts2__r': 'CS_Owned_Buildings__r', 'Accounts3__r': 'CS_Occupied_Buildings__r',
                 'Opportunities__r': 'CS_Building_Opportunities__r', 'Work_Orders__r': 'CS_Work_Orders__r'}
RT_BUILDING, RT_TENANT, RT_COMPANY = 'Commercial_Building_RPDemo', 'Commercial_Tenant_RPDemo', 'Commercial_Company_RPDemo'
RT_OPP = 'Commercial_Project_RPDemo'
RT_CONTACT, RT_LEAD, RT_WO = 'Commercial_Contact_RPDemo', 'Commercial_Lead_RPDemo', 'Commercial_Work_Order_RPDemo'
RT_QUOTE = 'Commercial_Quote_RPDemo'
# Service Appointment can't have record types (no RecordTypeId on the object): its page is assigned in the app only.
PROCESS = 'Commercial Services RPDemo'
APP, HOME, UTIL = 'Commercial_Services_RPDemo', 'Commercial_Home_RPDemo', 'Commercial_UtilityBar_RPDemo'
PAGES = {'Contact_Record_Page': ('Commercial_Contact_RPDemo', 'Commercial Contact'),
         'Lead_Record_Page': ('Commercial_Lead_RPDemo', 'Commercial Lead'),
         'Service_Appointment_Side_Panel': ('Commercial_Appointment_RPDemo', 'Commercial Service Appointment'),
         'Account_Record_Page4': ('Commercial_Building_RPDemo', 'Commercial Building'),
         'Account_Record_Page3': ('Commercial_Tenant_RPDemo', 'Commercial Tenant'),
         'Opportunity_Record_Page': ('Commercial_Project_RPDemo', 'Commercial Project'),
         'Work_Order_Record_Page2': ('Commercial_Work_Order_RPDemo', 'Commercial Work Order')}
LAYOUTS = {'Account-Building Layout': 'Account-Commercial Building (RPDemo)',
           'Account-Customer Layout': 'Account-Commercial Tenant (RPDemo)',
           'Opportunity-Opportunity Layout': 'Opportunity-Commercial Project (RPDemo)',
           'Contact-System Administrator Contact Layout': 'Contact-Commercial Contact (RPDemo)',
           'Lead-Lead Layout': 'Lead-Commercial Lead (RPDemo)',
           'WorkOrder-System Administrator Work Order Demo Layout': 'WorkOrder-Commercial Work Order (RPDemo)',
           'Quote-Quote Layout': 'Quote-Commercial Quote (RPDemo)'}
COMPANY_LAYOUT = 'Account-Property Company (RPDemo)'
FLOWS = {'Opp_I_Create_WOLI_on_Won': ('Commercial_Won_to_Work_Order_RPDemo', 'Commercial: Closed Won to Work Order'),
         'Building_Address_to_Work_Order': ('Commercial_Building_Address_RPDemo', 'Commercial: Building Address to Work Order'),
         'Escalation_Selected': ('Commercial_Escalation_Email_RPDemo', 'Commercial: Escalation Email'),
         'Job_Completed_With_Issues': ('Commercial_Issues_Email_RPDemo', 'Commercial: Completed With Issues Email'),
         'Data_Capture_I_Take_Picture': ('Commercial_Take_Pictures_RPDemo', 'Commercial: Take Pictures')}
ACTIONS = {'WorkOrder.Complete_Job': 'WorkOrder.Complete_Job_RPDemo',
           'ServiceAppointment.Take_Pictures': 'ServiceAppointment.Take_Pictures_RPDemo',
           'WorkOrderLineItem.Complete': 'WorkOrderLineItem.Complete_RPDemo'}
REPORTS = {  # old developer name -> (new, label, record type filter or None)
    'Open_Pipeline_by_Stage_TgZ': ('Commercial_Pipeline_by_Stage_RPDemo', 'Open Pipeline by Stage', 'Opportunity.' + RT_OPP),
    'New_Opportunities_Report_0dM': ('Commercial_New_Opportunities_RPDemo', 'New Opportunities', 'Opportunity.' + RT_OPP),
    'Opportunities_by_Building_V5m': ('Commercial_Opps_by_Building_RPDemo', 'Opportunities by Building', 'Opportunity.' + RT_OPP),
    'Projects_In_Progress_akO': ('Commercial_Projects_In_Progress_RPDemo', 'Projects In Progress', 'Opportunity.' + RT_OPP),
    'Upcoming_Lease_Expirations_by_Grade_wKQ': ('Commercial_Lease_Expirations_RPDemo', 'Upcoming Lease Expirations by Grade', 'Account.' + RT_TENANT),
    'CoStar_Leads_By_Status_EIM': ('Commercial_CoStar_Leads_RPDemo', 'CoStar Leads By Status', None),
}
REPORT_FOLDER, DASH_FOLDER, DASH = 'Commercial_Reports_RPDemo', 'Commercial_Dashboards_RPDemo', 'Commercial_Hub_RPDemo'
PATH = 'Commercial_Project_Path_RPDemo'
PERMSET = 'Commercial_Access_RPDemo'
WORK_TYPE = 'Commercial Move'
ORG_ONLY_ACTIONS = ['Account.Create_a_Case', 'WorkOrder.Change_Status', 'WorkOrder.Needs_Escalation', 'WorkOrder.Test_Status',
                    'Case.CreateWorkOrdersfromCaseFlow', 'Quote.SendEmail']   # quick actions the ExServ org made; not shipped
def drop_actions(x):
    for tag in ('platformActionListItems', 'quickActionListItems', 'valueListItems'):
        x = drop_blocks(x, tag, lambda b: any(a in b for a in ORG_ONLY_ACTIONS))
    return x
KEYED = ['WorkOrder', 'ServiceAppointment', 'WorkPlan', 'WorkType', 'OperatingHours', 'ServiceTerritory', 'WorkPlanTemplate',
         'WorkStepTemplate']          # Field Service objects that get the RPDemo key in this folder


def rename(t):
    for old, new in sorted(FIELDS.items(), key=lambda kv: -len(kv[0])):
        if new: t = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(old), new, t)
        t = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(old[:-3] + '__r'), (new or old)[:-3] + '__r', t)
    for old, new in RELATED_LISTS.items():
        t = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(old), new, t)
    for old, (new, _) in FLOWS.items(): t = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % old, new, t)
    for old, new in ACTIONS.items(): t = t.replace(old, new)
    return t


KEPT_NEW = {FIELDS[f] for fs in KEEP_FIELDS.values() for f in fs} | {'RPDemo_Key__c'}
def strip_foreign(t):
    """Drop layout items, page fields and list columns that name a custom field the demo type does not ship."""
    def foreign(b):
        for f in re.findall(r'([A-Za-z0-9_]+__c)(?![A-Za-z0-9_])', b):
            if f in KEPT_NEW or '__' in f[:-3]: continue          # ours, or a managed package field (FSL__, maps__)
            return True
        return False
    t = drop_blocks(t, 'layoutItems', lambda b: '<field>' in b and foreign(b))
    t = drop_blocks(t, 'itemInstances', lambda b: '<fieldItem>' in b and foreign(b))
    t = re.sub(r'\n[ \t]*<(fields|columns|searchResultsAdditionalFields|lookupDialogsAdditionalFields)>[^<]*?([A-Za-z0-9_]+__c)</\1>',
               lambda m: '' if (m.group(2) not in KEPT_NEW and '__' not in m.group(2)[:-3]) else m.group(0), t)
    return t


# =============================================================== 2. configuration
if os.path.isdir(DEST):
    for name in os.listdir(DEST):
        if name in HAND_WRITTEN: continue
        p = os.path.join(DEST, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)

# Fields
for obj, olds in KEEP_FIELDS.items():
    for old in olds:
        new = FIELDS[old]
        x = rename(src('objects/%s/fields/%s.field-meta.xml' % (obj, old)))
        x = re.sub(r'<trackHistory>true</trackHistory>', '<trackHistory>false</trackHistory>', x)
        x = re.sub(r'\s*<trackFeedHistory>[^<]*</trackFeedHistory>', '', x)
        if new in RELATIONSHIPS:
            rn, rl = RELATIONSHIPS[new]
            x = re.sub(r'<relationshipName>[^<]*', '<relationshipName>' + rn, x)
            if '<relationshipLabel>' in x: x = re.sub(r'<relationshipLabel>[^<]*', '<relationshipLabel>' + rl, x)
            else: x = x.replace('<relationshipName>', '<relationshipLabel>%s</relationshipLabel>\n    <relationshipName>' % rl)
        x = re.sub(r'\s*<lookupFilter>.*?</lookupFilter>', '', x, flags=re.S)   # ExServ filtered on its own record types
        if obj == 'Lead': x = re.sub(r'<label>[^<]*', '<label>CoStar Property Id', x, count=1)
        out('objects/%s/fields/%s.field-meta.xml' % (obj, new), x)
key_field = rd(os.path.join(ROOT, 'foundation', 'main', 'default', 'objects', 'Account', 'fields', 'RPDemo_Key__c.field-meta.xml')) \
    if os.path.exists(os.path.join(ROOT, 'foundation', 'main', 'default', 'objects', 'Account', 'fields', 'RPDemo_Key__c.field-meta.xml')) \
    else rd(next(os.path.join(r, f) for r, _, fs in os.walk(os.path.join(ROOT, 'foundation')) for f in fs
                 if f == 'RPDemo_Key__c.field-meta.xml' and os.path.basename(os.path.dirname(r)) == 'Account'))
for obj in KEYED:
    out('objects/%s/fields/RPDemo_Key__c.field-meta.xml' % obj, key_field)

# Record types and the sales process
def picklist_block(field_new, values):
    return ('    <picklistValues>\n        <picklist>%s</picklist>\n%s    </picklistValues>\n'
            % (field_new, ''.join('        <values>\n            <fullName>%s</fullName>\n            <default>false</default>\n'
                                  '        </values>\n' % esc(v) for v in values)))
grade = re.findall(r'<fullName>([^<]*)</fullName>', src('objects/Account/fields/Account_Grade__c.field-meta.xml'))[1:]
tier = re.findall(r'<fullName>([^<]*)</fullName>', src('objects/Account/fields/Account_Tier__c.field-meta.xml'))[1:]
for rt, label, desc in ((RT_BUILDING, 'Building', 'A commercial building: the anchor every tenant, manager and owner ties to.'),
                        (RT_TENANT, 'Tenant', 'A company that leases space in a building and hires the moves.'),
                        (RT_COMPANY, 'Property Company', 'A property management firm or building owner.')):
    out('objects/Account/recordTypes/%s.recordType-meta.xml' % rt, xml(
        '    <fullName>%s</fullName>\n    <active>true</active>\n    <description>%s</description>\n    <label>%s</label>\n%s%s'
        % (rt, desc, label, picklist_block('Account_Grade_RPDemo__c', sorted(set(grade))),
           picklist_block('Account_Tier_RPDemo__c', sorted(set(tier)))), 'RecordType'))
STAGES = ['Requirements Gathering', 'Site Visit', 'Quote', 'Proposal', 'Submitted', 'Closed Won', 'Closed Lost']
out('objects/Opportunity/recordTypes/%s.recordType-meta.xml' % RT_OPP, xml(
    '    <fullName>%s</fullName>\n    <active>true</active>\n    <businessProcess>%s</businessProcess>\n'
    '    <description>A commercial move or installation project.</description>\n    <label>Commercial Project</label>\n'
    % (RT_OPP, PROCESS), 'RecordType'))
for obj, rt, label, desc, extra in (
        ('Contact', RT_CONTACT, 'Commercial Contact', 'A tenant, property manager or building owner contact.', ''),
        ('Lead', RT_LEAD, 'Commercial Lead', 'A prospect tied to a building, often from CoStar.', '    <businessProcess>Sales Lead</businessProcess>\n'),
        ('WorkOrder', RT_WO, 'Commercial Work Order', 'A commercial move or installation job, created from a Closed Won project.', '')):
    out('objects/%s/recordTypes/%s.recordType-meta.xml' % (obj, rt), xml(
        '    <fullName>%s</fullName>\n    <active>true</active>\n%s    <compactLayoutAssignment>Commercial_%s_Compact_RPDemo</compactLayoutAssignment>\n'
        '    <description>%s</description>\n    <label>%s</label>\n' % (rt, extra, {'Contact': 'Contact', 'Lead': 'Lead', 'WorkOrder': 'Work_Order'}[obj], desc, label),
        'RecordType'))
# Quote (Marc's review, Nov 24: as the BluePeak quote looked in the ExServ demo). Statuses = Salesforce's standard
# quote statuses, so the path reads Draft ... Presented, Accepted, Denied as it did there.
QUOTE_STATUSES = ['Draft', 'Needs Review', 'In Review', 'Approved', 'Rejected', 'Presented', 'Accepted', 'Denied']
out('objects/Quote/recordTypes/%s.recordType-meta.xml' % RT_QUOTE, xml(
    '    <fullName>%s</fullName>\n    <active>true</active>\n    <compactLayoutAssignment>Commercial_Quote_Compact_RPDemo</compactLayoutAssignment>\n'
    '    <description>A move or installation quote, built from the site-visit estimate.</description>\n    <label>Commercial Quote</label>\n%s'
    % (RT_QUOTE, picklist_block('Status', QUOTE_STATUSES)), 'RecordType'))
out('pathAssistants/Commercial_Quote_Path_RPDemo.pathAssistant-meta.xml', xml(
    '    <active>true</active>\n    <entityName>Quote</entityName>\n    <fieldName>Status</fieldName>\n'
    '    <masterLabel>Commercial Quote (RPDemo)</masterLabel>\n    <recordTypeName>%s</recordTypeName>\n' % RT_QUOTE, 'PathAssistant'))
def compact(obj, name, label, fields):
    out('objects/%s/compactLayouts/%s.compactLayout-meta.xml' % (obj, name), xml(
        '    <fullName>%s</fullName>\n%s    <label>%s</label>\n' % (name, ''.join('    <fields>%s</fields>\n' % f for f in fields), label), 'CompactLayout'))
compact('Contact', 'Commercial_Contact_Compact_RPDemo', 'Commercial Contact', ['Name', 'AccountId', 'Title', 'Phone', 'Email'])
compact('Lead', 'Commercial_Lead_Compact_RPDemo', 'Commercial Lead', ['Name', 'Company', 'Status', 'LeadSource', 'CoStar_Property_Id_RPDemo__c'])
compact('Quote', 'Commercial_Quote_Compact_RPDemo', 'Commercial Quote',
        ['Name', 'QuoteNumber', 'ExpirationDate', 'IsSyncing', 'OpportunityId', 'AccountId', 'GrandTotal'])
compact('WorkOrder', 'Commercial_Work_Order_Compact_RPDemo', 'Commercial Work Order',
        ['WorkOrderNumber', 'Subject', 'Status', 'Completion_Outcome_RPDemo__c', 'StartDate'])
out('objects/Opportunity/businessProcesses/%s.businessProcess-meta.xml' % PROCESS, xml(
    '    <fullName>%s</fullName>\n    <isActive>true</isActive>\n%s' % (PROCESS, ''.join(
        '    <values>\n        <fullName>%s</fullName>\n        <default>false</default>\n    </values>\n' % s for s in STAGES)),
    'BusinessProcess'))
x = rename(src('pathAssistants/Exserv_Demo.pathAssistant-meta.xml'))
x = x.replace('<recordTypeName>__MASTER__</recordTypeName>', '<recordTypeName>%s</recordTypeName>' % RT_OPP)
x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>Commercial Project', x)
x = re.sub(r'<fullName>[^<]*</fullName>', '<fullName>%s</fullName>' % PATH, x, count=1) if '<fullName>' in x else x
x = x.replace('<active>false</active>', '<active>true</active>')
out('pathAssistants/%s.pathAssistant-meta.xml' % PATH, x)

# Compact layouts (Demo = building header, Demo2 = tenant header, per the archive's record types)
for old, new, label in (('Demo', 'Commercial_Building_Compact_RPDemo', 'Commercial Building'),
                        ('Demo2', 'Commercial_Tenant_Compact_RPDemo', 'Commercial Tenant')):
    x = strip_foreign(rename(src('objects/Account/compactLayouts/%s.compactLayout-meta.xml' % old)))
    x = re.sub(r'<fullName>[^<]*</fullName>', '<fullName>%s</fullName>' % new, x, count=1)
    x = re.sub(r'<label>[^<]*</label>', '<label>%s</label>' % label, x, count=1)
    out('objects/Account/compactLayouts/%s.compactLayout-meta.xml' % new, x)
bld_compact = src('objects/Account/recordTypes/Building.recordType-meta.xml')
COMPACT_OF = {RT_BUILDING: 'Commercial_Building_Compact_RPDemo', RT_TENANT: 'Commercial_Tenant_Compact_RPDemo',
              RT_COMPANY: 'Commercial_Tenant_Compact_RPDemo'}
for rt, cl in COMPACT_OF.items():
    p = 'objects/Account/recordTypes/%s.recordType-meta.xml' % rt
    t = rd(os.path.join(DMAIN, p)).replace('    <active>true</active>\n', '    <active>true</active>\n    <compactLayoutAssignment>%s</compactLayoutAssignment>\n' % cl)
    out(p, t)

# Layouts
def balance_columns(x):
    """Two-column sections: even the columns out (Marc's review, Nov 23: the Work Order Information section had ten
    fields on the left and five on the right). Trailing fields of the longer column move to the end of the shorter."""
    def fix(sec):
        cols = re.findall(r'(        <layoutColumns>\n)(.*?)(        </layoutColumns>\n)', sec, flags=re.S)
        if len(cols) != 2: return sec
        items = [re.findall(r'[ \t]*<layoutItems>.*?</layoutItems>\n', c[1], flags=re.S) for c in cols]
        if abs(len(items[0]) - len(items[1])) <= 1: return sec
        long_, short = (0, 1) if len(items[0]) > len(items[1]) else (1, 0)
        while len(items[long_]) - len(items[short]) > 1:
            items[short].append(items[long_].pop())
            if long_ == 0: items[short].append(items[short].pop())   # keep order: moved fields go to the end
        moved = len(items[short]) - len(re.findall(r'<layoutItems>', cols[short][1]))
        if long_ == 0 and moved > 1:   # moved fields came off the end in reverse; put them back in order
            tail = items[short][-moved:]; items[short][-moved:] = tail[::-1]
        new_cols = [c[0] + ''.join(i) + c[2] for c, i in zip(cols, items)]
        start = sec.index(cols[0][0] + cols[0][1] + cols[0][2])
        end = sec.index(cols[1][0] + cols[1][1] + cols[1][2], start) + len(cols[1][0] + cols[1][1] + cols[1][2])
        between = sec[start + len(cols[0][0] + cols[0][1] + cols[0][2]):sec.index(cols[1][0] + cols[1][1] + cols[1][2], start)]
        return sec[:start] + new_cols[0] + between + new_cols[1] + sec[end:]
    return re.sub(r'    <layoutSections>.*?</layoutSections>\n', lambda m: fix(m.group(0)) if 'TwoColumns' in m.group(0) else m.group(0), x, flags=re.S)

def _items(fields):
    return ''.join('            <layoutItems>\n                <behavior>%s</behavior>\n                <field>%s</field>\n            </layoutItems>\n'
                   % ('Readonly' if f in ('WorkOrderNumber', 'CreatedById', 'LastModifiedById', 'FSL__Scheduling_Priority__c') else 'Edit', f) for f in fields)
def _section(label, left, right=None, custom=True):
    cols = '        <layoutColumns>\n%s        </layoutColumns>\n' % _items(left)
    if right is not None: cols += '        <layoutColumns>\n%s        </layoutColumns>\n' % _items(right)
    return ('    <layoutSections>\n        <customLabel>%s</customLabel>\n        <detailHeading>true</detailHeading>\n        <editHeading>true</editHeading>\n'
            '        <label>%s</label>\n%s        <style>%s</style>\n    </layoutSections>\n'
            % ('true' if custom else 'false', label, cols, 'OneColumn' if right is None else 'TwoColumnsTopToBottom'))
def work_order_sections(x):
    """The work order as shown in the ExServ demo (WO 00000032, Marc's screenshots Nov 24): who and what up top, then the
    job description with the building details under it, the address, and system information."""
    secs = (_section('Information', ['WorkOrderNumber', 'WorkTypeId', 'Status', 'Opportunity_RPDemo__c', 'LocationId', 'Completion_Outcome_RPDemo__c'],
                     ['OwnerId', 'FSL__Scheduling_Priority__c', 'Priority', 'AccountId', 'ContactId', 'AssetId'], custom=False)
            + _section('Description', ['Subject', 'Description', 'Technician_Notes_RPDemo__c', 'Number_of_Floors_RPDemo__c',
                                       'Loading_Dock_Access_RPDemo__c', 'Elevator_Dimensions_RPDemo__c', 'Security_Requirements_RPDemo__c'])
            + _section('Address', ['Address'])
            + _section('System Information', ['CreatedById'], ['LastModifiedById'], custom=False))
    blocks = re.findall(r'    <layoutSections>.*?</layoutSections>\n', x, flags=re.S)
    keep = [b for b in blocks if '<style>CustomLinks</style>' in b]
    start = x.index(blocks[0]); end = x.index(blocks[-1]) + len(blocks[-1])
    return x[:start] + secs + ''.join(keep) + x[end:]

for old, new in LAYOUTS.items():
    x = strip_foreign(rename(src('layouts/%s.layout-meta.xml' % old)))
    # Related lists on objects or lookups the demo doesn't ship (ExServ's Job Items).
    def foreign_list(b):
        m = re.search(r'<relatedList>([^<]*)</relatedList>', b)
        if not m: return False
        parts = m.group(1).split('.')
        if len(parts) == 2 and parts[0].endswith('__c') and '__' not in parts[0][:-3]: return True   # a custom object we cut
        return parts[-1].endswith('__c') and parts[-1] not in KEPT_NEW and '__' not in parts[-1][:-3]
    x = drop_blocks(x, 'relatedLists', foreign_list)
    x = drop_actions(x)
    if new.startswith('WorkOrder-'): x = work_order_sections(x)
    if new.startswith('Quote-'):   # ExServ's quote layout carried empty Address and System Information sections
        x = re.sub(r'    <layoutSections>(?:(?!</layoutSections>).)*?<style>TwoColumnsTopToBottom</style>\n    </layoutSections>\n',
                   lambda m: m.group(0) if '<field>' in m.group(0) else '', x, flags=re.S)
    out('layouts/%s.layout-meta.xml' % new, x)
x = rd(os.path.join(DMAIN, 'layouts', LAYOUTS['Account-Customer Layout'] + '.layout-meta.xml'))
x = drop_blocks(x, 'layoutItems', lambda b: any(f in b for f in ('Current_Building_RPDemo__c', 'Current_Suite_RPDemo__c',
                                                                  'Lease_Commencement_RPDemo__c', 'Lease_Expiration_RPDemo__c',
                                                                  'Target_Move_Date_RPDemo__c')))
out('layouts/%s.layout-meta.xml' % COMPANY_LAYOUT, x)

# Quick actions
for old, new in ACTIONS.items():
    x = strip_foreign(rename(src('quickActions/%s.quickAction-meta.xml' % old)))
    out('quickActions/%s.quickAction-meta.xml' % new, x)

# Flows
def flow(old):
    new, label = FLOWS[old]
    x = rename(src('flows/%s.flow-meta.xml' % old))
    x = re.sub(r'^    <label>[^<]*</label>', '    <label>%s</label>' % label, x, count=1, flags=re.M)
    x = re.sub(r'(<interviewLabel>)[^<]*', r'\g<1>%s {!$Flow.CurrentDateTime}' % label, x)
    return new, x
new, x = flow('Opp_I_Create_WOLI_on_Won')
x = x.replace('<stringValue>Moving</stringValue>', '<stringValue>%s</stringValue>' % WORK_TYPE)
# Only the demo's own opportunities: a decision right after the start, so other demos' Closed Won deals are untouched.
x = x.replace('<connector>\n            <targetReference>Get_Work_Type</targetReference>\n        </connector>\n        <doesRequireRecordChangedToMeetCriteria>',
              '<connector>\n            <targetReference>Is_Commercial_Project</targetReference>\n        </connector>\n        <doesRequireRecordChangedToMeetCriteria>')
DECISION = '''    <decisions>
        <name>Is_Commercial_Project</name>
        <label>Is Commercial Project</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <defaultConnectorLabel>Other demo</defaultConnectorLabel>
        <rules>
            <name>Commercial_Project</name>
            <conditionLogic>and</conditionLogic>
            <conditions>
                <leftValueReference>$Record.RecordType.DeveloperName</leftValueReference>
                <operator>EqualTo</operator>
                <rightValue>
                    <stringValue>%s</stringValue>
                </rightValue>
            </conditions>
            <connector>
                <targetReference>Get_Work_Type</targetReference>
            </connector>
            <label>Commercial Project</label>
        </rules>
    </decisions>
''' % RT_OPP
# Flow files keep their top-level elements in alphabetical order: the decision goes before the first element after it.
m = re.search(r'^    <(description|environments|formulas|interviewLabel|label|loops|processMetadataValues|processType|recordCreates|recordLookups)>', x, re.M)
x = x[:m.start()] + DECISION + x[m.start():]
if 'Is_Commercial_Project</targetReference>' not in x: problems.append('Closed Won flow: could not insert the record type check')
# The work order it creates gets the demo's Work Order record type, looked up by name (no org Ids in files).
x = x.replace('''            <connector>
                <targetReference>Get_Work_Type</targetReference>
            </connector>
            <label>Commercial Project</label>''', '''            <connector>
                <targetReference>Get_Work_Order_Record_Type</targetReference>
            </connector>
            <label>Commercial Project</label>''')
LOOKUP = '''    <recordLookups>
        <name>Get_Work_Order_Record_Type</name>
        <label>Get Work Order Record Type</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <assignNullValuesIfNoRecordsFound>false</assignNullValuesIfNoRecordsFound>
        <connector>
            <targetReference>Get_Work_Type</targetReference>
        </connector>
        <filterLogic>and</filterLogic>
        <filters>
            <field>SobjectType</field>
            <operator>EqualTo</operator>
            <value>
                <stringValue>WorkOrder</stringValue>
            </value>
        </filters>
        <filters>
            <field>DeveloperName</field>
            <operator>EqualTo</operator>
            <value>
                <stringValue>%s</stringValue>
            </value>
        </filters>
        <getFirstRecordOnly>true</getFirstRecordOnly>
        <object>RecordType</object>
        <storeOutputAutomatically>true</storeOutputAutomatically>
    </recordLookups>
''' % RT_WO
i = x.index('    <recordLookups>')
x = x[:i] + LOOKUP + x[i:]
x = x.replace('''        <object>WorkOrder</object>
        <storeOutputAutomatically>true</storeOutputAutomatically>
    </recordCreates>''', '''        <inputAssignments>
            <field>RecordTypeId</field>
            <value>
                <elementReference>Get_Work_Order_Record_Type.Id</elementReference>
            </value>
        </inputAssignments>
        <object>WorkOrder</object>
        <storeOutputAutomatically>true</storeOutputAutomatically>
    </recordCreates>''')
if 'Get_Work_Order_Record_Type.Id' not in x or 'Get_Work_Order_Record_Type</targetReference>' not in x:
    problems.append('Closed Won flow: work order record type not wired')
out('flows/%s.flow-meta.xml' % new, x)
new, x = flow('Building_Address_to_Work_Order'); out('flows/%s.flow-meta.xml' % new, x)
new, x = flow('Data_Capture_I_Take_Picture'); out('flows/%s.flow-meta.xml' % new, x)
EMAILS = {'Escalation_Selected': ('Escalation: a field crew needs help',
                                  'A field crew has escalated a work step and cannot proceed. Open the work order in Salesforce, '
                                  'check the step marked Needs Escalation, and contact the crew.'),
          'Job_Completed_With_Issues': ('Job completed WITH ISSUES',
                                        'A work order was marked Completed - With Issues by the field crew. Review the technician '
                                        'notes on the work order and follow up with the customer. Customer sign-off does not mean '
                                        'all issues are resolved.')}
for old, (subject, body) in EMAILS.items():
    new, x = flow(old)
    # Send Email with its plain address field (emailAddresses), pointed at the user who triggered the flow. The newer
    # form (composeEmailContent / recipientAddresses) wants a collection, and the save-time check needs a recipient.
    action = re.search(r'<actionCalls>.*?</actionCalls>', x, re.S).group(0)
    name = re.search(r'<name>([^<]*)</name>', action).group(1)
    label = re.search(r'<label>([^<]*)</label>', action).group(1)
    nxt = re.search(r'</inputParameters>\s*(<nameSegment>.*)?</actionCalls>', action, re.S)
    def param(n, inner): return ('        <inputParameters>\n            <name>%s</name>\n            <value>\n                %s\n'
                                 '            </value>\n        </inputParameters>\n' % (n, inner))
    rebuilt = ('<actionCalls>\n        <name>%s</name>\n        <label>%s</label>\n        <locationX>0</locationX>\n'
               '        <locationY>0</locationY>\n        <actionName>emailSimple</actionName>\n        <actionType>emailSimple</actionType>\n'
               '        <flowTransactionModel>CurrentTransaction</flowTransactionModel>\n' % (name, label)
               + param('emailAddresses', '<elementReference>$User.Email</elementReference>')
               + param('emailSubject', '<stringValue>%s</stringValue>' % esc(subject))
               + param('emailBody', '<stringValue>%s</stringValue>' % esc(body))
               + '        <nameSegment>emailSimple</nameSegment>\n    </actionCalls>')
    x = x.replace(action, rebuilt)
    if old == 'Job_Completed_With_Issues':
        x = x.replace('<recordTriggerType>CreateAndUpdate</recordTriggerType>', '<recordTriggerType>Update</recordTriggerType>')
    if '<name>emailAddresses</name>' not in x: problems.append('%s: recipient not set' % new)
    out('flows/%s.flow-meta.xml' % new, x)

# Pages
for old, (new, label) in PAGES.items():
    x = strip_foreign(rename(src('flexipages/%s.flexipage-meta.xml' % old)))
    x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>' + label, x)
    x = drop_actions(x)
    out('flexipages/%s.flexipage-meta.xml' % new, x)
def _p(n, v): return '                <componentInstanceProperties>\n                    <name>%s</name>\n                    <value>%s</value>\n                </componentInstanceProperties>\n' % (n, v)
def _c(name, ident, props=''):
    return ('        <itemInstances>\n            <componentInstance>\n%s                <componentName>%s</componentName>\n'
            '                <identifier>%s</identifier>\n            </componentInstance>\n        </itemInstances>\n' % (props, name, ident))
def _r(name, items, kind='Region'): return '    <flexiPageRegions>\n%s        <name>%s</name>\n        <type>%s</type>\n    </flexiPageRegions>\n' % (items, name, kind)
# The quote page as in the demo: header, status path, Related (line items, PDFs) first, Details, Activity
out('flexipages/Commercial_Quote_RPDemo.flexipage-meta.xml', xml(
    _r('header', _c('force:highlightsPanel', 'highlights', _p('collapsed', 'false') + _p('hideChatterActions', 'false') + _p('numVisibleActions', '3')))
    + _r('subheader', _c('runtime_sales_pathassistant:pathAssistant', 'path', _p('hideUpdateButton', 'false') + _p('variant', 'linear')))
    + _r('Facet-related', _c('force:relatedListContainer', 'relatedLists', _p('relatedListComponentOverride', 'NONE')), 'Facet')
    + _r('Facet-details', _c('force:detailPanel', 'details'), 'Facet')
    + _r('Facet-tabs', _c('flexipage:tab', 'relatedTab', _p('active', 'true') + _p('body', 'Facet-related') + _p('title', 'Standard.Tab.relatedLists'))
         + _c('flexipage:tab', 'detailTab', _p('body', 'Facet-details') + _p('title', 'Standard.Tab.detail')), 'Facet')
    + _r('main', _c('flexipage:tabset', 'tabs', _p('tabs', 'Facet-tabs')))
    + _r('sidebar', _c('runtime_sales_activities:activityPanel', 'activity', _p('showLegacyActivityComposer', 'false')))
    + '    <masterLabel>Commercial Quote</masterLabel>\n    <sobjectType>Quote</sobjectType>\n    <template>\n'
      '        <name>flexipage:recordHomeWithSubheaderTemplateDesktop</name>\n    </template>\n    <type>RecordPage</type>\n', 'FlexiPage'))
x = src('flexipages/Sales_Home_Page.flexipage-meta.xml').replace('jJdItccVbQopsRQxBJcTflvIGUktZV', DASH)
x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>Commercial Services Home', x)
out('flexipages/%s.flexipage-meta.xml' % HOME, x)
x = re.sub(r'<masterLabel>[^<]*', '<masterLabel>Commercial Services Utility Bar', src('flexipages/Field_Service_Console_UtilityBar1.flexipage-meta.xml'))
out('flexipages/%s.flexipage-meta.xml' % UTIL, x)

# App: record pages assigned as app defaults and per record type for System Administrator (docs/process.md, Nov 17).
def override(obj, page, rt=None):
    pa = ('        <profile>Admin</profile>\n        <recordType>%s.%s</recordType>\n' % (obj, rt)) if rt else ''
    tag = 'profileActionOverrides' if rt else 'actionOverrides'
    s = ''
    for ff in ('Large', 'Small'):
        s += ('    <%s>\n        <actionName>View</actionName>\n        <content>%s</content>\n        <formFactor>%s</formFactor>\n'
              '        <pageOrSobjectType>%s</pageOrSobjectType>\n%s        <type>Flexipage</type>\n    </%s>\n'
              % (tag, page, ff, obj, pa, tag))
    return s
ov = (override('Account', 'Commercial_Building_RPDemo') + override('Opportunity', 'Commercial_Project_RPDemo')
      + override('WorkOrder', 'Commercial_Work_Order_RPDemo') + override('Contact', 'Commercial_Contact_RPDemo')
      + override('Lead', 'Commercial_Lead_RPDemo') + override('ServiceAppointment', 'Commercial_Appointment_RPDemo')
      + override('Quote', 'Commercial_Quote_RPDemo'))
pov = (override('Account', 'Commercial_Building_RPDemo', RT_BUILDING) + override('Account', 'Commercial_Tenant_RPDemo', RT_TENANT)
       + override('Account', 'Commercial_Tenant_RPDemo', RT_COMPANY) + override('Opportunity', 'Commercial_Project_RPDemo', RT_OPP)
       + override('Contact', 'Commercial_Contact_RPDemo', RT_CONTACT) + override('Lead', 'Commercial_Lead_RPDemo', RT_LEAD)
       + override('WorkOrder', 'Commercial_Work_Order_RPDemo', RT_WO))
# Quote: app default only. A per-record-type override for a quote record type the profile can't see is refused
# (Construction, Nov 20: "The value you specified for RecordType is invalid").
home = ('    <actionOverrides>\n        <actionName>Tab</actionName>\n        <content>%s</content>\n        <formFactor>Large</formFactor>\n'
        '        <pageOrSobjectType>standard-home</pageOrSobjectType>\n        <type>Flexipage</type>\n    </actionOverrides>\n' % HOME)
tabs = ['standard-home', 'standard-Account', 'standard-Contact', 'standard-Lead', 'standard-Opportunity', 'standard-Quote',
        'standard-WorkOrder', 'standard-ServiceAppointment', 'FSL__FieldService', 'standard-report', 'standard-Dashboard']
out('applications/%s.app-meta.xml' % APP, xml(
    home + ov + '    <brand>\n        <headerColor>#1F4E79</headerColor>\n        <shouldOverrideOrgTheme>false</shouldOverrideOrgTheme>\n    </brand>\n'
    '    <description>Commercial Services demo: buildings, tenants, leases, projects and Field Service delivery.</description>\n'
    '    <formFactors>Small</formFactors>\n    <formFactors>Large</formFactors>\n    <isNavAutoTempTabsDisabled>false</isNavAutoTempTabsDisabled>\n'
    '    <isNavPersonalizationDisabled>false</isNavPersonalizationDisabled>\n    <isNavTabPersistenceDisabled>false</isNavTabPersistenceDisabled>\n'
    '    <isOmniPinnedViewEnabled>false</isOmniPinnedViewEnabled>\n    <label>Commercial Services</label>\n    <navType>Standard</navType>\n'
    + pov + '    <setupExperience>all</setupExperience>\n'
    + ''.join('    <tabs>%s</tabs>\n' % t for t in tabs) + '    <uiType>Lightning</uiType>\n    <utilityBar>%s</utilityBar>\n' % UTIL,
    'CustomApplication'))

# Reports and dashboard
for old, (new, label, rtf) in REPORTS.items():
    x = rename(src('reports/unfiled$public/%s.report-meta.xml' % old))
    x = re.sub(r'(\n    <name>)[^<]*', lambda m: m.group(1) + esc(label), x, count=1)
    crit = ('        <criteriaItems>\n            <column>%s</column>\n            <columnToColumn>false</columnToColumn>\n'
            '            <isUnlocked>true</isUnlocked>\n            <operator>%s</operator>\n            <value>%s</value>\n        </criteriaItems>\n')
    item = crit % (('RECORDTYPE', 'equals', rtf) if rtf else ('Lead.RPDemo_Key__c', 'startsWith', PREFIX))
    # ExServ's lease report started from a fixed date (Jul 1, 2026); upcoming expirations start today.
    x = re.sub(r'(<operator>)greaterThan(</operator>\s*<value>)\d{1,2}/\d{1,2}/\d{4}(</value>)', r'\1greaterOrEqual\2TODAY\3', x)
    if re.search(r'<value>\d{1,2}/\d{1,2}/\d{4}</value>', x): problems.append('report %s still has a fixed date' % new)
    # A closed window of fixed dates (Projects In Progress: Jul 6-20, 2026) becomes the last 30 days.
    if '<endDate>' in x:
        x = re.sub(r'\s*<endDate>[^<]*</endDate>', '', x)
        x = re.sub(r'\s*<startDate>[^<]*</startDate>', '', x)
        x = x.replace('<interval>INTERVAL_CUSTOM</interval>', '<interval>INTERVAL_LAST30</interval>')
    if '<filter>' in x and '<criteriaItems>' in x:
        x = x.replace('        <criteriaItems>', item + '        <criteriaItems>', 1)
        if '<booleanFilter>' in x:   # keep the existing logic and add ours in front
            n = x.count('<criteriaItems>')
            x = re.sub(r'<booleanFilter>([^<]*)</booleanFilter>',
                       lambda m: '<booleanFilter>1 AND (%s)</booleanFilter>' % re.sub(r'\d+', lambda d: str(int(d.group(0)) + 1), m.group(1)), x)
    elif '<filter>' in x:
        x = x.replace('<filter>', '<filter>\n' + item.rstrip('\n'), 1)
    else:
        x = x.replace('    <format>', '    <filter>\n%s        <language>en_US</language>\n    </filter>\n    <format>' % item, 1)
    out('reports/%s/%s.report-meta.xml' % (REPORT_FOLDER, new), x)
def folder(kind, label):
    return xml('    <folderShares>\n        <accessLevel>View</accessLevel>\n        <sharedTo>AllInternalUsers</sharedTo>\n'
               '        <sharedToType>Organization</sharedToType>\n    </folderShares>\n    <name>%s</name>\n' % label, kind)
out('reports/%s.reportFolder-meta.xml' % REPORT_FOLDER, folder('ReportFolder', 'Commercial Services'))
out('dashboards/%s.dashboardFolder-meta.xml' % DASH_FOLDER, folder('DashboardFolder', 'Commercial Services Dashboards'))
x = rename(src('dashboards/x1AdoptionDashboards/jJdItccVbQopsRQxBJcTflvIGUktZV.dashboard-meta.xml'))
for old, (new, _, _) in REPORTS.items(): x = x.replace('unfiled$public/' + old, REPORT_FOLDER + '/' + new)
x = re.sub(r'<title>[^<]*</title>', '<title>Commercial Project &amp; Pipeline Hub</title>', x, count=1)
if 'unfiled$public' in x: problems.append('dashboard still names an unfiled report')
out('dashboards/%s/%s.dashboard-meta.xml' % (DASH_FOLDER, DASH), x)

# Standard picklists: the installer adds these values to the org's own lists (add-only).
out('standardValueSets/OpportunityStage.standardValueSet-meta.xml', src('standardValueSets/OpportunityStage.standardValueSet-meta.xml'))
def value_set(name, values):
    return xml('    <sorted>false</sorted>\n' + ''.join(
        '    <standardValue>\n        <fullName>%s</fullName>\n        <default>false</default>\n        <label>%s</label>\n'
        '    </standardValue>\n' % (esc(v), esc(v)) for v in values), 'StandardValueSet')
out('standardValueSets/AccountContactMultiRoles.standardValueSet-meta.xml', value_set('AccountContactMultiRoles', ['Tenant', 'Property Manager', 'Building Owner']))
out('standardValueSets/WorkStepStatus.standardValueSet-meta.xml', value_set('WorkStepStatus', ['Needs Escalation']))
out('standardValueSets/LeadSource.standardValueSet-meta.xml', value_set('LeadSource', ['CoStar', 'Web', 'Partner Referral', 'Phone Inquiry']))

# List views: one per object the demo loads, scoped to the demo's records.
def listview(obj, name, label, columns, filters):
    f = ''.join('    <filters>\n        <field>%s</field>\n        <operation>%s</operation>\n        <value>%s</value>\n'
                '    </filters>\n' % flt for flt in filters)
    out('objects/%s/listViews/%s.listView-meta.xml' % (obj, name), xml(
        '    <fullName>%s</fullName>\n%s    <filterScope>Everything</filterScope>\n%s    <label>%s</label>\n'
        % (name, ''.join('    <columns>%s</columns>\n' % c for c in columns), f, esc(label)), 'ListView'))
KEYF = lambda: ('RPDemo_Key__c', 'startsWith', PREFIX)
listview('Account', 'Commercial_Buildings_RPDemo', 'Commercial – Buildings',
         ['ACCOUNT.NAME', 'ACCOUNT.ADDRESS1_STREET', 'ACCOUNT.ADDRESS1_CITY', 'Number_of_Floors_RPDemo__c', 'Current_Tenant_RPDemo__c',
          'Property_Manager_RPDemo__c', 'Building_Owner_RPDemo__c'], [('ACCOUNT.RECORDTYPE', 'equals', 'Account.' + RT_BUILDING)])
listview('Account', 'Commercial_Tenants_RPDemo', 'Commercial – Tenants',
         ['ACCOUNT.NAME', 'Current_Building_RPDemo__c', 'Current_Suite_RPDemo__c', 'Lease_Expiration_RPDemo__c', 'Account_Grade_RPDemo__c',
          'Account_Tier_RPDemo__c'], [('ACCOUNT.RECORDTYPE', 'equals', 'Account.' + RT_TENANT)])
listview('Account', 'Commercial_Leases_Ending_RPDemo', 'Commercial – Leases Ending in 180 Days',
         ['ACCOUNT.NAME', 'Current_Building_RPDemo__c', 'Current_Suite_RPDemo__c', 'Lease_Expiration_RPDemo__c', 'Account_Grade_RPDemo__c'],
         [('ACCOUNT.RECORDTYPE', 'equals', 'Account.' + RT_TENANT), ('Lease_Expiration_RPDemo__c', 'lessOrEqual', 'NEXT_N_DAYS:180')])
listview('Account', 'Commercial_Property_Companies_RPDemo', 'Commercial – Property Companies',
         ['ACCOUNT.NAME', 'ACCOUNT.PHONE1', 'ACCOUNT.ADDRESS1_CITY'], [('ACCOUNT.RECORDTYPE', 'equals', 'Account.' + RT_COMPANY)])
listview('Contact', 'Commercial_Contacts_RPDemo', 'Commercial – Contacts',
         ['FULL_NAME', 'ACCOUNT.NAME', 'CONTACT.TITLE', 'CONTACT.PHONE1', 'CONTACT.EMAIL'], [('CONTACT.RECORDTYPE', 'equals', 'Contact.' + RT_CONTACT)])
listview('Lead', 'Commercial_Leads_RPDemo', 'Commercial – Leads',
         ['FULL_NAME', 'LEAD.COMPANY', 'LEAD.CITY', 'LEAD.STATUS', 'LEAD.LEAD_SOURCE', 'CoStar_Property_Id_RPDemo__c'], [('LEAD.RECORDTYPE', 'equals', 'Lead.' + RT_LEAD)])
OPP_COLS = ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'Building_RPDemo__c', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT',
            'OPPORTUNITY.CLOSE_DATE', 'Crew_Size_RPDemo__c']
listview('Opportunity', 'Commercial_Projects_RPDemo', 'Commercial – All Projects', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.' + RT_OPP)])
listview('Opportunity', 'Commercial_Open_Projects_RPDemo', 'Commercial – Open Projects', OPP_COLS,
         [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.' + RT_OPP), ('OPPORTUNITY.CLOSED', 'equals', '0')])
listview('Quote', 'Commercial_Quotes_RPDemo', 'Commercial – Quotes',
         ['QUOTE.NAME', 'QUOTE.QUOTENUMBER', 'QUOTE.STATUS', 'QUOTE.SUBTOTAL', 'QUOTE.EXPIRATIONDATE'], [KEYF()])
listview('Product2', 'Commercial_Services_Price_List_RPDemo', 'Commercial – Price List',
         ['PRODUCT2.NAME', 'PRODUCT2.CUSTOMER_PRODUCT_ID', 'PRODUCT2.FAMILY', 'PRODUCT2.ACTIVE'], [KEYF()])
# Field Service objects name list view columns by API name, and the record's number/name column is "Name"
# (an SDO's own Field Service Mobile appointment view, Nov 19).
listview('WorkOrder', 'Commercial_Work_Orders_RPDemo', 'Commercial – Work Orders',
         ['Name', 'Subject', 'Status', 'Completion_Outcome_RPDemo__c', 'StartDate'], [KEYF()])
listview('ServiceAppointment', 'Commercial_Appointments_RPDemo', 'Commercial – Service Appointments',
         ['Name', 'Subject', 'Status', 'SchedStartTime', 'SchedEndTime'], [KEYF()])
for obj, label in (('WorkType', 'Work Types'), ('OperatingHours', 'Operating Hours'), ('ServiceTerritory', 'Territories'),
                   ('WorkPlanTemplate', 'Work Plan Templates'), ('WorkStepTemplate', 'Work Step Templates')):
    listview(obj, 'Commercial_%s_RPDemo' % obj, 'Commercial – ' + label, ['Name'], [KEYF()])

# Admin profile and permission set
la = [('Account-Commercial Building (RPDemo)', 'Account.' + RT_BUILDING), ('Account-Commercial Tenant (RPDemo)', 'Account.' + RT_TENANT),
      (COMPANY_LAYOUT, 'Account.' + RT_COMPANY), ('Opportunity-Commercial Project (RPDemo)', 'Opportunity.' + RT_OPP),
      ('Contact-Commercial Contact (RPDemo)', 'Contact.' + RT_CONTACT), ('Lead-Commercial Lead (RPDemo)', 'Lead.' + RT_LEAD),
      ('WorkOrder-Commercial Work Order (RPDemo)', 'WorkOrder.' + RT_WO), ('Quote-Commercial Quote (RPDemo)', 'Quote.' + RT_QUOTE)]
out('profiles/Admin.profile-meta.xml', xml(
    ''.join('    <layoutAssignments>\n        <layout>%s</layout>\n        <recordType>%s</recordType>\n    </layoutAssignments>\n' % p for p in la)
    + ''.join('    <recordTypeVisibilities>\n        <default>false</default>\n        <recordType>%s</recordType>\n'
              '        <visible>true</visible>\n    </recordTypeVisibilities>\n' % r for _, r in la
              # An org with no Work Order record types keeps master as the default; Salesforce then refuses a visible,
              # non-default one in the profile. The permission set grants it, and the flow sets it on create.
              if not r.startswith(('WorkOrder.', 'Quote.'))), 'Profile'))
fields = set()
for root, _, files in os.walk(os.path.join(DMAIN, 'objects')):
    for f in files:
        if f.endswith('.field-meta.xml'):
            x = rd(os.path.join(root, f))
            fields.add((os.path.basename(os.path.dirname(root)), f[:-len('.field-meta.xml')],
                        '<formula>' in x or '<summaryOperation>' in x))
for obj in ('Account', 'Contact', 'Lead', 'Opportunity', 'Pricebook2', 'Product2', 'PricebookEntry', 'Quote', 'QuoteLineItem', 'Task'):
    fields.add((obj, 'RPDemo_Key__c', False))
rts = [r for _, r in la]
out('permissionsets/%s.permissionset-meta.xml' % PERMSET, xml(
    '    <applicationVisibilities>\n        <application>%s</application>\n        <visible>true</visible>\n    </applicationVisibilities>\n'
    '    <description>Access to the Commercial Services demo: app, fields and record types.</description>\n%s'
    '    <hasActivationRequired>false</hasActivationRequired>\n    <label>Commercial Services Access (RPDemo)</label>\n%s'
    % (APP, ''.join('    <fieldPermissions>\n        <editable>%s</editable>\n        <field>%s.%s</field>\n        <readable>true</readable>\n'
                    '    </fieldPermissions>\n' % ('false' if ro else 'true', o, n) for o, n, ro in sorted(fields)),
       ''.join('    <recordTypeVisibilities>\n        <recordType>%s</recordType>\n        <visible>true</visible>\n    </recordTypeVisibilities>\n' % r
               for r in rts)), 'PermissionSet'))

# Manifest
types = {}
def add(t, m): types.setdefault(t, set()).add(m)
SUB = {'fields': 'CustomField', 'recordTypes': 'RecordType', 'compactLayouts': 'CompactLayout', 'listViews': 'ListView',
       'businessProcesses': 'BusinessProcess'}
TOP = {'applications': 'CustomApplication', 'flexipages': 'FlexiPage', 'layouts': 'Layout', 'profiles': 'Profile',
       'permissionsets': 'PermissionSet', 'pathAssistants': 'PathAssistant', 'standardValueSets': 'StandardValueSet',
       'flows': 'Flow', 'quickActions': 'QuickAction'}
for root, _, files in os.walk(DMAIN):
    rel = os.path.relpath(root, DMAIN).replace(os.sep, '/')
    for f in files:
        base = re.sub(r'\.[A-Za-z]+-meta\.xml$', '', f)
        top = rel.split('/')[0]
        if rel in TOP: add(TOP[rel], base)
        elif rel in ('dashboards', 'reports'): add('Dashboard' if top == 'dashboards' else 'Report', base)
        elif top in ('dashboards', 'reports'): add('Dashboard' if top == 'dashboards' else 'Report', rel.split('/', 1)[1] + '/' + base)
        elif top == 'objects':
            parts = rel.split('/')
            add(SUB[parts[2]], '%s.%s' % (parts[1], base))
pkg = ['<?xml version="1.0" encoding="UTF-8"?>', '<Package xmlns="%s">' % NS]
for t in sorted(types):
    pkg += ['    <types>'] + ['        <members>%s</members>' % m for m in sorted(types[t])] + ['        <name>%s</name>' % t, '    </types>']
pkg += ['    <version>62.0</version>', '</Package>', '']
wr(os.path.join(DEST, 'manifest', 'package.xml'), '\n'.join(pkg))


# =============================================================== 3. data
def load(name): return list(csv.DictReader(open(os.path.join(SRC, 'data', name + '.csv'), encoding='utf-8')))
def write(name, cols, rows):
    buf = io.StringIO(); w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
    for r in rows: w.writerow([r.get(c, '') for c in cols])
    wr(os.path.join(DEST, 'data', name), buf.getvalue())
def rel_date(v):
    if not v: return ''
    return 'D%+d' % (date.fromisoformat(v[:10]) - ANCHOR).days
def rel_dt(v):
    if not v: return ''
    d = datetime.strptime(v[:19], '%Y-%m-%dT%H:%M:%S')
    return 'D%+dT%s' % ((d.date() - ANCHOR).days, d.strftime('%H:%M:%SZ'))
def clean(t):
    return re.sub(r'ex\s*serv', 'Summit', t or '', flags=re.I)
RECENT = '2026-06-01'

accounts = [a for a in load('01_accounts') if a['CreatedDate'] >= RECENT and a['RecordType.DeveloperName'] in ('Building', 'Customer')]
acr_all = load('03_account_contact_relations')
contacts = [c for c in load('02_contacts') if c['CreatedDate'] >= RECENT]
con_ids = {c['Id'] for c in contacts}
# Property companies: the direct employer of every contact who is a building's manager or owner.
con_acct = {c['Id']: c['AccountId'] for c in contacts}
company_ids = {con_acct[r['ContactId']] for r in acr_all
               if r['IsDirect'] == 'false' and r['Roles'] in ('Property Manager', 'Building Owner') and r['ContactId'] in con_acct}
for a in accounts:     # and every account a building names as its manager or owner (Lonestar was swapped in live)
    if a['RecordType.DeveloperName'] == 'Building':
        company_ids |= {a['Property_Manager__c'], a['Building_Owner__c']} - {''}
kind = {}
for a in accounts:
    kind[a['Id']] = 'building' if a['RecordType.DeveloperName'] == 'Building' else ('company' if a['Id'] in company_ids else 'tenant')
key = {}
counters = {}
def mk(prefix):
    counters[prefix] = counters.get(prefix, 0) + 1
    return '%s%s-%04d' % (PREFIX, prefix, counters[prefix])
for k in ('company', 'building', 'tenant'):
    for a in sorted((a for a in accounts if kind[a['Id']] == k), key=lambda a: a['Name']):
        key[a['Id']] = mk({'company': 'co', 'building': 'bldg', 'tenant': 'ten'}[k])
acct_cols_common = ['RPDemo_Key__c', 'Name', 'Type', 'Industry', 'Phone', 'Website', 'BillingStreet', 'BillingCity', 'BillingState',
                    'BillingPostalCode', 'BillingCountry', 'BillingLatitude', 'BillingLongitude', 'Description']
def acct_row(a):
    r = {c: clean(a.get(c, '')) for c in acct_cols_common if c != 'RPDemo_Key__c'}
    r['RPDemo_Key__c'] = key[a['Id']]
    return r
by_id = {a['Id']: a for a in accounts}
def ref(v): return key.get(v, '')
companies, buildings, tenants, building_tenants = [], [], [], []
for a in sorted(accounts, key=lambda a: key[a['Id']]):
    r = acct_row(a)
    if kind[a['Id']] == 'company':
        companies.append(r)
    elif kind[a['Id']] == 'building':
        r.update({'CoStar_Property_Id_RPDemo__c': a['CoStar_Property_Id__c'], 'Number_of_Floors_RPDemo__c': a['Building_Class__c'],
                  'Elevator_Dimensions_RPDemo__c': a['Elevator_Dimensions__c'], 'Loading_Dock_Access_RPDemo__c': a['Loading_Dock_Access__c'],
                  'Security_Requirements_RPDemo__c': a['Security_Requirements__c'],
                  'Property_Manager_RPDemo__c@Account': ref(a['Property_Manager__c']),
                  'Building_Owner_RPDemo__c@Account': ref(a['Building_Owner__c'])})
        buildings.append(r)
        if ref(a['Current_Tenant__c']):
            building_tenants.append({'RPDemo_Key__c': key[a['Id']], 'Current_Tenant_RPDemo__c@Account': ref(a['Current_Tenant__c'])})
    else:
        r.update({'ParentId@Account': ref(a['ParentId']), 'Current_Building_RPDemo__c@Account': ref(a['Current_Building__c']),
                  'Current_Suite_RPDemo__c': a['Current_Suite__c'], 'Lease_Commencement_RPDemo__c': rel_date(a['Lease_Commencement__c']),
                  'Lease_Expiration_RPDemo__c': rel_date(a['Lease_Expiration__c']), 'Account_Grade_RPDemo__c': a['Account_Grade__c'],
                  'Account_Tier_RPDemo__c': a['Account_Tier__c'], 'Target_Move_Date_RPDemo__c': rel_date(a['Target_Move_Date__c'])})
        tenants.append(r)
BLD_COLS = acct_cols_common + ['CoStar_Property_Id_RPDemo__c', 'Number_of_Floors_RPDemo__c', 'Elevator_Dimensions_RPDemo__c',
                               'Loading_Dock_Access_RPDemo__c', 'Security_Requirements_RPDemo__c', 'Property_Manager_RPDemo__c@Account',
                               'Building_Owner_RPDemo__c@Account']
TEN_COLS = acct_cols_common + ['ParentId@Account', 'Current_Building_RPDemo__c@Account', 'Current_Suite_RPDemo__c',
                               'Lease_Commencement_RPDemo__c', 'Lease_Expiration_RPDemo__c', 'Account_Grade_RPDemo__c',
                               'Account_Tier_RPDemo__c', 'Target_Move_Date_RPDemo__c']
write('01_Account_Company.csv', acct_cols_common, companies)
write('02_Account_Building.csv', BLD_COLS, buildings)
write('03_Account_Tenant.csv', TEN_COLS, tenants)
write('04_Account_Building_Tenant.csv', ['RPDemo_Key__c', 'Current_Tenant_RPDemo__c@Account'], building_tenants)

contacts = [c for c in contacts if c['AccountId'] in key]
ckey = {}
rows = []
for c in sorted(contacts, key=lambda c: (c['LastName'], c['FirstName'])):
    ckey[c['Id']] = mk('con')
    rows.append({'RPDemo_Key__c': ckey[c['Id']], 'FirstName': c['FirstName'], 'LastName': c['LastName'], 'AccountId@Account': key[c['AccountId']],
                 'Title': c['Title'], 'Email': c['Email'], 'Phone': c['Phone'], 'MobilePhone': c['MobilePhone'],
                 'MailingStreet': c['MailingStreet'], 'MailingCity': c['MailingCity'], 'MailingState': c['MailingState'],
                 'MailingPostalCode': c['MailingPostalCode'], 'Description': clean(c['Description'])})
write('05_Contact.csv', ['RPDemo_Key__c', 'FirstName', 'LastName', 'AccountId@Account', 'Title', 'Email', 'Phone', 'MobilePhone',
                         'MailingStreet', 'MailingCity', 'MailingState', 'MailingPostalCode', 'Description'], rows)
rows = []
for r in acr_all:
    if r['IsDirect'] != 'false' or r['AccountId'] not in key or r['ContactId'] not in ckey: continue
    rows.append({'AccountId@Account': key[r['AccountId']], 'ContactId@Contact': ckey[r['ContactId']], 'Roles': r['Roles'],
                 'IsActive': r['IsActive'], 'StartDate': rel_date(r['StartDate']), 'EndDate': rel_date(r['EndDate']),
                 'Relationship_Status_RPDemo__c': r['Relationship_Status__c'],
                 'Relationship_Start_RPDemo__c': rel_date(r['Relationship_Start_Date__c'] or r['Start_Date__c']),
                 'Relationship_End_RPDemo__c': rel_date(r['Relationship_End_Date__c'] or r['End_Date__c'])})
write('06_AccountContactRelation.csv', ['AccountId@Account', 'ContactId@Contact', 'Roles', 'IsActive', 'StartDate', 'EndDate',
                                        'Relationship_Status_RPDemo__c', 'Relationship_Start_RPDemo__c', 'Relationship_End_RPDemo__c'], rows)

leads = [l for l in load('04_leads') if l['CreatedDate'] >= RECENT]
lkey = {}
rows = []
for l in sorted(leads, key=lambda l: (l['Company'], l['LastName'])):
    lkey[l['Id']] = mk('lead')
    rows.append({'RPDemo_Key__c': lkey[l['Id']], 'FirstName': l['FirstName'], 'LastName': l['LastName'], 'Company': clean(l['Company']),
                 'Title': l['Title'], 'Status': l['Status'], 'LeadSource': l['LeadSource'], 'Rating': l['Rating'], 'Email': l['Email'],
                 'Phone': l['Phone'], 'Street': l['Street'], 'City': l['City'], 'State': l['State'], 'PostalCode': l['PostalCode'],
                 'Latitude': l['Latitude'], 'Longitude': l['Longitude'], 'Description': clean(l['Description']),
                 'CoStar_Property_Id_RPDemo__c': l['Building_CoStar_Property_Id__c']})
write('07_Lead.csv', ['RPDemo_Key__c', 'FirstName', 'LastName', 'Company', 'Title', 'Status', 'LeadSource', 'Rating', 'Email', 'Phone',
                      'Street', 'City', 'State', 'PostalCode', 'Latitude', 'Longitude', 'Description', 'CoStar_Property_Id_RPDemo__c'], rows)

# Products and prices: the general line items ExServ priced from
products = [p for p in load('08_products') if p['Family'] == 'Services']
pkey = {p['Id']: mk('prod') for p in products}
write('08_Product2.csv', ['RPDemo_Key__c', 'Name', 'ProductCode', 'Family', 'Description', 'IsActive', 'QuantityUnitOfMeasure'],
      [{'RPDemo_Key__c': pkey[p['Id']], 'Name': p['Name'], 'ProductCode': 'CS-' + p['Name'].upper()[:6], 'Family': p['Family'],
        'Description': clean(p['Description']), 'IsActive': 'true', 'QuantityUnitOfMeasure': p['QuantityUnitOfMeasure']} for p in products])
pbe = [e for e in load('10_price_book_entries') if e['Product2Id'] in pkey and e['Pricebook2.Name'].startswith('Standard')]
pbe_key = {}
rows = []
for e in pbe:
    if e['Product2Id'] in pbe_key: continue          # one standard price per product
    pbe_key[e['Product2Id']] = mk('pbe')
    rows.append({'RPDemo_Key__c': pbe_key[e['Product2Id']], 'Pricebook2Id@Pricebook2': 'STANDARD', 'Product2Id@Product2': pkey[e['Product2Id']],
                 'UnitPrice': e['UnitPrice'], 'IsActive': 'true'})
write('09_PricebookEntry.csv', ['RPDemo_Key__c', 'Pricebook2Id@Pricebook2', 'Product2Id@Product2', 'UnitPrice', 'IsActive'], rows)

opps = [o for o in load('05_opportunities') if o['CreatedDate'] >= RECENT and o['AccountId'] in key]
okey = {}
rows = []
HERO_NAME = 'BluePeak Advisors - Suite 1840 to 2320 Relocation'
hero_has_lines = {l['OpportunityId'] for l in load('06_opportunity_line_items')}
for o in sorted(opps, key=lambda o: (o['Name'] != HERO_NAME, o['CloseDate'], o['Name'])):
    okey[o['Id']] = mk('opp')
    rows.append({'RPDemo_Key__c': okey[o['Id']], 'Name': clean(o['Name']), 'AccountId@Account': key[o['AccountId']],
                 'Building_RPDemo__c@Account': key.get(o['Building__c'], ''), 'StageName': o['StageName'], 'Amount': o['Amount'],
                 'CloseDate': rel_date(o['CloseDate']), 'Type': o['Type'], 'LeadSource': o['LeadSource'], 'NextStep': clean(o['NextStep']),
                 'Description': clean(o['Description']), 'Pricebook2Id@Pricebook2': 'STANDARD' if o['Id'] in hero_has_lines else '',
                 'Crew_Size_RPDemo__c': o['Crew_Size__c'], 'Estimated_Days_RPDemo__c': o['Estimated_Days__c'],
                 'Trucks_Required_RPDemo__c': o['Trucks_Required__c'], 'On_Site_Dimensions_RPDemo__c': o['On_Site_Dimensions__c'],
                 'Site_Visit_Notes_RPDemo__c': clean(o['Site_Visit_Notes__c'])})
OPP_COLS_D = ['RPDemo_Key__c', 'Name', 'AccountId@Account', 'Building_RPDemo__c@Account', 'StageName', 'Amount', 'CloseDate', 'Type',
              'LeadSource', 'NextStep', 'Description', 'Pricebook2Id@Pricebook2', 'Crew_Size_RPDemo__c', 'Estimated_Days_RPDemo__c',
              'Trucks_Required_RPDemo__c', 'On_Site_Dimensions_RPDemo__c', 'Site_Visit_Notes_RPDemo__c']
write('10_Opportunity.csv', OPP_COLS_D, rows)
hero = next((o for o in opps if o['Name'] == HERO_NAME), None)
if not hero: problems.append('hero opportunity not found')
rows = []
for l in load('06_opportunity_line_items'):
    if l['OpportunityId'] not in okey or l['Product2Id'] not in pbe_key: continue
    rows.append({'OpportunityId@Opportunity': okey[l['OpportunityId']], 'PricebookEntryId@PricebookEntry': pbe_key[l['Product2Id']],
                 'Quantity': l['Quantity'], 'UnitPrice': l['UnitPrice'], 'Description': clean(l['Description'])})
# Product Name is a formula (the price book entry's product), so it is never loaded.
write('11_OpportunityLineItem.csv', ['OpportunityId@Opportunity', 'PricebookEntryId@PricebookEntry', 'Quantity', 'UnitPrice', 'Description'], rows)
quotes = [q for q in load('11_quotes') if q['OpportunityId'] in okey]
qkey = {q['Id']: mk('quote') for q in quotes}
write('12_Quote.csv', ['RPDemo_Key__c', 'Name', 'OpportunityId@Opportunity', 'Status', 'ExpirationDate', 'Description', 'Pricebook2Id@Pricebook2'],
      [{'RPDemo_Key__c': qkey[q['Id']], 'Name': clean(q['Name']), 'OpportunityId@Opportunity': okey[q['OpportunityId']], 'Status': q['Status'],
        'ExpirationDate': rel_date(q['ExpirationDate']), 'Description': clean(q['Description']), 'Pricebook2Id@Pricebook2': 'STANDARD'} for q in quotes])
write('13_QuoteLineItem.csv', ['RPDemo_Key__c', 'QuoteId@Quote', 'PricebookEntryId@PricebookEntry', 'Product2Id@Product2', 'Quantity', 'UnitPrice',
                               'Description'],
      [{'RPDemo_Key__c': mk('ql'), 'QuoteId@Quote': qkey[l['QuoteId']], 'PricebookEntryId@PricebookEntry': pbe_key[l['Product2Id']],
        'Product2Id@Product2': pkey[l['Product2Id']], 'Quantity': l['Quantity'], 'UnitPrice': l['UnitPrice'], 'Description': clean(l['Description'])}
       for l in load('12_quote_lines') if l['QuoteId'] in qkey and l['Product2Id'] in pbe_key])

# Field Service setup
write('14_OperatingHours.csv', ['RPDemo_Key__c', 'Name', 'TimeZone', 'Description'],
      [{'RPDemo_Key__c': 'cs-oh-0001', 'Name': 'DFW Crew Hours', 'TimeZone': 'America/Chicago',
        'Description': 'Install and move crews, weekdays 7 am - 6 pm, Saturday mornings.'}])
slots = [{'OperatingHoursId@OperatingHours': 'cs-oh-0001', 'DayOfWeek': d, 'StartTime': '07:00:00.000Z', 'EndTime': '18:00:00.000Z', 'Type': 'Normal'}
         for d in ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday')]
slots.append({'OperatingHoursId@OperatingHours': 'cs-oh-0001', 'DayOfWeek': 'Saturday', 'StartTime': '07:00:00.000Z', 'EndTime': '12:00:00.000Z', 'Type': 'Normal'})
write('15_TimeSlot.csv', ['OperatingHoursId@OperatingHours', 'DayOfWeek', 'StartTime', 'EndTime', 'Type'], slots)
write('16_ServiceTerritory.csv', ['RPDemo_Key__c', 'Name', 'OperatingHoursId@OperatingHours', 'IsActive', 'Street', 'City', 'State', 'PostalCode', 'Country'],
      [{'RPDemo_Key__c': 'cs-terr-0001', 'Name': 'Dallas–Fort Worth', 'OperatingHoursId@OperatingHours': 'cs-oh-0001', 'IsActive': 'true',
        'Street': '1100 Commerce Street', 'City': 'Dallas', 'State': 'TX', 'PostalCode': '75202', 'Country': 'United States'}])
write('17_WorkType.csv', ['RPDemo_Key__c', 'Name', 'Description', 'EstimatedDuration', 'DurationType', 'ShouldAutoCreateSvcAppt', 'MinimumCrewSize',
                          'RecommendedCrewSize'],
      [{'RPDemo_Key__c': 'cs-wt-0001', 'Name': WORK_TYPE, 'Description': 'Commercial office move or furniture installation.',
        'EstimatedDuration': '8', 'DurationType': 'Hours', 'ShouldAutoCreateSvcAppt': 'false', 'MinimumCrewSize': '2', 'RecommendedCrewSize': '6'}])
STEPS = [('Take Furniture Images', 'Photograph the furniture and the space before work starts.', True),
         ('Confirm Site Access', 'Loading dock, freight elevator and security sign-in confirmed with the building.', False),
         ('Verify Job Items and Quantities', 'Count every item against the work order line items. Escalate if anything is missing.', False),
         ('Record Existing Damage or Exceptions', 'Note and photograph anything damaged before the move.', False),
         ('Install According to Floor Plan', 'Place and install per the approved floor plan.', False),
         ('Take Completion Photos', 'Photograph the finished space.', False),
         ('Obtain Customer Sign-Off', 'Walk the space with the customer and capture the sign-off.', False)]
# The photo-capture flow can't be attached by a data load (ActionType is not writable); see the README.
write('18_WorkStepTemplate.csv', ['RPDemo_Key__c', 'Name', 'Description', 'IsActive'],
      [{'RPDemo_Key__c': 'cs-wst-%04d' % (i + 1), 'Name': n, 'Description': d, 'IsActive': 'true'}
       for i, (n, d, flow_step) in enumerate(STEPS)])
write('19_WorkPlanTemplate.csv', ['RPDemo_Key__c', 'Name', 'Description', 'IsActive', 'RelativeExecutionOrder'],
      [{'RPDemo_Key__c': 'cs-wpt-0001', 'Name': 'Commercial Move Work Plan', 'Description': 'The crew checklist for every commercial move.',
        'IsActive': 'true', 'RelativeExecutionOrder': '1'}])
write('20_WorkPlanTemplateEntry.csv', ['WorkPlanTemplateId@WorkPlanTemplate', 'WorkStepTemplateId@WorkStepTemplate', 'ExecutionOrder'],
      [{'WorkPlanTemplateId@WorkPlanTemplate': 'cs-wpt-0001', 'WorkStepTemplateId@WorkStepTemplate': 'cs-wst-%04d' % (i + 1),
        'ExecutionOrder': str(i + 1)} for i in range(len(STEPS))])
write('21_WorkPlanSelectionRule.csv', ['WorkPlanTemplateId@WorkPlanTemplate', 'WorkTypeId@WorkType', 'IsActive'],
      [{'WorkPlanTemplateId@WorkPlanTemplate': 'cs-wpt-0001', 'WorkTypeId@WorkType': 'cs-wt-0001', 'IsActive': 'true'}])

# Work orders: one for each of the ten most recent Closed Won deals, staged around load day.
opp_by_key = {okey[o['Id']]: o for o in opps}
won, seen = [], set()
for o in sorted((o for o in opps if o['StageName'] == 'Closed Won' and o['Name'] != HERO_NAME), key=lambda o: o['CloseDate'], reverse=True):
    if o['Name'] in seen: continue          # ExServ had pairs of deals with the same name: one work order per project
    seen.add(o['Name']); won.append(o)
won = won[:10]
bld_by_key = {r['RPDemo_Key__c']: r for r in buildings}
STAGE = [  # (work order status, completion outcome, appointment status, start day, start hour, hours, actual?)
    ('Completed', 'Completed – No Issues', 'Completed', -9, 13, 8, True),
    ('Completed', 'Completed – With Issues', 'Completed', -5, 13, 9, True),
    ('Completed', 'Completed – No Issues', 'Completed', -2, 14, 6, True),
    ('In Progress', '', 'In Progress', 0, 13, 8, 'start'),
    ('New', '', 'Dispatched', 0, 15, 6, False),
    ('New', '', 'Scheduled', 1, 13, 8, False),
    ('New', '', 'Scheduled', 1, 14, 5, False),
    ('New', '', 'Scheduled', 3, 13, 8, False),
    ('New', '', 'Scheduled', -1, 13, 6, False),          # delayed: should have finished yesterday
    ('New', '', 'None', 8, 13, 8, False),
]
NOTES = {'Completed – With Issues': 'Two workstations arrived with damaged returns; customer signed off on the rest. Replacement parts ordered.',
         'Completed – No Issues': 'Installed per floor plan. Customer walked the space and signed off.'}
wo_rows, woli_rows, sa_rows, sa_status = [], [], [], []
for i, o in enumerate(won):
    st = STAGE[i % len(STAGE)]
    wk = 'cs-wo-%04d' % (i + 1)
    ten = key[o['AccountId']]
    b = bld_by_key.get(key.get(o['Building__c'], ''), {})
    wo_rows.append({'RPDemo_Key__c': wk, 'AccountId@Account': ten, 'Opportunity_RPDemo__c@Opportunity': okey[o['Id']],
                    'WorkTypeId@WorkType': 'cs-wt-0001', 'ServiceTerritoryId@ServiceTerritory': 'cs-terr-0001',
                    'Status': st[0], 'Priority': 'Medium', 'Subject': clean(o['Name'])[:255],
                    'Description': 'Created from the Closed Won project. Crew of %s, %s day(s), %s truck(s).'
                                   % (o['Crew_Size__c'] or '6', o['Estimated_Days__c'] or '1', o['Trucks_Required__c'] or '1'),
                    'StartDate': 'D%+dT%02d:00:00Z' % (st[3], st[4]), 'EndDate': 'D%+dT%02d:00:00Z' % (st[3], st[4] + st[5]),
                    'Completion_Outcome_RPDemo__c': st[1], 'Technician_Notes_RPDemo__c': NOTES.get(st[1], ''),
                    'Street': b.get('BillingStreet', ''), 'City': b.get('BillingCity', ''), 'State': b.get('BillingState', ''),
                    'PostalCode': b.get('BillingPostalCode', ''), 'Country': b.get('BillingCountry', '')})
    crew = int(float(o['Crew_Size__c'] or 6))
    days = max(1, int(round(float(o['Estimated_Days__c'] or 1))))
    for item, qty, desc in (('Labor', crew * days, 'Crew hours on site'), ('Delivery', 1, 'Truck and delivery'),
                            ('Receiving', 1, 'Receive and stage furniture at the dock'), ('Disposal', 1, 'Haul away packaging and old furniture')):
        woli_rows.append({'WorkOrderId@WorkOrder': wk, 'Subject': item, 'Description': desc, 'Status': 'Completed' if st[0] == 'Completed' else 'New',
                          'Quantity_RPDemo__c': str(qty)})
    start = 'D%+dT%02d:00:00Z' % (st[3], st[4])
    end = 'D%+dT%02d:00:00Z' % (st[3], st[4] + st[5])
    if st[2] in ('Scheduled', 'Dispatched'):
        sa_status.append({'RPDemo_Key__c': 'cs-sa-%04d' % (i + 1), 'Status': 'Scheduled'})
    sa_rows.append({'RPDemo_Key__c': 'cs-sa-%04d' % (i + 1), 'ParentRecordId@': 'WorkOrder:' + wk,
                    'Status': 'None' if st[2] in ('Scheduled', 'Dispatched') else st[2],
                    'Subject': clean(o['Name'])[:255], 'EarliestStartTime': 'D%+dT12:00:00Z' % (st[3] - 2),
                    'DueDate': 'D%+dT23:00:00Z' % (st[3] + 5), 'SchedStartTime': start if st[2] != 'None' else '',
                    'SchedEndTime': end if st[2] != 'None' else '', 'ActualStartTime': start if st[6] else '',
                    'ActualEndTime': end if st[6] is True else '', 'Duration': str(st[5]), 'DurationType': 'Hours',
                    'ServiceTerritoryId@ServiceTerritory': 'cs-terr-0001', 'WorkTypeId@WorkType': 'cs-wt-0001',
                    'Street': b.get('BillingStreet', ''), 'City': b.get('BillingCity', ''), 'State': b.get('BillingState', ''),
                    'PostalCode': b.get('BillingPostalCode', ''), 'Country': b.get('BillingCountry', '')})
# The hero work order as it was in the demo (ExServ WO 00000032): BluePeak's move, Completed - With Issues, three
# appointments on demo day, the 7-step work plan done. No work type, so the org does not generate a second plan for it.
arch_wo = next(w for w in load('13_work_orders') if w['WorkOrderNumber'] == '00000032')
hero_key = okey[hero['Id']]
rb = next(r for r in buildings if r['Name'] == 'Riverfront Exchange Tower')
HW = 'cs-wo-%04d' % (len(wo_rows) + 1)
wo_rows.append({'RPDemo_Key__c': HW, 'AccountId@Account': key[hero['AccountId']], 'Opportunity_RPDemo__c@Opportunity': hero_key,
                'WorkTypeId@WorkType': '', 'ServiceTerritoryId@ServiceTerritory': 'cs-terr-0001', 'Status': 'Completed', 'Priority': 'High',
                'Subject': 'BluePeak Move & Installation – Riverfront Exchange Tower', 'Description': clean(arch_wo['Description']),
                'StartDate': 'D+0T15:00:00Z', 'EndDate': 'D+0T22:00:00Z', 'Completion_Outcome_RPDemo__c': 'Completed – With Issues',
                'Technician_Notes_RPDemo__c': clean(arch_wo['Technician_Notes__c']), 'Street': rb['BillingStreet'], 'City': rb['BillingCity'],
                'State': rb['BillingState'], 'PostalCode': rb['BillingPostalCode'], 'Country': rb['BillingCountry']})
for l in load('14_work_order_line_items'):
    if l['WorkOrderId'] == arch_wo['Id']:
        woli_rows.append({'WorkOrderId@WorkOrder': HW, 'Subject': l['Product_Name__c'], 'Description': clean(l['Description']),
                          'Status': 'Completed', 'Quantity_RPDemo__c': l['Quantity']})
for n, (a, b) in enumerate((('15', '17'), ('18', '20'), ('20', '22'))):
    k = 'cs-sa-%04d' % (len(sa_rows) + 1)
    sa_rows.append({'RPDemo_Key__c': k, 'ParentRecordId@': 'WorkOrder:' + HW, 'Status': 'None',
                    'Subject': 'BluePeak move – visit %d of 3' % (n + 1), 'EarliestStartTime': 'D-2T12:00:00Z', 'DueDate': 'D+3T23:00:00Z',
                    'SchedStartTime': 'D+0T%s:00:00Z' % a, 'SchedEndTime': 'D+0T%s:00:00Z' % b, 'ActualStartTime': '', 'ActualEndTime': '',
                    'Duration': '2', 'DurationType': 'Hours', 'ServiceTerritoryId@ServiceTerritory': 'cs-terr-0001', 'WorkTypeId@WorkType': '',
                    'Street': rb['BillingStreet'], 'City': rb['BillingCity'], 'State': rb['BillingState'], 'PostalCode': rb['BillingPostalCode'],
                    'Country': rb['BillingCountry']})
    sa_status.append({'RPDemo_Key__c': k, 'Status': 'Scheduled'})
arch_plan = next(p for p in load('28_work_plans') if p['ParentRecordId'] == arch_wo['Id'])
write('28_WorkPlan.csv', ['RPDemo_Key__c', 'Name', 'ParentRecordId@', 'ExecutionOrder', 'Description'],
      [{'RPDemo_Key__c': 'cs-wp-0001', 'Name': 'Commercial Move Work Plan', 'ParentRecordId@': 'WorkOrder:' + HW, 'ExecutionOrder': '1',
        'Description': 'The crew checklist for the BluePeak move.'}])
write('29_WorkStep.csv', ['WorkPlanId@WorkPlan', 'Name', 'ExecutionOrder', 'Status', 'Description'],
      [{'WorkPlanId@WorkPlan': 'cs-wp-0001', 'Name': STEPS[int(st['ExecutionOrder']) - 1][0], 'ExecutionOrder': st['ExecutionOrder'],
        'Status': st['Status'], 'Description': STEPS[int(st['ExecutionOrder']) - 1][1]}
       for st in sorted((x for x in load('29_work_steps') if x['WorkPlanId'] == arch_plan['Id']), key=lambda x: int(x['ExecutionOrder']))])
# Building details on every work order, as the Closed Won flow copies them (the hero's as they were in the demo)
WO_BLD = {'Number_of_Floors_RPDemo__c': 'Building_Class__c', 'Elevator_Dimensions_RPDemo__c': 'Elevator_Dimensions__c',
          'Loading_Dock_Access_RPDemo__c': 'Loading_Dock_Access__c', 'Security_Requirements_RPDemo__c': 'Security_Requirements__c'}
by_street = {r['BillingStreet']: r for r in buildings}
for r in wo_rows:
    if r['RPDemo_Key__c'] == HW:
        r.update({k: clean(arch_wo.get(v.replace('Building_Class__c', 'Number_of_Floors__c'), '')) for k, v in WO_BLD.items()})
    elif r['Street'] in by_street:
        r.update({k: clean(by_street[r['Street']].get(v, '')) for k, v in WO_BLD.items()})
WO_COLS = ['RPDemo_Key__c', 'AccountId@Account', 'Opportunity_RPDemo__c@Opportunity', 'WorkTypeId@WorkType', 'ServiceTerritoryId@ServiceTerritory',
           'Status', 'Priority', 'Subject', 'Description', 'StartDate', 'EndDate', 'Completion_Outcome_RPDemo__c', 'Technician_Notes_RPDemo__c',
           'Street', 'City', 'State', 'PostalCode', 'Country'] + list(WO_BLD)
write('22_WorkOrder.csv', WO_COLS, wo_rows)
write('23_WorkOrderLineItem.csv', ['WorkOrderId@WorkOrder', 'Subject', 'Description', 'Status', 'Quantity_RPDemo__c'], woli_rows)
write('24_ServiceAppointment.csv', ['RPDemo_Key__c', 'ParentRecordId@', 'Status', 'Subject', 'EarliestStartTime', 'DueDate', 'SchedStartTime',
                                    'SchedEndTime', 'ActualStartTime', 'ActualEndTime', 'Duration', 'DurationType',
                                    'ServiceTerritoryId@ServiceTerritory', 'WorkTypeId@WorkType', 'Street', 'City', 'State', 'PostalCode', 'Country'],
      sa_rows)
write('25_ServiceAppointment_Schedule.csv', ['RPDemo_Key__c', 'Status'], sa_status)

# Activities on the demo's accounts, opportunities, contacts and leads
def what(w_id, w_type):
    if w_type == 'Account' and w_id in key: return 'Account:' + key[w_id]
    if w_type == 'Opportunity' and w_id in okey: return 'Opportunity:' + okey[w_id]
    return ''
def who(w_id, w_type):
    if w_type == 'Contact' and w_id in ckey: return 'Contact:' + ckey[w_id]
    if w_type == 'Lead' and w_id in lkey: return 'Lead:' + lkey[w_id]
    return ''
rows = []
for t in load('30_tasks'):
    if t['CreatedDate'] < RECENT: continue
    wt, wh = what(t['WhatId'], t['What.Type']), who(t['WhoId'], t['Who.Type'])
    if not (wt or wh): continue
    if wh.startswith('Lead:'): wt = ''                          # a task on a lead can't also name an account
    rows.append({'RPDemo_Key__c': mk('task'), 'Subject': clean(t['Subject']), 'Status': t['Status'], 'Priority': t['Priority'],
                 'ActivityDate': rel_date(t['ActivityDate']), 'TaskSubtype': t['TaskSubtype'], 'WhatId@': wt, 'WhoId@': wh,
                 'Description': clean(t['Description'])})
write('26_Task.csv', ['RPDemo_Key__c', 'Subject', 'Status', 'Priority', 'ActivityDate', 'TaskSubtype', 'WhatId@', 'WhoId@', 'Description'], rows)
rows = []
for e in load('31_events'):
    if e['CreatedDate'] < RECENT: continue
    wt, wh = what(e['WhatId'], e['What.Type']), who(e['WhoId'], e['Who.Type'])
    if not (wt or wh): continue
    if wh.startswith('Lead:'): wt = ''
    rows.append({'RPDemo_Key__c': mk('event'), 'Subject': clean(e['Subject']), 'StartDateTime': rel_dt(e['StartDateTime']),
                 'EndDateTime': rel_dt(e['EndDateTime']), 'Location': clean(e['Location']), 'WhatId@': wt, 'WhoId@': wh,
                 'Description': clean(e['Description'])})
write('27_Event.csv', ['RPDemo_Key__c', 'Subject', 'StartDateTime', 'EndDateTime', 'Location', 'WhatId@', 'WhoId@', 'Description'], rows)

plan = {'keyPrefix': PREFIX, 'steps': [
    {'file': '01_Account_Company.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': RT_COMPANY, 'blankUnknownPicklists': ['Type', 'Industry']},
    {'file': '02_Account_Building.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': RT_BUILDING, 'blankUnknownPicklists': ['Type', 'Industry']},
    {'file': '03_Account_Tenant.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': RT_TENANT, 'blankUnknownPicklists': ['Type', 'Industry']},
    {'file': '04_Account_Building_Tenant.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': RT_BUILDING,
     'replaceWhere': "RPDemo_Key__c LIKE '{prefix}bldg-%' AND Current_Tenant_RPDemo__c != null"},
    {'file': '05_Contact.csv', 'object': 'Contact', 'mode': 'upsert', 'recordType': RT_CONTACT},
    {'file': '06_AccountContactRelation.csv', 'object': 'AccountContactRelation', 'mode': 'replace',
     'replaceWhere': "IsDirect = false AND Account.RPDemo_Key__c LIKE '{prefix}%'", 'blankUnknownPicklists': ['Roles']},
    {'file': '07_Lead.csv', 'object': 'Lead', 'mode': 'upsert', 'recordType': RT_LEAD, 'blankUnknownPicklists': ['LeadSource', 'Status', 'Rating']},
    {'file': '08_Product2.csv', 'object': 'Product2', 'mode': 'upsert', 'blankUnknownPicklists': ['Family']},
    {'file': '09_PricebookEntry.csv', 'object': 'PricebookEntry', 'mode': 'upsert'},
    {'file': '10_Opportunity.csv', 'object': 'Opportunity', 'mode': 'upsert', 'recordType': RT_OPP, 'blankUnknownPicklists': ['Type', 'LeadSource']},
    {'file': '11_OpportunityLineItem.csv', 'object': 'OpportunityLineItem', 'mode': 'replace',
     'replaceWhere': "Opportunity.RPDemo_Key__c LIKE '{prefix}%'"},
    {'file': '12_Quote.csv', 'object': 'Quote', 'mode': 'upsert', 'recordType': RT_QUOTE, 'blankUnknownPicklists': ['Status']},
    {'file': '13_QuoteLineItem.csv', 'object': 'QuoteLineItem', 'mode': 'upsert'},
    {'file': '14_OperatingHours.csv', 'object': 'OperatingHours', 'mode': 'upsert'},
    {'file': '15_TimeSlot.csv', 'object': 'TimeSlot', 'mode': 'replace', 'replaceWhere': "OperatingHours.RPDemo_Key__c LIKE '{prefix}%'"},
    {'file': '16_ServiceTerritory.csv', 'object': 'ServiceTerritory', 'mode': 'upsert'},
    {'file': '17_WorkType.csv', 'object': 'WorkType', 'mode': 'upsert'},
    {'file': '18_WorkStepTemplate.csv', 'object': 'WorkStepTemplate', 'mode': 'upsert'},
    {'file': '19_WorkPlanTemplate.csv', 'object': 'WorkPlanTemplate', 'mode': 'upsert'},
    {'file': '20_WorkPlanTemplateEntry.csv', 'object': 'WorkPlanTemplateEntry', 'mode': 'replace',
     'replaceWhere': "WorkPlanTemplate.RPDemo_Key__c LIKE '{prefix}%'"},
    {'file': '21_WorkPlanSelectionRule.csv', 'object': 'WorkPlanSelectionRule', 'mode': 'replace',
     'replaceWhere': "WorkPlanTemplate.RPDemo_Key__c LIKE '{prefix}%'"},
    {'file': '22_WorkOrder.csv', 'object': 'WorkOrder', 'mode': 'upsert', 'recordType': RT_WO},
    {'file': '23_WorkOrderLineItem.csv', 'object': 'WorkOrderLineItem', 'mode': 'replace', 'replaceWhere': "WorkOrder.RPDemo_Key__c LIKE '{prefix}%'"},
    {'file': '24_ServiceAppointment.csv', 'object': 'ServiceAppointment', 'mode': 'upsert'},
    # Second pass: the appointments that are scheduled (created unscheduled above). Counted on their own.
    {'file': '25_ServiceAppointment_Schedule.csv', 'object': 'ServiceAppointment', 'mode': 'upsert',
     'replaceWhere': "RPDemo_Key__c LIKE '{prefix}sa-%' AND Status = 'Scheduled'"},
    {'file': '28_WorkPlan.csv', 'object': 'WorkPlan', 'mode': 'upsert'},
    {'file': '29_WorkStep.csv', 'object': 'WorkStep', 'mode': 'replace', 'replaceWhere': "WorkPlan.RPDemo_Key__c LIKE '{prefix}%'"},
    {'file': '26_Task.csv', 'object': 'Task', 'mode': 'replace'},
    {'file': '27_Event.csv', 'object': 'Event', 'mode': 'replace'},
], 'check': [{'label': 'BluePeak (the hero project)', 'file': '10_Opportunity.csv', 'match': {'Name': HERO_NAME},
              'fields': ['StageName', 'Building_RPDemo__c@Account', 'Crew_Size_RPDemo__c', 'Trucks_Required_RPDemo__c']}]}
wr(os.path.join(DEST, 'data', 'load-plan.json'), json.dumps(plan, indent=2, ensure_ascii=False) + '\n')

# No CoStar in the demo type (Marc, Nov 24: too close to ExServ). The archive's CoStar field, lead source and report
# become a generic listing service; the ExServ restorable build maps these back to CoStar.
GENERIC = [('CoStar_Property_Id_RPDemo__c', 'Property_Listing_Id_RPDemo__c'), ('CoStar_Property_Id_cField', 'Property_Listing_Id_cField'),
           ('CoStar Property Id', 'Property Listing Id'), ('Commercial_CoStar_Leads_RPDemo', 'Commercial_Listing_Leads_RPDemo'),
           ('CoStar Leads By Status', 'Listing Service Leads By Status'), ('CoStar', 'Listing Service')]
def generic(t):
    for a, b in GENERIC: t = t.replace(a, b)
    return t
for root, _, files in os.walk(DEST, topdown=False):
    for f in files:
        if f in ('README.md', 'demo.json', 'maps-setup.md', 'demo-script.md'): continue
        p_ = os.path.join(root, f); t = open(p_, encoding='utf-8').read()
        if 'CoStar' in t: open(p_, 'w', encoding='utf-8', newline='\n').write(generic(t))
        if 'CoStar' in f: os.rename(p_, os.path.join(root, generic(f)))

# =============================================================== 4. checks
BANNED = re.compile(r'ex\s*serv|anchor medical|bayfront|riverstone office holdings llc', re.I)
for root, _, files in os.walk(DEST):
    for f in files:
        if f in HAND_WRITTEN: continue
        t = rd(os.path.join(root, f))
        m = BANNED.search(t + ' ' + f)
        if m: problems.append('%s: "%s"' % (os.path.relpath(os.path.join(root, f), DEST), m.group(0)))
for root, _, files in os.walk(DMAIN):
    for f in files:
        for m in re.finditer(r'([A-Za-z0-9_]+__c)(?![A-Za-z0-9_])', rd(os.path.join(root, f))):
            n = m.group(1)
            if n in FIELDS and n not in KEPT_NEW: problems.append('%s still names %s' % (f, n)); break
for t, ms in types.items():
    for m in ms:
        name = m.split('/')[-1].split('.')[-1]
        if t not in ('Layout', 'StandardValueSet', 'Profile', 'BusinessProcess') and len(name) > 40:
            problems.append('%s %s is over 40 characters' % (t, m))
for root, _, files in os.walk(os.path.join(DMAIN, 'objects')):
    for f in files:
        if f.endswith('.listView-meta.xml'):
            lbl = re.search(r'<label>([^<]*)', rd(os.path.join(root, f))).group(1)
            if len(lbl.replace('&amp;', '&')) > 40: problems.append('list view label over 40: ' + lbl)
chk = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check-list-views.js'), DEST], capture_output=True, text=True)
print(chk.stdout.rstrip())
if chk.returncode: problems.append('list views missing')
print('Harvested demo-types/commercial-services: %d components' % sum(len(v) for v in types.values()))
for f in sorted(os.listdir(os.path.join(DEST, 'data'))):
    if f.endswith('.csv'):
        print('  %-34s %4d rows' % (f, sum(1 for _ in csv.reader(open(os.path.join(DEST, 'data', f), encoding='utf-8'))) - 1))
if problems:
    print('PROBLEMS:'); [print('  - ' + p) for p in problems[:60]]; sys.exit(1)

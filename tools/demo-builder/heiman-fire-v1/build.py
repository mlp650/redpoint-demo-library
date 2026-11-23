#!/usr/bin/env python3
"""Heiman Fire Maps demo (RPDemo): metadata generator.

Writes archive/heiman-fire/restorable/main and manifest/package.xml. data.py writes the data files.
Run from the repo root:  python3 tools/demo-builder/heiman-fire-v1/build.py

The XML patterns come from tools/demo-builder/fuel-distribution-v1/build.py, whose output is what deployed
cleanly into build-sdo and the greenfield SDO. Fix this script, never its output (until the folder is curated
in an org and captured; from then on capture.sh owns the files).

Field API names start with Heiman_ so they can't collide with another demo's fields in the same org
(MFG Chemical already has Account.Sage_Customer_ID_RPDemo__c, Activity.Visit_Outcome__c and so on).
Labels stay plain and were checked against every other demo's labels on the same objects.
"""
import os, shutil
from xml.sax.saxutils import escape as esc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
D = 'archive/heiman-fire/restorable'
P = f'{ROOT}/{D}/main/default'
API = '68.0'
NS = 'http://soap.sforce.com/2006/04/metadata'

RT_ACC, RT_CON, RT_PROD = 'Heiman_Fire_Department_RPDemo', 'Heiman_Contact_RPDemo', 'Heiman_Product_RPDemo'
ORD, LINE = 'Heiman_Sales_Order_RPDemo__c', 'Heiman_Order_Line_RPDemo__c'
APP = 'Heiman_Fire_RPDemo'
PERMSET = 'Heiman_Fire_Access_RPDemo'
RF, DF = 'Heiman_Fire_Reports_RPDemo', 'Heiman_Fire_Dashboards_RPDemo'
DASH = 'Heiman_Sales_Visits_RPDemo'

MANIFEST = {}
def add(t, m): MANIFEST.setdefault(t, []).append(m)
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
def wrap(tag, body): return f'<?xml version="1.0" encoding="UTF-8"?>\n<{tag} xmlns="{NS}">\n{body}\n</{tag}>\n'
def x(tag, val, ind=4): return f'{" "*ind}<{tag}>{esc(str(val))}</{tag}>'

# ======================= picklists =======================
CUSTOMER_STATUS = ['Active', 'Lapsed', 'Prospect']
DEPT_TYPES = ['Career', 'Combination', 'Volunteer', 'Industrial Brigade']
TERRITORIES = ['Sioux Falls Metro', 'East River SD', 'West River SD', 'North Dakota', 'Minnesota and Iowa']
ROLES = ['Fire Chief', 'Assistant Chief', 'Battalion Chief', 'Captain', 'Training Officer', 'Fire Board', 'Purchasing', 'Safety Manager']
RELATIONSHIP = [('Known', 'Met'), 'Not Yet Met', 'No Longer There']   # value Known, label Met (Nov 23)
PRODUCT_LINES = ['Gear Cleaning and Inspection', 'Apparatus Fabrication', 'SCBA and Respiratory', 'Turnout Gear and PPE', 'Hose and Nozzles', 'Rescue Tools', 'Detection and Thermal Imaging', 'Service and Testing']
ORDER_STATUS = ['Draft', 'Activated']   # Heiman's orders are Draft or Activated (Scott, Nov 23)
ENTERED_BY = ['Sales Rep', 'Sales Support']
VISIT_RESULT = ['Quote Requested', 'Follow-Up Needed', 'Relationship Visit', 'No One Available']
SUPPORT_STATUS = ['New', 'In Progress', 'Quote Sent']
CONTACT_CHANGE = ['No Change', 'New Contact Met', 'Contact Left or Retired', 'Contact Info Updated']

# ======================= fields =======================
FIELDS = {}   # obj -> list of (api, editable)
def field(obj, api, label, ftype, **k):
    assert len(api) - 3 <= 40, api
    assert len(label) <= 40, label
    e = {'fullName': api, 'label': label}
    if ftype == 'Formula':
        e['formula'] = k['formula']; e['type'] = k['returns']
        if k['returns'] in ('Number', 'Currency', 'Percent'):
            e['precision'] = k.get('precision', 18); e['scale'] = k.get('scale', 0)
        e['formulaTreatBlanksAs'] = k.get('blanks', 'BlankAsZero')
    elif ftype == 'Summary':
        e['type'] = 'Summary'; e['summaryForeignKey'] = k['fk']; e['summaryOperation'] = 'sum'; e['summarizedField'] = k['of']
    else:
        e['type'] = ftype
        if ftype not in ('MasterDetail', 'Checkbox'): e['required'] = 'false'
        if ftype == 'Text': e['length'] = k.get('length', 255)
        if ftype in ('Number', 'Currency', 'Percent'): e['precision'] = k['precision']; e['scale'] = k['scale']
        if ftype == 'Checkbox': e['defaultValue'] = 'false'
        if ftype == 'Lookup':
            e['deleteConstraint'] = 'SetNull'; e['referenceTo'] = k['to']
            e['relationshipLabel'] = k['rlabel']; e['relationshipName'] = k['rname']
        if ftype == 'MasterDetail':
            e['referenceTo'] = k['to']; e['relationshipLabel'] = k['rlabel']; e['relationshipName'] = k['rname']
            e['relationshipOrder'] = 0; e['reparentableMasterDetail'] = 'false'; e['writeRequiresMasterRead'] = 'false'
        if k.get('external'): e['externalId'] = 'true'; e['unique'] = 'true'; e['caseSensitive'] = 'false'
    if 'help' in k: e['inlineHelpText'] = k['help']
    if 'desc' in k: e['description'] = k['desc']
    lines = [x(t, e[t]) for t in sorted(e)]
    if 'values' in k:
        vals = ''.join(f'\n            <value>\n                <fullName>{esc(v[0] if isinstance(v, tuple) else v)}</fullName>\n                <default>false</default>\n                <label>{esc(v[1] if isinstance(v, tuple) else v)}</label>\n            </value>' for v in k['values'])
        lines.append(f'    <valueSet>\n        <restricted>true</restricted>\n        <valueSetDefinition>\n            <sorted>false</sorted>{vals}\n        </valueSetDefinition>\n    </valueSet>')
    write(f'{P}/objects/{obj}/fields/{api}.field-meta.xml', wrap('CustomField', '\n'.join(lines)))
    add('CustomField', f'{obj}.{api}')
    if ftype != 'MasterDetail':
        FIELDS.setdefault(obj, []).append((api, ftype not in ('Formula', 'Summary')))

# --- Account: what the rep sees before walking in (Sage summary + visit planning) ---
A = 'Account'
field(A, 'Heiman_Sage_Customer_No_RPDemo__c', 'Sage Customer Number', 'Text', length=20,
      help='The customer number in Sage. Orders only sync for departments that have one.')
field(A, 'Heiman_Customer_Status_RPDemo__c', 'Customer Status', 'Picklist', values=CUSTOMER_STATUS,
      help='Active: bought in the last 12 months. Lapsed: bought before, nothing in 12 months. Prospect: never bought.')
field(A, 'Heiman_Department_Type_RPDemo__c', 'Department Type', 'Picklist', values=DEPT_TYPES)
field(A, 'Heiman_Territory_RPDemo__c', 'Territory', 'Picklist', values=TERRITORIES)
field(A, 'Heiman_Last_Purchase_RPDemo__c', 'Last Purchase', 'Date', help='Date of the most recent order in Sage.')
field(A, 'Heiman_Sales_12_Months_RPDemo__c', 'Sales (Last 12 Months)', 'Currency', precision=14, scale=0)
field(A, 'Heiman_Sales_Prior_12_Months_RPDemo__c', 'Sales (Prior 12 Months)', 'Currency', precision=14, scale=0)
field(A, 'Heiman_Sales_Trend_RPDemo__c', 'Sales Trend', 'Formula', returns='Text', formula=(
    'IF(AND(Heiman_Sales_12_Months_RPDemo__c = 0, Heiman_Sales_Prior_12_Months_RPDemo__c = 0), "No purchases", '
    'IF(Heiman_Sales_12_Months_RPDemo__c = 0, "Nothing this year", '
    'IF(Heiman_Sales_Prior_12_Months_RPDemo__c = 0, "New this year", '
    'IF(Heiman_Sales_12_Months_RPDemo__c >= Heiman_Sales_Prior_12_Months_RPDemo__c * 1.1, "Up", '
    'IF(Heiman_Sales_12_Months_RPDemo__c <= Heiman_Sales_Prior_12_Months_RPDemo__c * 0.9, "Down", "Flat")))))'),
    help='Last 12 months compared with the 12 months before.')
field(A, 'Heiman_Days_Since_Contact_RPDemo__c', 'Days Since Last Contact', 'Formula', returns='Number', blanks='BlankAsBlank',
      formula='IF(ISBLANK(LastActivityDate), NULL, TODAY() - LastActivityDate)',
      help='Days since the last logged visit, call or email (Last Activity). Updates on its own when a visit is checked out.')
field(A, 'Heiman_Visit_Due_RPDemo__c', 'Visit Due', 'Formula', returns='Checkbox', blanks='BlankAsBlank',
      formula='OR(ISBLANK(LastActivityDate), TODAY() - LastActivityDate > 90)',
      help='Checked when nobody has logged a visit, call or email in 90 days.')
field(A, 'Heiman_Next_Visit_Focus_RPDemo__c', 'Next Visit Focus', 'Text', length=255,
      help='What the rep should cover on the next stop.')

# --- Contact: who we know, who we haven't met ---
C = 'Contact'
field(C, 'Heiman_Department_Role_RPDemo__c', 'Department Role', 'Picklist', values=ROLES)
field(C, 'Heiman_Relationship_RPDemo__c', 'Relationship', 'Picklist', values=RELATIONSHIP,
      help='Met: a rep has met them. Not Yet Met: on file, no visit with them yet. No Longer There: left or retired.')

# --- Product2: the catalog the order lines point at ---
field('Product2', 'Heiman_Product_Line_RPDemo__c', 'Product Line', 'Picklist', values=PRODUCT_LINES)

# --- Activity: the Maps check-out form (Task field set Heiman_Visit_Check_Out) ---
V = 'Activity'
field(V, 'Heiman_Visit_Result_RPDemo__c', 'Visit Result', 'Picklist', values=VISIT_RESULT)
field(V, 'Heiman_Spoke_With_RPDemo__c', 'Spoke With', 'Text', length=120, help='Name and title of who you talked to.')
field(V, 'Heiman_Send_to_Sales_Support_RPDemo__c', 'Send to Sales Support', 'Checkbox',
      help='Check to hand this to the sales support coordinator for a quote.')
field(V, 'Heiman_Quote_Request_RPDemo__c', 'Quote Request Details', 'TextArea', help='What they want quoted.')
field(V, 'Heiman_Sales_Support_Status_RPDemo__c', 'Sales Support Status', 'Picklist', values=SUPPORT_STATUS,
      help='Set by the sales support coordinator.')
field(V, 'Heiman_Contact_Change_RPDemo__c', 'Contact Change', 'Picklist', values=CONTACT_CHANGE)
field(V, 'Heiman_New_Contact_Details_RPDemo__c', 'New Contact Details', 'TextArea',
      help='Who is new or who left, with title, phone and email if you have them.')

# ======================= custom objects: Sage order history =======================
def cobj(api, label, plural, name_label, desc, compact, autonum=None, controlled=False):
    nf = (f'    <nameField>\n        <displayFormat>{autonum}</displayFormat>\n        <label>{name_label}</label>\n        <type>AutoNumber</type>\n    </nameField>'
          if autonum else f'    <nameField>\n        <label>{name_label}</label>\n        <type>Text</type>\n    </nameField>')
    body = '\n'.join([x('allowInChatterGroups', 'false'), x('compactLayoutAssignment', compact), x('deploymentStatus', 'Deployed'),
        x('description', desc), x('enableActivities', 'false' if controlled else 'true'), x('enableBulkApi', 'true'), x('enableFeeds', 'false'),
        x('enableHistory', 'false'), x('enableLicensing', 'false'), x('enableReports', 'true'), x('enableSearch', 'true'),
        x('enableSharing', 'true'), x('enableStreamingApi', 'true'), x('label', label), nf, x('pluralLabel', plural),
        x('sharingModel', 'ControlledByParent' if controlled else 'ReadWrite'), x('visibility', 'Public')])
    write(f'{P}/objects/{api}/{api}.object-meta.xml', wrap('CustomObject', body))
    add('CustomObject', api)

cobj(ORD, 'Sales Order', 'Sales Orders', 'Sage Order Number', 'Orders and invoices synced from Sage (Heiman Fire, RPDemo).', 'Heiman_Sales_Order_RPDemo')
cobj(LINE, 'Order Line', 'Order Lines', 'Line', 'Line items on a Sage order (Heiman Fire, RPDemo).', 'Heiman_Order_Line_RPDemo',
     autonum='OL-{00000}', controlled=True)

for o in (ORD, LINE):
    field(o, 'RPDemo_Key__c', 'RPDemo Key', 'Text', length=100, external=True)
field(ORD, 'Account_RPDemo__c', 'Fire Department', 'Lookup', to='Account', rlabel='Sales Orders', rname='Heiman_Sales_Orders')
field(ORD, 'Order_Date_RPDemo__c', 'Order Start Date', 'Date')
field(ORD, 'Sage_Status_RPDemo__c', 'Status', 'Picklist', values=ORDER_STATUS)
field(ORD, 'PO_Number_RPDemo__c', 'Customer PO', 'Text', length=40)
field(ORD, 'Invoice_Number_RPDemo__c', 'Invoice #', 'Text', length=30)
field(ORD, 'Invoice_Date_RPDemo__c', 'Invoice Date', 'Date')
field(ORD, 'Entered_By_RPDemo__c', 'Entered By', 'Picklist', values=ENTERED_BY,
      help='Sales Support: entered by the sales support coordinator after a rep called it in.')
field(ORD, 'Order_Summary_RPDemo__c', 'Order Summary', 'Text', length=255)

field(LINE, 'Sales_Order_RPDemo__c', 'Sales Order', 'MasterDetail', to=ORD, rlabel='Order Lines', rname='Heiman_Order_Lines')
field(LINE, 'Product_RPDemo__c', 'Product', 'Lookup', to='Product2', rlabel='Heiman Order Lines', rname='Heiman_Order_Lines')
field(LINE, 'Quantity_RPDemo__c', 'Quantity', 'Number', precision=8, scale=0)
field(LINE, 'Unit_Price_RPDemo__c', 'Unit Price', 'Currency', precision=12, scale=2)
field(LINE, 'Line_Total_RPDemo__c', 'Line Total', 'Currency', precision=14, scale=2)
field(LINE, 'Product_Line_RPDemo__c', 'Product Line', 'Formula', returns='Text',
      formula='TEXT(Product_RPDemo__r.Heiman_Product_Line_RPDemo__c)')
field(ORD, 'Order_Total_RPDemo__c', 'Order Amount', 'Summary', fk=f'{LINE}.Sales_Order_RPDemo__c', of=f'{LINE}.Line_Total_RPDemo__c')

for o, motif in ((ORD, 'Custom98: Truck'), (LINE, 'Custom13: Box')):
    write(f'{P}/tabs/{o}.tab-meta.xml', wrap('CustomTab', x('customObject', 'true') + '\n' + x('motif', motif)))
    add('CustomTab', o)

# Layouts for the custom objects (same name as Salesforce's auto-created default, so they're the assigned layout)
E, R, Q = 'Edit', 'Readonly', 'Required'
def layout(obj, label, sections, related=()):
    secs = []
    for title, c1, c2 in sections:
        cols = ''
        for col in (c1, c2):
            items = ''.join(f'\n            <layoutItems>\n                <behavior>{b}</behavior>\n                <field>{f}</field>\n            </layoutItems>' for f, b in col)
            cols += f'\n        <layoutColumns>{items}\n        </layoutColumns>'
        secs.append(f'    <layoutSections>\n        <customLabel>true</customLabel>\n        <detailHeading>true</detailHeading>\n        <editHeading>true</editHeading>\n        <label>{esc(title)}</label>{cols}\n        <style>TwoColumnsTopToBottom</style>\n    </layoutSections>')
    rl = ''.join(f'\n    <relatedLists>' + ''.join(f'\n        <fields>{f}</fields>' for f in fields) + f'\n        <relatedList>{name}</relatedList>\n    </relatedLists>' for name, fields in related)
    body = '\n'.join(secs) + rl + '\n' + '\n'.join([x('showEmailCheckbox', 'false'), x('showHighlightsPanel', 'false'), x('showInteractionLogPanel', 'false'),
                                                    x('showRunAssignmentRulesCheckbox', 'false'), x('showSubmitAndAttachButton', 'false')])
    write(f'{P}/layouts/{obj}-{label} Layout.layout-meta.xml', wrap('Layout', body))
    add('Layout', f'{obj}-{label} Layout')
layout(ORD, 'Sales Order', [
    ('Order', [('Name', Q), ('Account_RPDemo__c', E), ('Order_Date_RPDemo__c', E), ('Order_Summary_RPDemo__c', E)],
              [('Sage_Status_RPDemo__c', E), ('Order_Total_RPDemo__c', R), ('Entered_By_RPDemo__c', E), ('OwnerId', E)]),
    ('Invoice', [('Invoice_Number_RPDemo__c', E), ('Invoice_Date_RPDemo__c', E)], [('PO_Number_RPDemo__c', E), ('RPDemo_Key__c', E)])],
    related=[(f'{LINE}.Sales_Order_RPDemo__c', ['NAME', 'Product_RPDemo__c', 'Quantity_RPDemo__c', 'Unit_Price_RPDemo__c', 'Line_Total_RPDemo__c'])])
layout(LINE, 'Order Line', [
    ('Line', [('Name', R), ('Sales_Order_RPDemo__c', Q), ('Product_RPDemo__c', E)],
             [('Quantity_RPDemo__c', E), ('Unit_Price_RPDemo__c', E), ('Line_Total_RPDemo__c', E), ('Product_Line_RPDemo__c', R)]),
    ('System', [('RPDemo_Key__c', E)], [])])

# ======================= compact layouts and record types =======================
def compact(obj, name, label, fields):
    write(f'{P}/objects/{obj}/compactLayouts/{name}.compactLayout-meta.xml',
          wrap('CompactLayout', x('fullName', name) + '\n' + '\n'.join(x('fields', f) for f in fields) + '\n' + x('label', label)))
    add('CompactLayout', f'{obj}.{name}')
compact('Account', 'Heiman_Fire_Department_RPDemo', 'Heiman Fire Department (RPDemo)',
        ['Name', 'Heiman_Customer_Status_RPDemo__c', 'Heiman_Department_Type_RPDemo__c', 'Heiman_Last_Purchase_RPDemo__c', 'Heiman_Sales_12_Months_RPDemo__c', 'OwnerId'])
compact('Contact', 'Heiman_Contact_RPDemo', 'Heiman Contact (RPDemo)',
        ['Name', 'Heiman_Department_Role_RPDemo__c', 'Heiman_Relationship_RPDemo__c', 'AccountId', 'Phone'])
compact('Product2', 'Heiman_Product_RPDemo', 'Heiman Product (RPDemo)', ['Name', 'ProductCode', 'Heiman_Product_Line_RPDemo__c'])
compact(ORD, 'Heiman_Sales_Order_RPDemo', 'Heiman Sales Order (RPDemo)',
        ['Name', 'Account_RPDemo__c', 'Order_Date_RPDemo__c', 'Sage_Status_RPDemo__c', 'Order_Total_RPDemo__c'])
compact(LINE, 'Heiman_Order_Line_RPDemo', 'Heiman Order Line (RPDemo)', ['Name', 'Product_RPDemo__c', 'Quantity_RPDemo__c', 'Line_Total_RPDemo__c'])

def rectype(obj, name, label, desc, comp, picks):
    b = [x('fullName', name), x('active', 'true'), x('compactLayoutAssignment', comp), x('description', desc), x('label', label)]
    for pk, vals in picks.items():
        v = ''.join(f'\n        <values>\n            <fullName>{esc(s[0] if isinstance(s, tuple) else s)}</fullName>\n            <default>false</default>\n        </values>' for s in vals)
        b.append(f'    <picklistValues>\n        <picklist>{pk}</picklist>{v}\n    </picklistValues>')
    write(f'{P}/objects/{obj}/recordTypes/{name}.recordType-meta.xml', wrap('RecordType', '\n'.join(b)))
    add('RecordType', f'{obj}.{name}')
rectype('Account', RT_ACC, 'Fire Department', 'Fire departments and brigades Heiman Fire sells to (RPDemo).', 'Heiman_Fire_Department_RPDemo',
        {'Heiman_Customer_Status_RPDemo__c': CUSTOMER_STATUS, 'Heiman_Department_Type_RPDemo__c': DEPT_TYPES, 'Heiman_Territory_RPDemo__c': TERRITORIES})
rectype('Contact', RT_CON, 'Fire Department Contact', 'Chiefs, officers and purchasing contacts at fire departments (RPDemo).', 'Heiman_Contact_RPDemo',
        {'Heiman_Department_Role_RPDemo__c': ROLES, 'Heiman_Relationship_RPDemo__c': RELATIONSHIP})
rectype('Product2', RT_PROD, 'Fire Equipment', 'Heiman Fire catalog items (RPDemo).', 'Heiman_Product_RPDemo',
        {'Heiman_Product_Line_RPDemo__c': PRODUCT_LINES})

# ======================= Maps check-out form =======================
CHECKOUT = ['Heiman_Visit_Result_RPDemo__c', 'Heiman_Spoke_With_RPDemo__c', 'Description', 'Heiman_Send_to_Sales_Support_RPDemo__c',
            'Heiman_Quote_Request_RPDemo__c', 'Heiman_Contact_Change_RPDemo__c', 'Heiman_New_Contact_Details_RPDemo__c']
fs = x('fullName', 'Heiman_Visit_Check_Out') + '\n' + x('description', 'Heiman Fire: the Salesforce Maps check-out form (Custom Disposition).') + '\n' + \
     '\n'.join(f'    <displayedFields>\n        <field>{f}</field>\n        <isFieldManaged>false</isFieldManaged>\n        <isRequired>false</isRequired>\n    </displayedFields>' for f in CHECKOUT) + \
     '\n' + x('label', 'Heiman Visit Check-Out')
write(f'{P}/objects/Task/fieldSets/Heiman_Visit_Check_Out.fieldSet-meta.xml', wrap('FieldSet', fs))
add('FieldSet', 'Task.Heiman_Visit_Check_Out')

# ======================= list views (scoped to Heiman records) =======================
def lv(obj, name, label, cols, filters, scope='Everything'):
    assert len(label) <= 40, label
    f = ''.join(f'\n    <filters>\n        <field>{a}</field>\n        <operation>{op}</operation>' + (f'\n        <value>{esc(v)}</value>' if v != '' else '') + '\n    </filters>' for a, op, v in filters)
    body = x('fullName', name) + '\n' + '\n'.join(x('columns', c) for c in cols) + '\n' + x('filterScope', scope) + f + '\n' + x('label', label)
    write(f'{P}/objects/{obj}/listViews/{name}.listView-meta.xml', wrap('ListView', body))
    add('ListView', f'{obj}.{name}')
ARt = ('ACCOUNT.RECORDTYPE', 'equals', f'Account.{RT_ACC}')
ACOLS = ['ACCOUNT.NAME', 'Heiman_Customer_Status_RPDemo__c', 'Heiman_Department_Type_RPDemo__c', 'ACCOUNT.ADDRESS1_CITY',
         'Heiman_Last_Purchase_RPDemo__c', 'Heiman_Sales_12_Months_RPDemo__c', 'Heiman_Days_Since_Contact_RPDemo__c', 'CORE.USERS.ALIAS']
lv('Account', 'Heiman_All_Departments', 'Heiman – All Fire Departments', ACOLS, [ARt])
lv('Account', 'Heiman_My_Departments', 'Heiman – My Fire Departments', ACOLS, [ARt], scope='Mine')
lv('Account', 'Heiman_Visit_Due', 'Heiman – Visit Due (90+ Days)', ACOLS, [ARt, ('Heiman_Visit_Due_RPDemo__c', 'equals', '1')])
lv('Account', 'Heiman_Never_Purchased', 'Heiman – Never Purchased', ACOLS, [ARt, ('Heiman_Customer_Status_RPDemo__c', 'equals', 'Prospect')])
lv('Account', 'Heiman_Lapsed_Customers', 'Heiman – Lapsed Customers', ACOLS, [ARt, ('Heiman_Customer_Status_RPDemo__c', 'equals', 'Lapsed')])
CRt = ('CONTACT.RECORDTYPE', 'equals', f'Contact.{RT_CON}')
CCOLS = ['FULL_NAME', 'ACCOUNT.NAME', 'Heiman_Department_Role_RPDemo__c', 'Heiman_Relationship_RPDemo__c', 'CONTACT.PHONE1', 'CONTACT.EMAIL']
lv('Contact', 'Heiman_All_Contacts', 'Heiman – All Contacts', CCOLS, [CRt])
lv('Contact', 'Heiman_Not_Yet_Met', 'Heiman – Not Yet Met', CCOLS, [CRt, ('Heiman_Relationship_RPDemo__c', 'equals', 'Not Yet Met')])
lv('Contact', 'Heiman_No_Longer_There', 'Heiman – No Longer There', CCOLS, [CRt, ('Heiman_Relationship_RPDemo__c', 'equals', 'No Longer There')])
lv('Product2', 'Heiman_Products', 'Heiman – Products', ['PRODUCT2.NAME', 'PRODUCT2.CUSTOMER_PRODUCT_ID', 'Heiman_Product_Line_RPDemo__c'],
   [('Heiman_Product_Line_RPDemo__c', 'notEqual', '')])
OCOLS = ['NAME', 'Account_RPDemo__c', 'Order_Date_RPDemo__c', 'Sage_Status_RPDemo__c', 'Order_Total_RPDemo__c', 'Invoice_Number_RPDemo__c', 'Entered_By_RPDemo__c']
lv(ORD, 'Heiman_All_Sales_Orders', 'Heiman – All Sales Orders', OCOLS, [])
lv(ORD, 'Heiman_Open_and_Shipped', 'Heiman – Draft Orders', OCOLS, [('Sage_Status_RPDemo__c', 'equals', 'Draft')])   # API name kept from v1
lv(ORD, 'Heiman_Entered_by_Sales_Support', 'Heiman – Entered by Sales Support', OCOLS, [('Entered_By_RPDemo__c', 'equals', 'Sales Support')])
lv(LINE, 'Heiman_All_Order_Lines', 'Heiman – All Order Lines',
   ['NAME', 'Sales_Order_RPDemo__c', 'Product_RPDemo__c', 'Quantity_RPDemo__c', 'Line_Total_RPDemo__c', 'Product_Line_RPDemo__c'], [])

# ======================= record pages (Header and Right Sidebar, Dynamic Forms) =======================
class Page:
    def __init__(self): self.regions = []; self.n = 0
    def uid(self, p): self.n += 1; return f'{p}{self.n}'
    @staticmethod
    def prop(name, value=None, vlist=None):
        if vlist is not None:
            items = ''.join(f'\n                    <valueListItems>\n                        <value>{esc(v)}</value>\n                    </valueListItems>' for v in vlist)
            return f'            <componentInstanceProperties>\n                <name>{name}</name>\n                <valueList>{items}\n                </valueList>\n            </componentInstanceProperties>'
        if value is None:
            return f'            <componentInstanceProperties>\n                <name>{name}</name>\n            </componentInstanceProperties>'
        return f'            <componentInstanceProperties>\n                <name>{name}</name>\n                <value>{esc(value)}</value>\n            </componentInstanceProperties>'
    def comp(self, name, props=(), vis=None):
        v = ''
        if vis:
            v = f'\n            <visibilityRule>\n                <criteria>\n                    <leftValue>{esc(vis[0])}</leftValue>\n                    <operator>{vis[1]}</operator>\n                    <rightValue>{esc(vis[2])}</rightValue>\n                </criteria>\n            </visibilityRule>'
        ident = name.replace(':', '_') + '_' + str(self.n + 1); self.n += 1
        return f'        <itemInstances>\n            <componentInstance>\n' + ''.join(p + '\n' for p in props) + f'                <componentName>{name}</componentName>\n                <identifier>{ident}</identifier>{v}\n            </componentInstance>\n        </itemInstances>'
    def fld(self, f, behavior):
        ident = 'Record' + ''.join(ch for ch in f if ch.isalnum()) + 'Field'
        return f'        <itemInstances>\n            <fieldInstance>\n                <fieldInstanceProperties>\n                    <name>uiBehavior</name>\n                    <value>{behavior}</value>\n                </fieldInstanceProperties>\n                <fieldItem>Record.{f}</fieldItem>\n                <identifier>{ident}</identifier>\n            </fieldInstance>\n        </itemInstances>'
    def region(self, name, items, kind='Region'):
        self.regions.append('    <flexiPageRegions>\n' + ''.join(i + '\n' for i in items) + f'        <name>{name}</name>\n        <type>{kind}</type>\n    </flexiPageRegions>')
    def section(self, label, col1, col2):
        c1, c2, cols = self.uid('Facet-col'), self.uid('Facet-col'), self.uid('Facet-cols')
        self.region(c1, [self.fld(f, b) for f, b in col1], 'Facet')
        self.region(c2, [self.fld(f, b) for f, b in col2], 'Facet')
        self.region(cols, [self.comp('flexipage:column', [Page.prop('body', c1)]), self.comp('flexipage:column', [Page.prop('body', c2)])], 'Facet')
        return self.comp('flexipage:fieldSection', [Page.prop('columns', cols), Page.prop('horizontalAlignment', 'false'), Page.prop('label', label)])
    def save(self, name, label, sobject, template, ptype, desc):
        body = '\n'.join(self.regions) + '\n' + x('description', desc) + '\n' + x('masterLabel', label)
        if sobject: body += '\n' + x('sobjectType', sobject)
        body += f'\n    <template>\n        <name>{template}</name>\n    </template>\n' + x('type', ptype)
        write(f'{P}/flexipages/{name}.flexipage-meta.xml', wrap('FlexiPage', body))
        add('FlexiPage', name)

def drl(pg, parent, rel, label, fields, actions=None):
    props = [Page.prop('actionNames', vlist=actions)] if actions else []
    return pg.comp('lst:dynamicRelatedList', props + [Page.prop('adminFilters'), Page.prop('maxRecordsToDisplay', '10'),
        Page.prop('parentFieldApiName', f'{parent}.Id'), Page.prop('relatedListApiName', rel),
        Page.prop('relatedListDisplayType', 'ADVGRID'),
        Page.prop('relatedListFieldAliases', vlist=fields), Page.prop('relatedListLabel', label),
        Page.prop('showActionBar', 'true'), Page.prop('sortFieldAlias', '__DEFAULT__'), Page.prop('sortFieldOrder', 'Default')])

def record_page(name, label, sobject, sections, related, banner=None, related_first=False):
    """Details first (Marc's rule: pages open on Details, never on Related)."""
    pg = Page()
    pg.region('header', [pg.comp('force:highlightsPanel', [Page.prop('collapsed', 'false'), Page.prop('numVisibleActions', '3')])])
    detail = pg.uid('Facet-detail')
    pg.region(detail, [pg.section(*s) for s in sections], 'Facet')
    tabs = [pg.comp('flexipage:tab', [Page.prop('active', 'true'), Page.prop('body', detail), Page.prop('title', 'Standard.Tab.detail')])]
    if related:
        rel = pg.uid('Facet-related')
        pg.region(rel, related(pg), 'Facet')
        tabs.append(pg.comp('flexipage:tab', [Page.prop('body', rel), Page.prop('title', 'Standard.Tab.relatedLists')]))
    tabset = pg.uid('Facet-tabs')
    pg.region(tabset, tabs, 'Facet')
    main = []
    if banner:
        main.append(pg.comp('flexipage:richText', [Page.prop('decorate', 'true'), Page.prop('richTextValue', banner[0])], vis=banner[1]))
    main.append(pg.comp('flexipage:tabset', [Page.prop('tabs', tabset)]))
    pg.region('main', main)
    pg.region('sidebar', [pg.comp('runtime_sales_activities:activityPanel')])
    pg.save(name, label, sobject, 'flexipage:recordHomeTemplateDesktop', 'RecordPage', f'Heiman Fire {sobject} page: details left, activity right (RPDemo).')

N, RO = 'none', 'readonly'
record_page('Heiman_Fire_Department_RPDemo', 'Heiman Fire Department (RPDemo)', 'Account',
    [('Before You Walk In', [('Heiman_Next_Visit_Focus_RPDemo__c', N), ('Heiman_Customer_Status_RPDemo__c', N), ('Heiman_Days_Since_Contact_RPDemo__c', RO)],
                            [('Heiman_Last_Purchase_RPDemo__c', N), ('Heiman_Sales_Trend_RPDemo__c', RO), ('Heiman_Visit_Due_RPDemo__c', RO)]),
     ('Department', [('Name', N), ('Heiman_Department_Type_RPDemo__c', N), ('Phone', N), ('BillingAddress', N)],
                    [('Heiman_Sage_Customer_No_RPDemo__c', N), ('Heiman_Territory_RPDemo__c', N), ('OwnerId', N)]),
     ('Sales History (Sage)', [('Heiman_Sales_12_Months_RPDemo__c', N)], [('Heiman_Sales_Prior_12_Months_RPDemo__c', N)])],
    lambda pg: [drl(pg, 'Account', 'Contacts', 'Who We Know',
                    ['FULL_NAME', 'Heiman_Department_Role_RPDemo__c', 'Heiman_Relationship_RPDemo__c', 'CONTACT.PHONE1'], actions=['NewContact']),
                drl(pg, 'Account', 'Heiman_Sales_Orders__r', 'Orders and Invoices',
                    ['NAME', 'Order_Date_RPDemo__c', 'Order_Summary_RPDemo__c', 'Sage_Status_RPDemo__c', 'Order_Total_RPDemo__c', 'Invoice_Number_RPDemo__c'])],
    banner=('<p><b>Visit due:</b> nobody has logged a visit, call or email here in 90 days.</p>', ('{!Record.Heiman_Visit_Due_RPDemo__c}', 'EQUAL', 'true')))
record_page('Heiman_Contact_RPDemo', 'Heiman Contact (RPDemo)', 'Contact',
    [('Contact', [('Name', N), ('Title', N), ('AccountId', N)], [('MobilePhone', N), ('Phone', N), ('Email', N)]),
     ('Relationship', [('Heiman_Department_Role_RPDemo__c', N)], [('Heiman_Relationship_RPDemo__c', N)])],
    None)
record_page('Heiman_Sales_Order_RPDemo', 'Heiman Sales Order (RPDemo)', ORD,
    [('Order', [('Name', RO), ('Account_RPDemo__c', N), ('Order_Date_RPDemo__c', N), ('Order_Summary_RPDemo__c', N)],
               [('Sage_Status_RPDemo__c', N), ('Order_Total_RPDemo__c', RO), ('Entered_By_RPDemo__c', N), ('OwnerId', N)]),
     ('Invoice', [('Invoice_Number_RPDemo__c', N), ('Invoice_Date_RPDemo__c', N)], [('PO_Number_RPDemo__c', N)])],
    lambda pg: [drl(pg, ORD, 'Heiman_Order_Lines__r', 'Order Lines',
                    ['NAME', 'Product_RPDemo__c', 'Quantity_RPDemo__c', 'Unit_Price_RPDemo__c', 'Line_Total_RPDemo__c'])])

# Home page: the visits dashboard, today's tasks
h = Page()
h.region('top', [h.comp('desktopDashboards:embeddedDashboard', [Page.prop('dashboardName', DASH), Page.prop('hideOnError', 'true')])])
h.region('bottomLeft', []); h.region('bottomRight', [])
h.region('sidebar', [h.comp('runtime_sales_activities:todayTaskContainer'), h.comp('home:eventContainer')])
h.save('Heiman_Home_RPDemo', 'Heiman Fire Home (RPDemo)', None, 'home:desktopTemplate', 'HomePage', 'Heiman Fire Home: sales visits dashboard and today\'s tasks (RPDemo).')

# ======================= app =======================
def ao(content, obj, ff):
    return f'    <actionOverrides>\n        <actionName>{"Tab" if obj == "standard-home" else "View"}</actionName>\n        <content>{content}</content>\n        <formFactor>{ff}</formFactor>\n        <skipRecordTypeSelect>false</skipRecordTypeSelect>\n        <type>Flexipage</type>\n        <pageOrSobjectType>{obj}</pageOrSobjectType>\n    </actionOverrides>'
def pao(content, obj, rt, ff):
    return f'    <profileActionOverrides>\n        <actionName>View</actionName>\n        <content>{content}</content>\n        <formFactor>{ff}</formFactor>\n        <pageOrSobjectType>{obj}</pageOrSobjectType>\n        <recordType>{obj}.{rt}</recordType>\n        <type>Flexipage</type>\n        <profile>Admin</profile>\n    </profileActionOverrides>'
PAGES = {'Account': 'Heiman_Fire_Department_RPDemo', 'Contact': 'Heiman_Contact_RPDemo', ORD: 'Heiman_Sales_Order_RPDemo'}
RTS = {'Account': RT_ACC, 'Contact': RT_CON}
overrides = [ao('Heiman_Home_RPDemo', 'standard-home', 'Large')] + [ao(c, o, ff) for o, c in PAGES.items() for ff in ('Large', 'Small')]
app = '\n'.join(overrides) + '\n' + '\n'.join([
    '    <brand>\n        <headerColor>#B22222</headerColor>\n        <shouldOverrideOrgTheme>false</shouldOverrideOrgTheme>\n    </brand>',
    x('description', 'Heiman Fire Equipment: fire departments, Sage orders and invoices, and sales visits run from Salesforce Maps.'),
    x('formFactors', 'Small'), x('formFactors', 'Large'),
    x('isNavAutoTempTabsDisabled', 'false'), x('isNavPersonalizationDisabled', 'false'), x('isNavTabPersistenceDisabled', 'false'),
    x('label', 'Heiman Fire'), x('navType', 'Standard')]) + '\n' + \
    '\n'.join(pao(PAGES[o], o, RTS[o], ff) for o in ('Account', 'Contact') for ff in ('Large', 'Small')) + '\n' + '\n'.join(
    [x('setupExperience', 'all')] + [x('tabs', t) for t in ['standard-home', 'maps__Maps', 'standard-Account', 'standard-Contact', ORD,
                                                              'standard-report', 'standard-Dashboard']] + [x('uiType', 'Lightning')])
write(f'{P}/applications/{APP}.app-meta.xml', wrap('CustomApplication', app))
add('CustomApplication', APP)

# ======================= permission set =======================
fp = []
KEYS = [('Account', 'RPDemo_Key__c'), ('Contact', 'RPDemo_Key__c'), ('Product2', 'RPDemo_Key__c'), ('Task', 'RPDemo_Key__c'), ('Event', 'RPDemo_Key__c')]
perm_rows = [(o, a, ed) for o in sorted(FIELDS) for a, ed in sorted(FIELDS[o])]
expanded = []
for o, a, ed in perm_rows:
    if o == 'Activity': expanded += [('Event', a, ed), ('Task', a, ed)]   # activity fields need both (docs/process.md)
    else: expanded.append((o, a, ed))
expanded += [(o, a, True) for o, a in KEYS]
for o, a, ed in sorted(set(expanded)):
    fp.append(f'    <fieldPermissions>\n        <editable>{"true" if ed else "false"}</editable>\n        <field>{o}.{a}</field>\n        <readable>true</readable>\n    </fieldPermissions>')
OBJ_PERMS = ['Account', 'Contact', LINE, ORD, 'Product2']
op = ''.join(f'\n    <objectPermissions>\n        <allowCreate>true</allowCreate>\n        <allowDelete>true</allowDelete>\n        <allowEdit>true</allowEdit>\n        <allowRead>true</allowRead>\n        <modifyAllRecords>false</modifyAllRecords>\n        <object>{o}</object>\n        <viewAllRecords>false</viewAllRecords>\n    </objectPermissions>'
             for o in OBJ_PERMS)
rtv = ''.join(f'\n    <recordTypeVisibilities>\n        <recordType>{r}</recordType>\n        <visible>true</visible>\n    </recordTypeVisibilities>'
              for r in [f'Account.{RT_ACC}', f'Contact.{RT_CON}', f'Product2.{RT_PROD}'])
tabs = ''.join(f'\n    <tabSettings>\n        <tab>{o}</tab>\n        <visibility>Visible</visibility>\n    </tabSettings>' for o in [LINE, ORD])
ps = f'    <applicationVisibilities>\n        <application>{APP}</application>\n        <visible>true</visible>\n    </applicationVisibilities>\n' + \
     x('description', 'Access to the Heiman Fire Maps demo: app, objects, fields, record types and the RPDemo keys (RPDemo).') + '\n' + '\n'.join(fp) + '\n' + \
     x('hasActivationRequired', 'false') + '\n' + x('label', 'Heiman Fire Access (RPDemo)') + op + rtv + tabs
write(f'{P}/permissionsets/{PERMSET}.permissionset-meta.xml', wrap('PermissionSet', ps))
add('PermissionSet', PERMSET)

# ======================= report type, reports, dashboard =======================
ACC_RT_COLS = ['Name', 'Owner', 'RecordType', 'BillingCity', 'BillingState', 'LastActivityDate',
               'Heiman_Customer_Status_RPDemo__c', 'Heiman_Department_Type_RPDemo__c', 'Heiman_Territory_RPDemo__c', 'Heiman_Sage_Customer_No_RPDemo__c',
               'Heiman_Last_Purchase_RPDemo__c', 'Heiman_Sales_12_Months_RPDemo__c', 'Heiman_Sales_Prior_12_Months_RPDemo__c',
               'Heiman_Sales_Trend_RPDemo__c', 'Heiman_Days_Since_Contact_RPDemo__c', 'Heiman_Visit_Due_RPDemo__c', 'Heiman_Next_Visit_Focus_RPDemo__c']
c = ''.join(f'\n        <columns>\n            <checkedByDefault>false</checkedByDefault>\n            <field>{f}</field>\n            <table>Account</table>\n        </columns>' for f in ACC_RT_COLS)
write(f'{P}/reportTypes/Heiman_Departments_RPDemo.reportType-meta.xml', wrap('ReportType', '\n'.join([
    x('baseObject', 'Account'), x('category', 'other'), x('deployed', 'true'),
    x('description', 'Heiman Fire departments with the Sage sales summary and visit planning fields (RPDemo).'), x('label', 'Heiman Fire Departments')]) +
    f'\n    <sections>{c}\n        <masterLabel>Fire Departments</masterLabel>\n    </sections>'))
add('ReportType', 'Heiman_Departments_RPDemo')

write(f'{P}/reports/{RF}.reportFolder-meta.xml', wrap('ReportFolder', x('accessType', 'Public') + '\n' + x('name', 'Heiman Fire Reports') + '\n' + x('publicFolderAccess', 'ReadWrite')))
add('Report', RF)
write(f'{P}/dashboards/{DF}.dashboardFolder-meta.xml', wrap('DashboardFolder', x('accessType', 'Public') + '\n' + x('name', 'Heiman Fire Dashboards') + '\n' + x('publicFolderAccess', 'ReadWrite')))
add('Dashboard', DF)

def crit(col, op, v):
    return f'\n        <criteriaItems>\n            <column>{col}</column>\n            <columnToColumn>false</columnToColumn>\n            <isUnlocked>true</isUnlocked>\n            <operator>{op}</operator>\n            <value>{esc(v)}</value>\n        </criteriaItems>'
def report(name, label, rtype, cols, filters, desc, group=None, params=(), tf=None, sort=None, boolean=None):
    body = ''.join((f'\n    <columns>\n        <aggregateTypes>{a}</aggregateTypes>\n        <field>{f}</field>\n    </columns>' if a else f'\n    <columns>\n        <field>{f}</field>\n    </columns>') for f, a in cols).lstrip('\n')
    body += '\n' + x('currency', 'USD') + '\n' + x('description', desc)
    if filters:
        body += '\n    <filter>' + (f'\n        <booleanFilter>{boolean}</booleanFilter>' if boolean else '') + ''.join(crit(*f) for f in filters) + '\n        <language>en_US</language>\n    </filter>'
    body += '\n' + x('format', 'Summary' if group else 'Tabular')
    if group:
        body += f'\n    <groupingsDown>\n        <dateGranularity>Day</dateGranularity>\n        <field>{group}</field>\n        <sortOrder>Asc</sortOrder>\n    </groupingsDown>'
    body += '\n' + x('name', label)
    body += ''.join(f'\n    <params>\n        <name>{k}</name>\n        <value>{v}</value>\n    </params>' for k, v in params)
    body += '\n' + '\n'.join([x('reportType', rtype), x('scope', 'organization'), x('showDetails', 'true'), x('showGrandTotal', 'true'), x('showSubTotals', 'true')])
    if sort: body += '\n' + x('sortColumn', sort[0]) + '\n' + x('sortOrder', sort[1])
    body += f'\n    <timeFrameFilter>\n        <dateColumn>{tf}</dateColumn>\n        <interval>INTERVAL_CUSTOM</interval>\n    </timeFrameFilter>'
    write(f'{P}/reports/{RF}/{name}.report-meta.xml', wrap('Report', body))
    add('Report', f'{RF}/{name}')

# Activity reports. Visits are recognised by a Visit Result, not by the RPDemo key, so visits checked out live in
# the demo show up too. Only Heiman's check-out form sets that field.
VR, SW, SS, QR = (f'Activity.{f}' for f in ('Heiman_Visit_Result_RPDemo__c', 'Heiman_Spoke_With_RPDemo__c', 'Heiman_Sales_Support_Status_RPDemo__c', 'Heiman_Quote_Request_RPDemo__c'))
CC, NC, STS = 'Activity.Heiman_Contact_Change_RPDemo__c', 'Activity.Heiman_New_Contact_Details_RPDemo__c', 'Activity.Heiman_Send_to_Sales_Support_RPDemo__c'
TASKS = (('closed', 'all'), ('type', 't'), ('co', '1'))
report('Heiman_Visits_by_Rep_RPDemo', 'Visits by Rep (Last 90 Days)', 'Activity',
       [('DUE_DATE', None), ('ACCOUNT', None), (SW, None), (VR, None)],
       [(VR, 'notEqual', ''), ('DUE_DATE', 'equals', 'LAST_N_DAYS:90')], 'Station visits logged in the last 90 days, by rep.',
       group='ASSIGNED', params=TASKS, tf='DUE_DATE')
report('Heiman_Visit_Results_RPDemo', 'Visit Results (Last 90 Days)', 'Activity',
       [('DUE_DATE', None), ('ACCOUNT', None), ('ASSIGNED', None), (SW, None)],
       [(VR, 'notEqual', ''), ('DUE_DATE', 'equals', 'LAST_N_DAYS:90')], 'What came out of station visits in the last 90 days.',
       group=VR, params=TASKS, tf='DUE_DATE')
report('Heiman_Quote_Requests_RPDemo', 'Quote Requests for Sales Support', 'Activity',
       [('DUE_DATE', None), ('ACCOUNT', None), ('ASSIGNED', None), (SW, None), (QR, None), (SS, None)],
       [(STS, 'equals', '1'), (SS, 'notEqual', 'Quote Sent')], 'Visits a rep handed to sales support that are not quoted yet.',
       params=TASKS, tf='DUE_DATE', sort=('DUE_DATE', 'Desc'))
report('Heiman_Contact_Changes_RPDemo', 'Contact Changes from Visits', 'Activity',
       [('DUE_DATE', None), ('ACCOUNT', None), (CC, None), (NC, None), ('ASSIGNED', None)],
       [(CC, 'notEqual', ''), (CC, 'notEqual', 'No Change')], 'New and departed contacts reps picked up on visits, for sales support and marketing.',
       params=TASKS, tf='DUE_DATE', sort=('DUE_DATE', 'Desc'))
AR = ('Account$RecordType', 'equals', f'Account.{RT_ACC}')
report('Heiman_Departments_Due_RPDemo', 'Fire Departments Due for a Visit', 'Heiman_Departments_RPDemo__c',
       [('Account$Name', None), ('Account$Heiman_Customer_Status_RPDemo__c', None), ('Account$Heiman_Days_Since_Contact_RPDemo__c', None),
        ('Account$Heiman_Last_Purchase_RPDemo__c', None), ('Account$Heiman_Sales_12_Months_RPDemo__c', 'Sum')],
       [AR, ('Account$Heiman_Visit_Due_RPDemo__c', 'equals', '1')], 'Departments with no visit, call or email in 90 days, by rep.',
       group='Account$Owner', params=(('co', '1'),), tf='Account$Heiman_Last_Purchase_RPDemo__c')
report('Heiman_Sales_by_Rep_RPDemo', 'Sales by Rep (Last 12 Months)', 'Heiman_Departments_RPDemo__c',
       [('Account$Name', None), ('Account$Heiman_Customer_Status_RPDemo__c', None), ('Account$Heiman_Sales_Trend_RPDemo__c', None),
        ('Account$Heiman_Sales_12_Months_RPDemo__c', 'Sum'), ('Account$Heiman_Sales_Prior_12_Months_RPDemo__c', 'Sum')],
       [AR], 'Sage sales for the last 12 months by rep.',
       group='Account$Owner', params=(('co', '1'),), tf='Account$Heiman_Last_Purchase_RPDemo__c')

def dcomp(col, row, span, ctype, header, rep, group, summary, agg=None):
    cs = f'\n                <chartSummary>' + (f'\n                    <aggregate>{agg}</aggregate>' if agg else '') + f'\n                    <axisBinding>y</axisBinding>\n                    <column>{summary}</column>\n                </chartSummary>'
    extra = '\n                <showTotal>true</showTotal>' if ctype == 'Donut' else ''
    return f'''        <dashboardGridComponents>
            <colSpan>{span}</colSpan>
            <columnIndex>{col}</columnIndex>
            <dashboardComponent>
                <autoselectColumnsFromReport>false</autoselectColumnsFromReport>
                <chartAxisRange>Auto</chartAxisRange>{cs}
                <componentType>{ctype}</componentType>
                <displayUnits>Auto</displayUnits>
                <drillEnabled>false</drillEnabled>
                <drillToDetailEnabled>false</drillToDetailEnabled>
                <enableHover>true</enableHover>
                <expandOthers>false</expandOthers>
                <groupingColumn>{group}</groupingColumn>
                <groupingSortProperties/>
                <header>{esc(header)}</header>
                <legendPosition>Bottom</legendPosition>
                <report>{RF}/{rep}</report>
                <showPercentage>false</showPercentage>{extra}
                <showValues>true</showValues>
                <sortBy>RowLabelAscending</sortBy>
                <useReportChart>false</useReportChart>
            </dashboardComponent>
            <rowIndex>{row}</rowIndex>
            <rowSpan>8</rowSpan>
        </dashboardGridComponents>'''
comps = [dcomp(0, 0, 6, 'Bar', 'Station visits by rep (90 days)', 'Heiman_Visits_by_Rep_RPDemo', 'ASSIGNED', 'RowCount'),
         dcomp(6, 0, 6, 'Donut', 'Visit results (90 days)', 'Heiman_Visit_Results_RPDemo', VR, 'RowCount'),
         dcomp(0, 8, 6, 'Column', 'Departments due for a visit', 'Heiman_Departments_Due_RPDemo', 'Account$Owner', 'RowCount'),
         dcomp(6, 8, 6, 'Bar', 'Sales by rep (12 months)', 'Heiman_Sales_by_Rep_RPDemo', 'Account$Owner', 'Account$Heiman_Sales_12_Months_RPDemo__c', 'Sum')]
dash = '\n'.join([x('backgroundEndColor', '#FFFFFF'), x('backgroundFadeDirection', 'Diagonal'), x('backgroundStartColor', '#FFFFFF'),
                  x('chartTheme', 'light'), x('colorPalette', 'unity'), x('dashboardChartTheme', 'light'), x('dashboardColorPalette', 'unity')]) + \
    '\n    <dashboardGridLayout>\n' + '\n'.join(comps) + '\n        <numberOfColumns>12</numberOfColumns>\n        <rowHeight>36</rowHeight>\n    </dashboardGridLayout>\n' + \
    '\n'.join([x('dashboardType', 'SpecifiedUser'), x('description', 'Heiman Fire: who the reps are seeing, what comes of it, and who is overdue (RPDemo).'), x('isGridLayout', 'true'),
               x('runningUser', 'replaced-by-install.sh'), x('textColor', '#000000'), x('title', 'Heiman Sales Visits'),
               x('titleColor', '#000000'), x('titleSize', '12')])
write(f'{P}/dashboards/{DF}/{DASH}.dashboard-meta.xml', wrap('Dashboard', dash))
add('Dashboard', f'{DF}/{DASH}')

# ======================= manifest =======================
types = ''.join(f'    <types>\n' + ''.join(f'        <members>{esc(m)}</members>\n' for m in sorted(set(v))) + f'        <name>{t}</name>\n    </types>\n' for t, v in sorted(MANIFEST.items()))
write(f'{ROOT}/{D}/manifest/package.xml', f'<?xml version="1.0" encoding="UTF-8"?>\n<Package xmlns="{NS}">\n{types}    <version>{API}</version>\n</Package>\n')
print(sum(len(v) for v in MANIFEST.values()), 'components:', ', '.join(f'{k} {len(v)}' for k, v in sorted(MANIFEST.items())))

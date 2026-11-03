#!/usr/bin/env python3
"""Fuel Distribution demo type generator (RPDemo).
Writes demo-types/fuel-distribution: metadata, manifest, demo.json, data CSVs, README and demo script.
Run from any folder; output goes to ./out."""
import os, csv, json, shutil
from xml.sax.saxutils import escape as esc

OUT = os.path.abspath('out')
D = 'demo-types/fuel-distribution'
P = f'{OUT}/{D}/main/default'
API = '68.0'
NS = 'http://soap.sforce.com/2006/04/metadata'
RT = 'Fuel_Distribution_RPDemo'
TANK, DEL = 'Tank_Site_RPDemo__c', 'Fuel_Delivery_RPDemo__c'
MANIFEST = {}
def add(t, m): MANIFEST.setdefault(t, []).append(m)
def write(path, text):
    full = f'{OUT}/{path}' if not path.startswith('/') else path
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8', newline='\n').write(text)
def wrap(tag, body): return f'<?xml version="1.0" encoding="UTF-8"?>\n<{tag} xmlns="{NS}">\n{body}\n</{tag}>\n'
def enc(v): return v.replace('/', '%2F')   # metadata API encodes "/" in picklist value names
def x(tag, val, ind=4): return f'{" "*ind}<{tag}>{esc(str(val))}</{tag}>'

# ======================= picklists =======================
SEGMENTS = ['Construction', 'Agriculture', 'Fleet', 'Commercial and Industrial']
TERMS = ['COD', 'Net 15', 'Net 30', 'Net 45']
ROLES = ['Fuel Buyer', 'Fleet Manager', 'Site Supervisor', 'Accounts Payable']
LINES = ['Diesel', 'Gasoline', 'DEF', 'Lubricants']
PRODUCTS = ['Diesel', 'Gasoline', 'DEF']
STATUS = ['Scheduled', 'Delivered', 'Missed']
STAGES = ['Identified', 'Qualification', 'Discovery', 'Proposal/Quote', 'Negotiation', 'Closed Won', 'Closed Lost']   # the SDO's own stages

# ======================= fields =======================
FIELDS = {}   # obj -> list of (api, kind) for permissions
def field(obj, api, label, ftype, **k):
    e = {'fullName': api, 'label': label}
    if ftype == 'Formula':
        e['formula'] = k['formula']; e['type'] = k['returns']
        if k['returns'] in ('Number', 'Currency', 'Percent'):
            e['precision'] = k.get('precision', 18); e['scale'] = k.get('scale', 0)
        e['formulaTreatBlanksAs'] = 'BlankAsZero'
    else:
        e['type'] = ftype; e['required'] = 'false'
        if ftype == 'Text': e['length'] = k.get('length', 255)
        if ftype in ('Number', 'Currency', 'Percent'): e['precision'] = k['precision']; e['scale'] = k['scale']
        if ftype == 'Lookup':
            e['deleteConstraint'] = 'SetNull'; e['referenceTo'] = k['to']
            e['relationshipLabel'] = k['rlabel']; e['relationshipName'] = k['rname']
        if k.get('external'): e['externalId'] = 'true'; e['unique'] = 'true'; e['caseSensitive'] = 'false'
        if ftype == 'MultiselectPicklist': e['visibleLines'] = 4
    if 'help' in k: e['inlineHelpText'] = k['help']
    lines = [x(t, e[t]) for t in sorted(e)]
    if 'values' in k:
        vals = ''.join(f'\n            <value>\n                <fullName>{esc(enc(v))}</fullName>\n                <default>false</default>\n                <label>{esc(v)}</label>\n            </value>' for v in k['values'])
        lines.append(f'    <valueSet>\n        <restricted>true</restricted>\n        <valueSetDefinition>\n            <sorted>false</sorted>{vals}\n        </valueSetDefinition>\n    </valueSet>')
    write(f'{P}/objects/{obj}/fields/{api}.field-meta.xml', wrap('CustomField', '\n'.join(lines)))
    add('CustomField', f'{obj}.{api}')
    FIELDS.setdefault(obj, []).append((api, 'formula' if ftype == 'Formula' else 'edit'))

# Account / Contact / Opportunity
field('Account', 'Segment_RPDemo__c', 'Segment', 'Picklist', values=SEGMENTS)
field('Account', 'Est_Annual_Gallons_RPDemo__c', 'Est. Annual Gallons', 'Number', precision=12, scale=0)
field('Account', 'Payment_Terms_RPDemo__c', 'Payment Terms', 'Picklist', values=TERMS)
field('Contact', 'Fuel_Role_RPDemo__c', 'Role', 'Picklist', values=ROLES)
field('Opportunity', 'Product_Lines_RPDemo__c', 'Product Lines', 'MultiselectPicklist', values=LINES)
field('Opportunity', 'Est_Annual_Gallons_RPDemo__c', 'Est. Annual Gallons', 'Number', precision=12, scale=0)
field('Opportunity', 'Contract_Term_Months_RPDemo__c', 'Contract Term (Months)', 'Number', precision=3, scale=0)
field('Opportunity', 'Incumbent_Supplier_RPDemo__c', 'Incumbent Supplier', 'Text', length=120)

# ======================= custom objects =======================
def cobj(api, label, plural, name_label, desc, compact, autonum=None):
    nf = (f'    <nameField>\n        <displayFormat>{autonum}</displayFormat>\n        <label>{name_label}</label>\n        <type>AutoNumber</type>\n    </nameField>'
          if autonum else f'    <nameField>\n        <label>{name_label}</label>\n        <type>Text</type>\n    </nameField>')
    body = '\n'.join([x('allowInChatterGroups', 'false'), x('compactLayoutAssignment', compact), x('deploymentStatus', 'Deployed'),
        x('description', desc), x('enableActivities', 'true'), x('enableBulkApi', 'true'), x('enableFeeds', 'false'),
        x('enableHistory', 'false'), x('enableLicensing', 'false'), x('enableReports', 'true'), x('enableSearch', 'true'),
        x('enableSharing', 'true'), x('enableStreamingApi', 'true'), x('label', label), nf, x('pluralLabel', plural),
        x('sharingModel', 'ReadWrite'), x('visibility', 'Public')])
    write(f'{P}/objects/{api}/{api}.object-meta.xml', wrap('CustomObject', body))
    add('CustomObject', api)

cobj(TANK, 'Tank Site', 'Tank Sites', 'Tank Site Name', 'Customer tank locations the distributor keeps filled (RPDemo).', 'Fuel_Tank_Site_RPDemo')
cobj(DEL, 'Fuel Delivery', 'Fuel Deliveries', 'Delivery Number', 'Fuel deliveries to customer tank sites (RPDemo).', 'Fuel_Delivery_RPDemo', autonum='FD-{0000}')

for o in (TANK, DEL):
    field(o, 'RPDemo_Key__c', 'RPDemo Key', 'Text', length=100, external=True)
field(TANK, 'Account_RPDemo__c', 'Account', 'Lookup', to='Account', rlabel='Tank Sites', rname='Tank_Sites_RPDemo')
field(TANK, 'Product_RPDemo__c', 'Product', 'Picklist', values=PRODUCTS)
field(TANK, 'Capacity_Gal_RPDemo__c', 'Capacity (gal)', 'Number', precision=9, scale=0)
field(TANK, 'Current_Level_RPDemo__c', 'Current Level %', 'Percent', precision=5, scale=0)
field(TANK, 'Reorder_Point_RPDemo__c', 'Reorder Point %', 'Percent', precision=5, scale=0)
field(TANK, 'Needs_Delivery_RPDemo__c', 'Needs Delivery', 'Formula', returns='Checkbox',
      formula='Current_Level_RPDemo__c < Reorder_Point_RPDemo__c', help='Checked when the current level is below the reorder point.')
field(TANK, 'Gallons_to_Fill_RPDemo__c', 'Gallons to Fill', 'Formula', returns='Number',
      formula='Capacity_Gal_RPDemo__c * (1 - Current_Level_RPDemo__c)', help='Capacity minus what is in the tank now.')
field(TANK, 'Site_Street_RPDemo__c', 'Street', 'Text', length=255)
field(TANK, 'Site_City_RPDemo__c', 'City', 'Text', length=80)
field(TANK, 'Site_State_RPDemo__c', 'State', 'Text', length=20)

field(DEL, 'Tank_Site_RPDemo__c', 'Tank Site', 'Lookup', to=TANK, rlabel='Fuel Deliveries', rname='Fuel_Deliveries_RPDemo')
field(DEL, 'Account_RPDemo__c', 'Account', 'Lookup', to='Account', rlabel='Fuel Deliveries', rname='Fuel_Deliveries_RPDemo')
field(DEL, 'Status_RPDemo__c', 'Status', 'Picklist', values=STATUS)
field(DEL, 'Delivery_Date_RPDemo__c', 'Delivery Date', 'Date')
field(DEL, 'Gallons_RPDemo__c', 'Gallons', 'Number', precision=9, scale=0)
field(DEL, 'Price_per_Gallon_RPDemo__c', 'Price per Gallon', 'Currency', precision=8, scale=2)
field(DEL, 'Total_RPDemo__c', 'Total', 'Formula', returns='Currency', precision=16, scale=2,
      formula='Gallons_RPDemo__c * Price_per_Gallon_RPDemo__c')

for o, lab in ((TANK, 'Tank Sites'), (DEL, 'Fuel Deliveries')):
    write(f'{P}/tabs/{o}.tab-meta.xml', wrap('CustomTab', x('customObject', 'true') + '\n' + x('motif', 'Custom13: Box' if o == TANK else 'Custom98: Truck')))
    add('CustomTab', o)

# Layouts for the custom objects (same name as Salesforce's auto-created default, so they're the assigned layout)
def layout(obj, label, sections):
    secs = []
    for title, c1, c2 in sections:
        cols = ''
        for col in (c1, c2):
            items = ''.join(f'\n            <layoutItems>\n                <behavior>{b}</behavior>\n                <field>{f}</field>\n            </layoutItems>' for f, b in col)
            cols += f'\n        <layoutColumns>{items}\n        </layoutColumns>'
        secs.append(f'    <layoutSections>\n        <customLabel>true</customLabel>\n        <detailHeading>true</detailHeading>\n        <editHeading>true</editHeading>\n        <label>{esc(title)}</label>{cols}\n        <style>TwoColumnsTopToBottom</style>\n    </layoutSections>')
    body = '\n'.join(secs) + '\n' + '\n'.join([x('showEmailCheckbox', 'false'), x('showHighlightsPanel', 'false'), x('showInteractionLogPanel', 'false'),
                                               x('showRunAssignmentRulesCheckbox', 'false'), x('showSubmitAndAttachButton', 'false')])
    write(f'{P}/layouts/{obj}-{label} Layout.layout-meta.xml', wrap('Layout', body))
    add('Layout', f'{obj}-{label} Layout')
E, R, Q = 'Edit', 'Readonly', 'Required'
layout(TANK, 'Tank Site', [
    ('Tank', [('Name', Q), ('Account_RPDemo__c', E), ('Product_RPDemo__c', E), ('Capacity_Gal_RPDemo__c', E)],
             [('Current_Level_RPDemo__c', E), ('Reorder_Point_RPDemo__c', E), ('Needs_Delivery_RPDemo__c', R), ('Gallons_to_Fill_RPDemo__c', R)]),
    ('Site Address', [('Site_Street_RPDemo__c', E), ('Site_City_RPDemo__c', E)], [('Site_State_RPDemo__c', E), ('OwnerId', E)])])
layout(DEL, 'Fuel Delivery', [
    ('Delivery', [('Name', R), ('Tank_Site_RPDemo__c', E), ('Account_RPDemo__c', E)], [('Status_RPDemo__c', E), ('Delivery_Date_RPDemo__c', E), ('OwnerId', E)]),
    ('Billing', [('Gallons_RPDemo__c', E), ('Price_per_Gallon_RPDemo__c', E)], [('Total_RPDemo__c', R)])])

# ======================= compact layouts, record types, sales process =======================
def compact(obj, name, label, fields):
    write(f'{P}/objects/{obj}/compactLayouts/{name}.compactLayout-meta.xml',
          wrap('CompactLayout', x('fullName', name) + '\n' + '\n'.join(x('fields', f) for f in fields) + '\n' + x('label', label)))
    add('CompactLayout', f'{obj}.{name}')
compact('Account', 'Fuel_Account_RPDemo', 'Fuel Account (RPDemo)', ['Name', 'Segment_RPDemo__c', 'Est_Annual_Gallons_RPDemo__c', 'Payment_Terms_RPDemo__c', 'OwnerId'])
compact('Contact', 'Fuel_Contact_RPDemo', 'Fuel Contact (RPDemo)', ['Name', 'Fuel_Role_RPDemo__c', 'AccountId', 'Phone', 'Email'])
compact('Opportunity', 'Fuel_Opportunity_RPDemo', 'Fuel Opportunity (RPDemo)', ['Name', 'Amount', 'CloseDate', 'Est_Annual_Gallons_RPDemo__c', 'StageName'])
compact(TANK, 'Fuel_Tank_Site_RPDemo', 'Tank Site (RPDemo)', ['Name', 'Product_RPDemo__c', 'Current_Level_RPDemo__c', 'Gallons_to_Fill_RPDemo__c', 'Needs_Delivery_RPDemo__c'])
compact(DEL, 'Fuel_Delivery_RPDemo', 'Fuel Delivery (RPDemo)', ['Name', 'Status_RPDemo__c', 'Delivery_Date_RPDemo__c', 'Gallons_RPDemo__c', 'Total_RPDemo__c'])

def bp(obj, name, values, desc):
    vals = ''.join(f'\n    <values>\n        <fullName>{esc(enc(v))}</fullName>\n        <default>false</default>\n    </values>' for i, v in enumerate(values))
    write(f'{P}/objects/{obj}/businessProcesses/{name}.businessProcess-meta.xml',
          wrap('BusinessProcess', f'{x("fullName", name)}\n{x("description", desc)}\n{x("isActive", "true")}{vals}'))
    add('BusinessProcess', f'{obj}.{name}')
bp('Opportunity', RT, STAGES, 'Fuel supply agreements, using the SDO\'s standard stages.')

def rectype(obj, label, desc, comp, process=None, picks=None):
    b = [x('fullName', RT), x('active', 'true')]
    if process: b.append(x('businessProcess', process))
    b += [x('compactLayoutAssignment', comp), x('description', desc), x('label', label)]
    for pk, vals in (picks or {}).items():
        v = ''.join(f'\n        <values>\n            <fullName>{esc(enc(s))}</fullName>\n            <default>false</default>\n        </values>' for s in vals)
        b.append(f'    <picklistValues>\n        <picklist>{pk}</picklist>{v}\n    </picklistValues>')
    write(f'{P}/objects/{obj}/recordTypes/{RT}.recordType-meta.xml', wrap('RecordType', '\n'.join(b)))
    add('RecordType', f'{obj}.{RT}')
rectype('Account', 'Fuel Customer', 'Fuel distribution customers (RPDemo).', 'Fuel_Account_RPDemo',
        picks={'Segment_RPDemo__c': SEGMENTS, 'Payment_Terms_RPDemo__c': TERMS})
rectype('Contact', 'Fuel Contact', 'People at fuel distribution customers (RPDemo).', 'Fuel_Contact_RPDemo',
        picks={'Fuel_Role_RPDemo__c': ROLES})
rectype('Opportunity', 'Fuel Supply', 'Fuel supply agreements (RPDemo).', 'Fuel_Opportunity_RPDemo', process=RT,
        picks={'Product_Lines_RPDemo__c': LINES})

# ======================= list views =======================
def lv(obj, name, label, cols, filters):
    f = ''.join(f'\n    <filters>\n        <field>{a}</field>\n        <operation>{op}</operation>\n        <value>{esc(v)}</value>\n    </filters>' for a, op, v in filters)
    body = x('fullName', name) + '\n' + '\n'.join(x('columns', c) for c in cols) + '\n' + x('filterScope', 'Everything') + f + '\n' + x('label', label)
    write(f'{P}/objects/{obj}/listViews/{name}.listView-meta.xml', wrap('ListView', body))
    add('ListView', f'{obj}.{name}')
ACOLS = ['ACCOUNT.NAME', 'Segment_RPDemo__c', 'Est_Annual_Gallons_RPDemo__c', 'Payment_Terms_RPDemo__c', 'ACCOUNT.ADDRESS1_CITY', 'CORE.USERS.ALIAS']
lv('Account', 'Fuel_Customers_RPDemo', 'Fuel Customers', ACOLS, [('ACCOUNT.RECORDTYPE', 'equals', f'Account.{RT}')])
lv('Account', 'Fuel_Construction_Customers_RPDemo', 'Fuel Construction Customers', ACOLS,
   [('ACCOUNT.RECORDTYPE', 'equals', f'Account.{RT}'), ('Segment_RPDemo__c', 'equals', 'Construction')])
lv('Contact', 'Fuel_Contacts_RPDemo', 'Fuel Contacts', ['FULL_NAME', 'ACCOUNT.NAME', 'Fuel_Role_RPDemo__c', 'CONTACT.TITLE', 'CONTACT.PHONE1', 'CONTACT.EMAIL'],
   [('CONTACT.RECORDTYPE', 'equals', f'Contact.{RT}')])
lv('Opportunity', 'Fuel_Open_Supply_Deals_RPDemo', 'Open Supply Deals',
   ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT', 'OPPORTUNITY.CLOSE_DATE', 'Product_Lines_RPDemo__c', 'Est_Annual_Gallons_RPDemo__c'],
   [('OPPORTUNITY.RECORDTYPE', 'equals', f'Opportunity.{RT}'), ('OPPORTUNITY.CLOSED', 'equals', '0')])
TCOLS = ['NAME', 'Account_RPDemo__c', 'Product_RPDemo__c', 'Current_Level_RPDemo__c', 'Reorder_Point_RPDemo__c', 'Gallons_to_Fill_RPDemo__c', 'Needs_Delivery_RPDemo__c', 'Site_City_RPDemo__c']
lv(TANK, 'Fuel_All_Tank_Sites_RPDemo', 'All Tank Sites', TCOLS, [])
lv(TANK, 'Fuel_Needs_Delivery_RPDemo', 'Needs Delivery', TCOLS, [('Needs_Delivery_RPDemo__c', 'equals', '1')])
DCOLS = ['NAME', 'Account_RPDemo__c', 'Tank_Site_RPDemo__c', 'Status_RPDemo__c', 'Delivery_Date_RPDemo__c', 'Gallons_RPDemo__c', 'Total_RPDemo__c']
lv(DEL, 'Fuel_All_Deliveries_RPDemo', 'All Fuel Deliveries', DCOLS, [])
lv(DEL, 'Fuel_Scheduled_Deliveries_RPDemo', 'Scheduled Deliveries', DCOLS, [('Status_RPDemo__c', 'equals', 'Scheduled')])
lv(DEL, 'Fuel_Missed_Deliveries_RPDemo', 'Missed Deliveries', DCOLS, [('Status_RPDemo__c', 'equals', 'Missed')])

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

def drl(pg, parent, rel, label, fields, sort=None):
    return pg.comp('lst:dynamicRelatedList', [Page.prop('adminFilters'), Page.prop('maxRecordsToDisplay', '10'),
        Page.prop('parentFieldApiName', f'{parent}.Id'), Page.prop('relatedListApiName', rel),
        Page.prop('relatedListDisplayType', 'ADVGRID'),
        Page.prop('relatedListFieldAliases', vlist=fields), Page.prop('relatedListLabel', label),
        Page.prop('showActionBar', 'true'), Page.prop('sortFieldAlias', sort or '__DEFAULT__'), Page.prop('sortFieldOrder', 'Default')])

def record_page(name, label, sobject, sections, related, banner=None):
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
    pg.save(name, label, sobject, 'flexipage:recordHomeTemplateDesktop', 'RecordPage', f'Fuel Distribution {sobject} page: details left, activity right (RPDemo).')

N, RO = 'none', 'readonly'
record_page('Fuel_Account_RPDemo', 'Fuel Account (RPDemo)', 'Account',
    [('Customer', [('Name', N), ('Type', N)], [('Phone', N), ('BillingAddress', N)]),
     ('Fuel Profile', [('Segment_RPDemo__c', N), ('Est_Annual_Gallons_RPDemo__c', N)], [('Payment_Terms_RPDemo__c', N), ('OwnerId', N)])],
    lambda pg: [drl(pg, 'Account', 'Tank_Sites_RPDemo__r', 'Tank Sites', ['NAME', 'Product_RPDemo__c', 'Current_Level_RPDemo__c', 'Needs_Delivery_RPDemo__c']),
                drl(pg, 'Account', 'Fuel_Deliveries_RPDemo__r', 'Fuel Deliveries', ['NAME', 'Status_RPDemo__c', 'Delivery_Date_RPDemo__c', 'Gallons_RPDemo__c']),
                pg.comp('force:relatedListContainer', [Page.prop('relatedListComponentOverride', 'NONE')])])
record_page('Fuel_Contact_RPDemo', 'Fuel Contact (RPDemo)', 'Contact',
    [('Contact', [('Name', N), ('Title', N)], [('AccountId', N), ('MobilePhone', N), ('Phone', N), ('Email', N)]),
     ('Fuel Role', [('Fuel_Role_RPDemo__c', N)], [])],
    lambda pg: [pg.comp('force:relatedListContainer', [Page.prop('relatedListComponentOverride', 'NONE')])])
record_page('Fuel_Opportunity_RPDemo', 'Fuel Opportunity (RPDemo)', 'Opportunity',
    [('Deal', [('Name', N), ('AccountId', N), ('StageName', N)], [('Amount', N), ('CloseDate', N), ('OwnerId', N)]),
     ('Supply Agreement', [('Product_Lines_RPDemo__c', N), ('Est_Annual_Gallons_RPDemo__c', N)], [('Contract_Term_Months_RPDemo__c', N), ('Incumbent_Supplier_RPDemo__c', N)])],
    lambda pg: [pg.comp('force:relatedListContainer', [Page.prop('relatedListComponentOverride', 'NONE')])])
record_page('Fuel_Tank_Site_RPDemo', 'Tank Site (RPDemo)', TANK,
    [('Tank', [('Name', N), ('Account_RPDemo__c', N)], [('Product_RPDemo__c', N), ('Capacity_Gal_RPDemo__c', N)]),
     ('Level', [('Current_Level_RPDemo__c', N), ('Reorder_Point_RPDemo__c', N)], [('Needs_Delivery_RPDemo__c', RO), ('Gallons_to_Fill_RPDemo__c', RO)]),
     ('Site Address', [('Site_Street_RPDemo__c', N), ('Site_City_RPDemo__c', N)], [('Site_State_RPDemo__c', N), ('OwnerId', N)])],
    lambda pg: [drl(pg, TANK, 'Fuel_Deliveries_RPDemo__r', 'Fuel Deliveries', ['NAME', 'Status_RPDemo__c', 'Delivery_Date_RPDemo__c', 'Gallons_RPDemo__c', 'Total_RPDemo__c'])],
    banner=('<p><b>Needs delivery:</b> this tank is below its reorder point.</p>', ('{!Record.Needs_Delivery_RPDemo__c}', 'EQUAL', 'true')))
record_page('Fuel_Delivery_RPDemo', 'Fuel Delivery (RPDemo)', DEL,
    [('Delivery', [('Name', RO), ('Tank_Site_RPDemo__c', N), ('Account_RPDemo__c', N)], [('Status_RPDemo__c', N), ('Delivery_Date_RPDemo__c', N), ('OwnerId', N)]),
     ('Billing', [('Gallons_RPDemo__c', N), ('Price_per_Gallon_RPDemo__c', N)], [('Total_RPDemo__c', RO)])],
    None)

# Home page with the dashboard
h = Page()
h.region('top', [h.comp('desktopDashboards:embeddedDashboard', [Page.prop('dashboardName', 'Fuel_Distribution_Overview_RPDemo'), Page.prop('hideOnError', 'true')])])
h.region('bottomLeft', []); h.region('bottomRight', [])
h.region('sidebar', [h.comp('runtime_sales_activities:todayTaskContainer'), h.comp('home:eventContainer')])
h.save('Fuel_Home_RPDemo', 'Fuel Distribution Home (RPDemo)', None, 'home:desktopTemplate', 'HomePage', 'Fuel Distribution Home: overview dashboard, tasks and events (RPDemo).')

# ======================= app =======================
def ao(content, obj):
    return f'    <actionOverrides>\n        <actionName>{"Tab" if obj == "standard-home" else "View"}</actionName>\n        <content>{content}</content>\n        <formFactor>Large</formFactor>\n        <skipRecordTypeSelect>false</skipRecordTypeSelect>\n        <type>Flexipage</type>\n        <pageOrSobjectType>{obj}</pageOrSobjectType>\n    </actionOverrides>'
def pao(content, obj):
    return f'    <profileActionOverrides>\n        <actionName>View</actionName>\n        <content>{content}</content>\n        <formFactor>Large</formFactor>\n        <pageOrSobjectType>{obj}</pageOrSobjectType>\n        <recordType>{obj}.{RT}</recordType>\n        <type>Flexipage</type>\n        <profile>Admin</profile>\n    </profileActionOverrides>'
PAGES = {'Account': 'Fuel_Account_RPDemo', 'Contact': 'Fuel_Contact_RPDemo', 'Opportunity': 'Fuel_Opportunity_RPDemo', TANK: 'Fuel_Tank_Site_RPDemo', DEL: 'Fuel_Delivery_RPDemo'}
app = '\n'.join([ao('Fuel_Home_RPDemo', 'standard-home')] + [ao(c, o) for o, c in PAGES.items()]) + '\n' + '\n'.join([
    '    <brand>\n        <headerColor>#0B5394</headerColor>\n        <shouldOverrideOrgTheme>false</shouldOverrideOrgTheme>\n    </brand>',
    x('description', 'RedPoint demo: fuel and lubricant distribution. Inspired by Walthall Oil discovery (fuel and lubricant distributor).'),
    x('formFactors', 'Small'), x('formFactors', 'Large'),
    x('isNavAutoTempTabsDisabled', 'false'), x('isNavPersonalizationDisabled', 'false'), x('isNavTabPersistenceDisabled', 'false'),
    x('label', 'RedPoint Fuel Distribution'), x('navType', 'Standard')]) + '\n' + '\n'.join(pao(PAGES[o], o) for o in ('Account', 'Contact', 'Opportunity')) + '\n' + '\n'.join(
    [x('setupExperience', 'all')] + [x('tabs', t) for t in ['standard-home', 'standard-Account', 'standard-Contact', 'standard-Opportunity', TANK, DEL, 'standard-report', 'standard-Dashboard']] + [x('uiType', 'Lightning')])
write(f'{P}/applications/Fuel_Distribution_RPDemo.app-meta.xml', wrap('CustomApplication', app))
add('CustomApplication', 'Fuel_Distribution_RPDemo')

# ======================= permission set =======================
fp = []
for obj in sorted(FIELDS):
    for api, kind in sorted(FIELDS[obj]):
        fp.append(f'    <fieldPermissions>\n        <editable>{"false" if kind == "formula" else "true"}</editable>\n        <field>{obj}.{api}</field>\n        <readable>true</readable>\n    </fieldPermissions>')
op = ''.join(f'\n    <objectPermissions>\n        <allowCreate>true</allowCreate>\n        <allowDelete>true</allowDelete>\n        <allowEdit>true</allowEdit>\n        <allowRead>true</allowRead>\n        <modifyAllRecords>false</modifyAllRecords>\n        <object>{o}</object>\n        <viewAllRecords>false</viewAllRecords>\n    </objectPermissions>'
             for o in ['Account', 'Contact', DEL, 'Opportunity', TANK])
rtv = ''.join(f'\n    <recordTypeVisibilities>\n        <recordType>{o}.{RT}</recordType>\n        <visible>true</visible>\n    </recordTypeVisibilities>' for o in ['Account', 'Contact', 'Opportunity'])
tabs = ''.join(f'\n    <tabSettings>\n        <tab>{o}</tab>\n        <visibility>Visible</visibility>\n    </tabSettings>' for o in [DEL, TANK])
ps = '    <applicationVisibilities>\n        <application>Fuel_Distribution_RPDemo</application>\n        <visible>true</visible>\n    </applicationVisibilities>\n' + \
     x('description', 'Access to the Fuel Distribution demo: app, objects, fields and record types (RPDemo).') + '\n' + '\n'.join(fp) + '\n' + \
     x('hasActivationRequired', 'false') + '\n' + x('label', 'Fuel Distribution Access (RPDemo)') + op + rtv + tabs
write(f'{P}/permissionsets/Fuel_Distribution_Access_RPDemo.permissionset-meta.xml', wrap('PermissionSet', ps))
add('PermissionSet', 'Fuel_Distribution_Access_RPDemo')

# ======================= report types, reports, dashboard =======================
def crt(name, base, label, cols):
    c = ''.join(f'\n        <columns>\n            <checkedByDefault>true</checkedByDefault>\n            <field>{f}</field>\n            <table>{base}</table>\n        </columns>' for f in cols)
    body = '\n'.join([x('baseObject', base), x('category', 'other'), x('deployed', 'true'), x('description', f'{label} for the Fuel Distribution demo (RPDemo).'), x('label', label)]) + \
           f'\n    <sections>{c}\n        <masterLabel>{esc(label)}</masterLabel>\n    </sections>'
    write(f'{P}/reportTypes/{name}.reportType-meta.xml', wrap('ReportType', body))
    add('ReportType', name)
crt('Fuel_Tank_Sites_RPDemo', TANK, 'Fuel Tank Sites', ['Name', 'Account_RPDemo__c', 'Product_RPDemo__c', 'Capacity_Gal_RPDemo__c', 'Current_Level_RPDemo__c',
    'Reorder_Point_RPDemo__c', 'Needs_Delivery_RPDemo__c', 'Gallons_to_Fill_RPDemo__c', 'Site_City_RPDemo__c', 'CreatedDate'])
crt('Fuel_Deliveries_RPDemo', DEL, 'Fuel Deliveries', ['Name', 'Account_RPDemo__c', 'Tank_Site_RPDemo__c', 'Status_RPDemo__c', 'Delivery_Date_RPDemo__c',
    'Gallons_RPDemo__c', 'Price_per_Gallon_RPDemo__c', 'Total_RPDemo__c'])

RF, DF = 'Fuel_Distribution_Reports_RPDemo', 'Fuel_Distribution_Dashboards_RPDemo'
write(f'{P}/reports/{RF}.reportFolder-meta.xml', wrap('ReportFolder', x('accessType', 'Public') + '\n' + x('name', 'Fuel Distribution Reports') + '\n' + x('publicFolderAccess', 'ReadWrite')))
add('Report', RF)
write(f'{P}/dashboards/{DF}.dashboardFolder-meta.xml', wrap('DashboardFolder', x('accessType', 'Public') + '\n' + x('name', 'Fuel Distribution Dashboards') + '\n' + x('publicFolderAccess', 'ReadWrite')))
add('Dashboard', DF)

def report(name, label, rtype, cols, group, filters, tf, desc):
    c = ''.join((f'\n    <columns>\n        <aggregateTypes>{a}</aggregateTypes>\n        <field>{f}</field>\n    </columns>' if a else f'\n    <columns>\n        <field>{f}</field>\n    </columns>') for f, a in cols)
    fl = ''
    if filters:
        items = ''.join(f'\n        <criteriaItems>\n            <column>{col}</column>\n            <isUnlocked>true</isUnlocked>\n            <operator>{op}</operator>\n            <value>{esc(v)}</value>\n        </criteriaItems>' for col, op, v in filters)
        fl = f'\n    <filter>{items}\n    </filter>'
    body = c.lstrip('\n') + '\n' + x('description', desc) + fl + '\n' + x('format', 'Summary') + \
        f'\n    <groupingsDown>\n        <dateGranularity>Day</dateGranularity>\n        <field>{group}</field>\n        <sortOrder>Asc</sortOrder>\n    </groupingsDown>\n' + \
        '\n'.join([x('name', label), x('reportType', rtype), x('scope', 'organization'), x('showDetails', 'true'), x('showGrandTotal', 'true'), x('showSubTotals', 'true')]) + \
        f'\n    <timeFrameFilter>\n        <dateColumn>{tf}</dateColumn>\n        <interval>INTERVAL_CUSTOM</interval>\n    </timeFrameFilter>'
    write(f'{P}/reports/{RF}/{name}.report-meta.xml', wrap('Report', body))
    add('Report', f'{RF}/{name}')
T, Dl = f'{TANK}$', f'{DEL}$'
report('Fuel_Gallons_by_Customer_RPDemo', 'Gallons Delivered by Customer', 'Fuel_Deliveries_RPDemo__c',
       [(Dl + 'Name', None), (Dl + 'Tank_Site_RPDemo__c', None), (Dl + 'Delivery_Date_RPDemo__c', None), (Dl + 'Gallons_RPDemo__c', 'Sum'), (Dl + 'Total_RPDemo__c', 'Sum')],
       Dl + 'Account_RPDemo__c', [(Dl + 'Status_RPDemo__c', 'equals', 'Delivered')], Dl + 'Delivery_Date_RPDemo__c', 'Delivered gallons and revenue by customer.')
report('Fuel_Tanks_Below_Reorder_RPDemo', 'Tanks Below Reorder Point', 'Fuel_Tank_Sites_RPDemo__c',
       [(T + 'Name', None), (T + 'Account_RPDemo__c', None), (T + 'Current_Level_RPDemo__c', None), (T + 'Reorder_Point_RPDemo__c', None), (T + 'Gallons_to_Fill_RPDemo__c', 'Sum')],
       T + 'Product_RPDemo__c', [(T + 'Needs_Delivery_RPDemo__c', 'equals', '1')], T + 'CreatedDate', 'Tank sites below their reorder point, by product.')
report('Fuel_Deals_by_Stage_RPDemo', 'Fuel Deals by Stage', 'Opportunity',
       [('OPPORTUNITY_NAME', None), ('ACCOUNT_NAME', None), ('Opportunity.Product_Lines_RPDemo__c', None), ('CLOSE_DATE', None), ('AMOUNT', 'Sum')],
       'STAGE_NAME', [('Opportunity.Est_Annual_Gallons_RPDemo__c', 'greaterThan', '0')], 'CLOSE_DATE', 'Fuel supply deals by stage.')
report('Fuel_Deliveries_by_Status_RPDemo', 'Deliveries by Status', 'Fuel_Deliveries_RPDemo__c',
       [(Dl + 'Name', None), (Dl + 'Account_RPDemo__c', None), (Dl + 'Delivery_Date_RPDemo__c', None), (Dl + 'Gallons_RPDemo__c', 'Sum')],
       Dl + 'Status_RPDemo__c', [], Dl + 'Delivery_Date_RPDemo__c', 'Scheduled, delivered and missed deliveries.')
report('Fuel_Customers_by_Segment_RPDemo', 'Fuel Customers by Segment', 'AccountList',
       [('ACCOUNT.NAME', None), ('Account.Payment_Terms_RPDemo__c', None), ('Account.Est_Annual_Gallons_RPDemo__c', 'Sum')],
       'Account.Segment_RPDemo__c', [('Account.Est_Annual_Gallons_RPDemo__c', 'greaterThan', '0')], 'CREATED_DATE', 'Fuel customers by segment with annual gallons.')

def dcomp(col, row, span, ctype, header, rep, group, summary, agg=None):
    cs = f'\n            <chartSummary>' + (f'\n                <aggregate>{agg}</aggregate>' if agg else '') + f'\n                <axisBinding>y</axisBinding>\n                <column>{summary}</column>\n            </chartSummary>'
    extra = '\n                <showTotal>true</showTotal>' if ctype == 'Donut' else ''
    return f'''        <dashboardGridComponents>
            <colSpan>{span}</colSpan>
            <columnIndex>{col}</columnIndex>
            <dashboardComponent>
                <autoselectColumnsFromReport>false</autoselectColumnsFromReport>
                <chartAxisRange>Auto</chartAxisRange>{cs.replace(chr(10)+'            ', chr(10)+'                ')}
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
comps = [dcomp(0, 0, 4, 'Donut', 'Customers by segment', 'Fuel_Customers_by_Segment_RPDemo', 'Account.Segment_RPDemo__c', 'RowCount'),
         dcomp(4, 0, 4, 'Bar', 'Gallons delivered by customer', 'Fuel_Gallons_by_Customer_RPDemo', Dl + 'Account_RPDemo__c', Dl + 'Gallons_RPDemo__c', 'Sum'),
         dcomp(8, 0, 4, 'Column', 'Tanks below reorder point', 'Fuel_Tanks_Below_Reorder_RPDemo', T + 'Product_RPDemo__c', 'RowCount'),
         dcomp(0, 8, 6, 'Column', 'Deals by stage', 'Fuel_Deals_by_Stage_RPDemo', 'STAGE_NAME', 'AMOUNT', 'Sum'),
         dcomp(6, 8, 6, 'Donut', 'Deliveries by status', 'Fuel_Deliveries_by_Status_RPDemo', Dl + 'Status_RPDemo__c', 'RowCount')]
dash = '\n'.join([x('backgroundEndColor', '#FFFFFF'), x('backgroundFadeDirection', 'Diagonal'), x('backgroundStartColor', '#FFFFFF'),
                  x('chartTheme', 'light'), x('colorPalette', 'unity'), x('dashboardChartTheme', 'light'), x('dashboardColorPalette', 'unity')]) + \
    '\n    <dashboardGridLayout>\n' + '\n'.join(comps) + '\n        <numberOfColumns>12</numberOfColumns>\n        <rowHeight>36</rowHeight>\n    </dashboardGridLayout>\n' + \
    '\n'.join([x('dashboardType', 'SpecifiedUser'), x('description', 'Fuel Distribution overview (RPDemo).'), x('isGridLayout', 'true'),
               x('runningUser', 'marc@redpointcrm.com2026_10_27_12-51-12.demo'), x('textColor', '#000000'), x('title', 'Fuel Distribution Overview'),
               x('titleColor', '#000000'), x('titleSize', '12')])
write(f'{P}/dashboards/{DF}/Fuel_Distribution_Overview_RPDemo.dashboard-meta.xml', wrap('Dashboard', dash))
add('Dashboard', f'{DF}/Fuel_Distribution_Overview_RPDemo')

# ======================= manifest =======================
types = ''.join(f'    <types>\n' + ''.join(f'        <members>{esc(m)}</members>\n' for m in sorted(set(v))) + f'        <name>{t}</name>\n    </types>\n' for t, v in sorted(MANIFEST.items()))
write(f'{OUT}/{D}/manifest/package.xml', f'<?xml version="1.0" encoding="UTF-8"?>\n<Package xmlns="{NS}">\n{types}    <version>{API}</version>\n</Package>\n')
print(sum(len(v) for v in MANIFEST.values()), 'components:', ', '.join(f'{k} {len(v)}' for k, v in sorted(MANIFEST.items())))

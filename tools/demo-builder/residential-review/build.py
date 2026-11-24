#!/usr/bin/env python3
"""Residential Contractor review fixes (Nov 24, 2026, from Marc's walkthrough in the fresh SDO). Safe to rerun.

    python3 -I tools/demo-builder/residential-review/build.py

Edits demo-types/residential-contractor in place (it is curated, so the harvest is not rerun).

  Home      The dashboard is a symmetrical 2 x 3 grid: every component half the width and the same height.
            Row 1: Open Pipeline by Stage | Win/Loss This Year. Row 2: Customer Quoted - No Response | Quotes From
            Over 60 Days Ago. Row 3: Active Build | Service Pipeline.
  Lead      Its own page: header, path, the details and Activity. No Related tab.
  Account   Its own page (Dynamic Forms): Owner, Account Name, Description | Phone, Rating; the addresses. No Parent
            Account or System Information on the page (the org requires Parent Account on account layouts, so it stays
            in the layout's System Information, which only New and Edit show). Related: Contacts and Opportunities only.
  Contact   Its own page: Details first, then Related; Activity on the right. The layout is cut to Name, Account,
            Phone, Email | Owner, Preferred Contact Channel, Preferred Contact Time, Seasonal Resident. Related shows
            only Opportunities and Related Accounts. Every opportunity now has its homeowner as primary contact, so
            the Opportunities list has something in it.
  Quote     Modeled on the Honc quote as shown: its own Residential Quote record type; header Quote Number,
            Opportunity, Account, Grand Total; a status path (Draft ... Denied); Related first with Quote Line Items
            and Quote PDFs, then Details; Activity on the right. Details: Quote Name, Opportunity, Account | Status,
            Expiration Date; Totals: Subtotal | Grand Total.
"""
import csv, io, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
K = os.path.join(ROOT, 'demo-types', 'residential-contractor')
M = os.path.join(K, 'main', 'default')
NS = 'http://soap.sforce.com/2006/04/metadata'
RT_QUOTE = 'Residential_Quote_RPDemo'
QUOTE_LAYOUT = 'Quote-Residential Quote (RPDemo)'
PAGES = {'Account': 'Residential_Account_RPDemo', 'Lead': 'Residential_Lead_RPDemo', 'Contact': 'Residential_Contact_RPDemo', 'Quote': 'Residential_Quote_RPDemo'}

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
def xml(body, root): return '<?xml version="1.0" encoding="UTF-8"?>\n<%s xmlns="%s">\n%s</%s>\n' % (root, NS, body, root)

# ================================================================ Home: symmetrical dashboard
p = os.path.join(M, 'dashboards/Residential_Dashboards_RPDemo/Residential_Pipeline_RPDemo.dashboard-meta.xml'); t = rd(p)
GRID = {'Open Pipeline by Stage': (0, 0), 'Win/Loss This Year': (0, 6),
        'Customer Quoted - No Response': (8, 0), 'Quotes From Over 60 Days Ago': (8, 6),
        'Active Build': (16, 0), 'Service Pipeline': (16, 6)}
placed = []
def place(m):
    b = m.group(0); h = re.search(r'<header>([^<]*)</header>', b).group(1)
    row, col = GRID[h]; placed.append(h)
    b = re.sub(r'<colSpan>\d+</colSpan>', '<colSpan>6</colSpan>', b)
    b = re.sub(r'<columnIndex>\d+</columnIndex>', '<columnIndex>%d</columnIndex>' % col, b)
    b = re.sub(r'<rowIndex>\d+</rowIndex>', '<rowIndex>%d</rowIndex>' % row, b)
    return re.sub(r'<rowSpan>\d+</rowSpan>', '<rowSpan>8</rowSpan>', b)
t = re.sub(r'<dashboardGridComponents>.*?</dashboardGridComponents>', place, t, flags=re.S)
assert sorted(placed) == sorted(GRID), placed
wr(p, t)

# ================================================================ record pages
def prop(name, value): return ('                <componentInstanceProperties>\n                    <name>%s</name>\n'
                               '                    <value>%s</value>\n                </componentInstanceProperties>\n' % (name, value))
def comp(name, ident, props=''):
    return ('        <itemInstances>\n            <componentInstance>\n%s                <componentName>%s</componentName>\n'
            '                <identifier>%s</identifier>\n            </componentInstance>\n        </itemInstances>\n' % (props, name, ident))
def region(name, items, kind='Region'):
    return '    <flexiPageRegions>\n%s        <name>%s</name>\n        <type>%s</type>\n    </flexiPageRegions>\n' % (items, name, kind)
HEADER = region('header', comp('force:highlightsPanel', 'highlights', prop('collapsed', 'false') + prop('hideChatterActions', 'false') + prop('numVisibleActions', '3')))
PATH = region('subheader', comp('runtime_sales_pathassistant:pathAssistant', 'path', prop('hideUpdateButton', 'false') + prop('variant', 'linear')))
ACTIVITY = region('sidebar', comp('runtime_sales_activities:activityPanel', 'activity', prop('showLegacyActivityComposer', 'false')))
DETAILS = comp('force:detailPanel', 'details')
RELATED = comp('force:relatedListContainer', 'relatedLists', prop('relatedListComponentOverride', 'NONE'))

def page(label, sobject, main, path):
    return xml(HEADER + (PATH if path else '') + main + ACTIVITY
               + '    <masterLabel>%s</masterLabel>\n    <sobjectType>%s</sobjectType>\n    <template>\n        <name>flexipage:%s</name>\n'
                 '    </template>\n    <type>RecordPage</type>\n'
               % (label, sobject, 'recordHomeWithSubheaderTemplateDesktop' if path else 'recordHomeTemplateDesktop'), 'FlexiPage')

def field(f, behavior='none'):
    return ('        <itemInstances>\n            <fieldInstance>\n                <fieldInstanceProperties>\n                    <name>uiBehavior</name>\n'
            '                    <value>%s</value>\n                </fieldInstanceProperties>\n                <fieldItem>Record.%s</fieldItem>\n'
            '                <identifier>Record%sField</identifier>\n            </fieldInstance>\n        </itemInstances>\n' % (behavior, f, f))

def sections(*secs):
    """Dynamic Forms field sections: (label, left fields, right fields); a field is a name or (name, uiBehavior)."""
    out, items = '', ''
    for n, (label, left, right) in enumerate(secs, 1):
        for side, fields in (('L', left), ('R', right)):
            out += region('Facet-s%d%s' % (n, side), ''.join(field(*((f,) if isinstance(f, str) else f)) for f in fields), 'Facet')
        out += region('Facet-s%dcols' % n, comp('flexipage:column', 'col%dL' % n, prop('body', 'Facet-s%dL' % n))
                      + comp('flexipage:column', 'col%dR' % n, prop('body', 'Facet-s%dR' % n)), 'Facet')
        items += comp('flexipage:fieldSection', 'section%d' % n, prop('columns', 'Facet-s%dcols' % n) + prop('horizontalAlignment', 'false') + prop('label', label))
    return out, items

def tabs(*order, details=None):
    """Details and Related tabs, in the order given; the first one opens. details: field sections instead of the layout."""
    pre, det = (details if details else ('', DETAILS))
    body = {'details': ('detailTab', 'Standard.Tab.detail', det), 'related': ('relatedTab', 'Standard.Tab.relatedLists', RELATED)}
    out = pre + ''.join(region('Facet-' + k, body[k][2], 'Facet') for k in order)
    out += region('Facet-tabs', ''.join(comp('flexipage:tab', body[k][0], (prop('active', 'true') if n == 0 else '')
                                             + prop('body', 'Facet-' + k) + prop('title', body[k][1])) for n, k in enumerate(order)), 'Facet')
    return out + region('main', comp('flexipage:tabset', 'tabs', prop('tabs', 'Facet-tabs')))

# Account: Owner, Name, Description | Phone, Rating; the addresses. Parent Account stays on the layout (the org
# requires it there) but not on the page.
wr(os.path.join(M, 'flexipages/%s.flexipage-meta.xml' % PAGES['Account']),
   page('Residential Account (RPDemo)', 'Account', tabs('details', 'related', details=sections(
       ('Account Information', ['OwnerId', ('Name', 'required'), 'Description'], ['Phone', 'Rating']),
       ('Address Information', ['BillingAddress'], ['ShippingAddress']))), path=False))
wr(os.path.join(M, 'flexipages/%s.flexipage-meta.xml' % PAGES['Lead']),
   page('Residential Lead (RPDemo)', 'Lead', region('main', DETAILS), path=True))
wr(os.path.join(M, 'flexipages/%s.flexipage-meta.xml' % PAGES['Contact']),
   page('Residential Contact (RPDemo)', 'Contact', tabs('details', 'related'), path=False))
wr(os.path.join(M, 'flexipages/%s.flexipage-meta.xml' % PAGES['Quote']),
   page('Residential Quote (RPDemo)', 'Quote', tabs('related', 'details'), path=True))

# ================================================================ layouts
def item(f, behavior='Edit'):
    return '            <layoutItems>\n                <behavior>%s</behavior>\n                <field>%s</field>\n            </layoutItems>\n' % (behavior, f)
def col(*items): return '        <layoutColumns>\n%s        </layoutColumns>\n' % ''.join(items)
def section(label, *cols, custom=False):
    return ('    <layoutSections>\n        <customLabel>%s</customLabel>\n        <detailHeading>true</detailHeading>\n        <editHeading>true</editHeading>\n'
            '        <label>%s</label>\n%s        <style>TwoColumnsTopToBottom</style>\n    </layoutSections>\n' % ('true' if custom else 'false', label, ''.join(cols)))
def related(name, *fields):
    return '    <relatedLists>\n%s        <relatedList>%s</relatedList>\n    </relatedLists>\n' % (''.join('        <fields>%s</fields>\n' % f for f in fields), name)
TAIL = ('    <showEmailCheckbox>false</showEmailCheckbox>\n    <showHighlightsPanel>false</showHighlightsPanel>\n    <showInteractionLogPanel>false</showInteractionLogPanel>\n'
        '    <showRunAssignmentRulesCheckbox>false</showRunAssignmentRulesCheckbox>\n    <showSubmitAndAttachButton>false</showSubmitAndAttachButton>\n')

# Contact: the homeowner and how to reach them
wr(os.path.join(M, 'layouts/Contact-Residential Contact (RPDemo).layout-meta.xml'), xml(
    section('Contact Information',
            col(item('Name', 'Required'), item('AccountId'), item('Phone'), item('Email')),
            col(item('OwnerId'), item('Preferred_Contact_Channel_RPDemo__c'), item('Preferred_Contact_Time_RPDemo__c'), item('Seasonal_Resident_RPDemo__c')))
    + related('RelatedOpportunityList', 'OPPORTUNITY.NAME', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT', 'OPPORTUNITY.CLOSE_DATE')
    + related('RelatedContactAccountRelationList', 'ACCOUNT.NAME', 'ACCCONRELATION.IS_DIRECT', 'ACCCONRELATION.ROLES')
    + TAIL, 'Layout'))

# Quote: six fields and the totals; lines and PDFs on Related
wr(os.path.join(M, 'layouts/%s.layout-meta.xml' % QUOTE_LAYOUT), xml(
    section('Quote Information',
            col(item('Name', 'Required'), item('OpportunityId'), item('AccountId', 'Readonly')),
            col(item('Status'), item('ExpirationDate')))
    + section('Totals', col(item('Subtotal', 'Readonly')), col(item('GrandTotal', 'Readonly')), custom=True)
    + related('RelatedQuoteLineItemList', 'QUOTE_LI.PRODUCT2', 'QUOTE_LI.QUANTITY', 'QUOTE_LI.UNIT_PRICE', 'QUOTE_LI.TOTAL_PRICE')
    + related('RelatedQuoteDocumentList', 'QUOTE_DOC.NAME', 'QUOTE_DOC.GRANDTOTAL', 'CreatedBy')
    + TAIL, 'Layout'))

# Account layout (New and Edit): Description on the left; Parent Account alone in System Information (the org requires
# it on the layout; the record page leaves it out). Related: Contacts and Opportunities only.
p = os.path.join(M, 'layouts/Account-Residential Customer (RPDemo).layout-meta.xml'); t = rd(p)
t = re.sub(r'(<label>Account Information</label>\n).*?(        <style>)', lambda m: m.group(1)
           + col(item('OwnerId'), item('Name', 'Required'), item('Description')) + col(item('Phone'), item('Rating')) + m.group(2), t, count=1, flags=re.S)
t = re.sub(r'(<label>System Information</label>\n).*?(        <style>)', lambda m: m.group(1) + col(item('ParentId')) + '        <layoutColumns/>\n' + m.group(2),
           t, count=1, flags=re.S)
t = re.sub(r'[ \t]*<relatedLists>(?:(?!</relatedLists>).)*?<relatedList>([^<]*)</relatedList>\s*</relatedLists>\n',
           lambda m: m.group(0) if m.group(1) in ('RelatedContactList', 'RelatedOpportunityList') else '', t, flags=re.S)
assert t.count('<field>ParentId</field>') == 1 and t.count('<field>Description</field>') == 1
assert re.findall(r'<relatedList>([^<]*)', t) == ['RelatedContactList', 'RelatedOpportunityList'], re.findall(r'<relatedList>([^<]*)', t)
wr(p, t)

# ================================================================ compact layouts, record type, path
wr(os.path.join(M, 'objects/Quote/compactLayouts/Residential_Quote_Compact_RPDemo.compactLayout-meta.xml'), xml(
    '    <fullName>Residential_Quote_Compact_RPDemo</fullName>\n' + ''.join('    <fields>%s</fields>\n' % f for f in
    ('Name', 'QuoteNumber', 'OpportunityId', 'AccountId', 'GrandTotal')) + '    <label>Residential Quote</label>\n', 'CompactLayout'))
STATUSES = ['Draft', 'Needs Review', 'In Review', 'Approved', 'Rejected', 'Presented', 'Accepted', 'Denied']
wr(os.path.join(M, 'objects/Quote/recordTypes/%s.recordType-meta.xml' % RT_QUOTE), xml(
    '    <fullName>%s</fullName>\n    <active>true</active>\n    <compactLayoutAssignment>Residential_Quote_Compact_RPDemo</compactLayoutAssignment>\n'
    '    <description>A homeowner estimate: the job broken into line items, sent as a PDF.</description>\n'
    '    <label>Residential Quote</label>\n    <picklistValues>\n        <picklist>Status</picklist>\n%s    </picklistValues>\n'
    % (RT_QUOTE, ''.join('        <values>\n            <fullName>%s</fullName>\n            <default>%s</default>\n        </values>\n'
                         % (s, 'true' if s == 'Draft' else 'false') for s in STATUSES)), 'RecordType'))
wr(os.path.join(M, 'pathAssistants/Residential_Quote_Path_RPDemo.pathAssistant-meta.xml'), xml(
    '    <active>true</active>\n    <entityName>Quote</entityName>\n    <fieldName>Status</fieldName>\n'
    '    <masterLabel>Residential Quote (RPDemo)</masterLabel>\n    <recordTypeName>%s</recordTypeName>\n' % RT_QUOTE, 'PathAssistant'))

# ================================================================ app: the three pages (app default; a per-record-type
# override for a quote record type the profile can't see is refused, so all three are set the same way)
p = os.path.join(M, 'applications/Residential_RPDemo.app-meta.xml')
t = rd(p)
for obj, pg in PAGES.items():
    t = re.sub(r'[ \t]*<actionOverrides>(?:(?!</actionOverrides>).)*?<pageOrSobjectType>%s</pageOrSobjectType>\s*</actionOverrides>\n' % obj, '', t, flags=re.S)
    block = ''.join('    <actionOverrides>\n        <actionName>View</actionName>\n        <content>%s</content>\n        <formFactor>%s</formFactor>\n'
                    '        <skipRecordTypeSelect>false</skipRecordTypeSelect>\n        <type>Flexipage</type>\n        <pageOrSobjectType>%s</pageOrSobjectType>\n'
                    '    </actionOverrides>\n' % (pg, f, obj) for f in ('Small', 'Large'))
    i = t.index('    <brand>')
    t = t[:i] + block + t[i:]
wr(p, t)

# ================================================================ profile (layout) and permission set (record type)
p = os.path.join(M, 'profiles/Admin.profile-meta.xml'); t = rd(p)
if 'Quote.%s' % RT_QUOTE not in t:
    t = t.replace('    <recordTypeVisibilities>', '    <layoutAssignments>\n        <layout>%s</layout>\n        <recordType>Quote.%s</recordType>\n'
                  '    </layoutAssignments>\n    <recordTypeVisibilities>' % (QUOTE_LAYOUT, RT_QUOTE), 1)
wr(p, t)
p = os.path.join(M, 'permissionsets/Residential_Access_RPDemo.permissionset-meta.xml'); t = rd(p)
if 'Quote.%s' % RT_QUOTE not in t:
    t = t.replace('    <recordTypeVisibilities>\n        <recordType>Residential_Project_RPDemo__c.',
                  '    <recordTypeVisibilities>\n        <recordType>Quote.%s</recordType>\n        <visible>true</visible>\n    </recordTypeVisibilities>\n'
                  '    <recordTypeVisibilities>\n        <recordType>Residential_Project_RPDemo__c.' % RT_QUOTE, 1)
assert 'Quote.%s' % RT_QUOTE in t
wr(p, t)

# ================================================================ data: homeowner as primary contact; quotes on the record type
D = os.path.join(K, 'data')
contact_of = {}
for c in csv.DictReader(open(os.path.join(D, '02_Contact.csv'), encoding='utf-8')):
    contact_of.setdefault(c['AccountId@Account'], c['RPDemo_Key__c'])
rows = [{'OpportunityId@Opportunity': o['RPDemo_Key__c'], 'ContactId@Contact': contact_of[o['AccountId@Account']], 'Role': 'Decision Maker', 'IsPrimary': 'true'}
        for o in csv.DictReader(open(os.path.join(D, '09_Opportunity.csv'), encoding='utf-8')) if o['AccountId@Account'] in contact_of]
s = io.StringIO(); w = csv.DictWriter(s, list(rows[0]), quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writeheader(); w.writerows(rows)
wr(os.path.join(D, '09a_OpportunityContactRole.csv'), s.getvalue())

# Quotes: the Pricing Tool record (a Honc spreadsheet stand-in with no lines) goes; Coleman's estimate is named for its job;
# every quote expires 30 days out unless it has a date; the won job's quote is Accepted.
p = os.path.join(D, '10_Quote.csv'); q = list(csv.DictReader(open(p, encoding='utf-8')))
q = [r for r in q if r['Name'] != 'Master Pricing Tool']
for r in q:
    if r['RPDemo_Key__c'] == 'res-quote-0001':
        r.update({'Name': 'Coleman Residence - Estimate A', 'Description': 'Estimate for the siding and trim scope.', 'Status': 'Accepted'})
    if not r['ExpirationDate']: r['ExpirationDate'] = 'D+30'
s = io.StringIO(); w = csv.DictWriter(s, list(q[0]), quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writeheader(); w.writerows(q)
wr(p, s.getvalue())

p = os.path.join(D, 'load-plan.json'); plan = json.load(open(p))
steps = [x for x in plan['steps'] if x['object'] != 'OpportunityContactRole']
for x in steps:
    if x['object'] == 'Quote':
        x['recordType'] = RT_QUOTE; x['blankUnknownPicklists'] = ['Status']
i = next(n for n, x in enumerate(steps) if x['object'] == 'Opportunity') + 1
steps.insert(i, {'file': '09a_OpportunityContactRole.csv', 'object': 'OpportunityContactRole', 'mode': 'replace',
                 'replaceWhere': "Opportunity.RPDemo_Key__c LIKE '{prefix}%'", 'blankUnknownPicklists': ['Role']})
plan['steps'] = steps
wr(p, json.dumps(plan, indent=2) + '\n')

# ================================================================ manifest
p = os.path.join(K, 'manifest/package.xml'); t = rd(p)
def add_member(t, typ, member):
    m = re.search(r'(<types>\n)((?:\s*<members>[^<]*</members>\n)*)(\s*<name>%s</name>)' % typ, t)
    if m and '<members>%s</members>' % member in m.group(2): return t
    if m:
        mem = sorted(re.findall(r'<members>([^<]*)</members>', m.group(2)) + [member])
        return t[:m.start(2)] + ''.join('        <members>%s</members>\n' % x for x in mem) + t[m.start(3):]
    i = t.index('    <version>')
    return t[:i] + '    <types>\n        <members>%s</members>\n        <name>%s</name>\n    </types>\n' % (member, typ) + t[i:]
for typ, mem in ([('FlexiPage', pg) for pg in PAGES.values()]
                 + [('Layout', QUOTE_LAYOUT), ('RecordType', 'Quote.' + RT_QUOTE), ('CompactLayout', 'Quote.Residential_Quote_Compact_RPDemo'),
                    ('PathAssistant', 'Residential_Quote_Path_RPDemo')]):
    t = add_member(t, typ, mem)
wr(p, t)
print('Residential review: symmetrical dashboard; lead, contact and quote pages; contact and quote layouts; Parent Account moved; '
      '%d primary contacts; quotes on %s' % (len(rows), RT_QUOTE))

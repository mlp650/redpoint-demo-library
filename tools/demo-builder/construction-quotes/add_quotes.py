#!/usr/bin/env python3
"""Adds quotes to demo-types/construction (Nov 20, 2026). Safe to rerun: it rewrites only the files below.

    python3 -I tools/demo-builder/construction-quotes/add_quotes.py

Configuration
  - Construction's own Quote record type (Construction_Quote_RPDemo), with its own layout, record page and compact
    layout. They replace the kit's copies of the SDO's "RC Quote" layout, page and compact layout, so installing
    Construction no longer changes quotes for the whole org.
  - Quote access and the record type in the permission set; "Construction – Quotes" and "Construction – Bid Items"
    list views.
Data (keys start construction-, like the rest of the kit)
  - 11 bid-item products (lump-sum trade packages) in the standard price book.
  - A quote on every bid that has gone out, each priced to the opportunity's amount and broken into trade packages:
    Proposal Submitted = Presented, Awarded = Accepted, Closed Lost = Denied. Estimating bids due within 45 days
    have a Draft. Every fifth submitted or awarded bid has a Version 1 that was value-engineered down to Version 2.
    The hero (Village Hall Renovation) has none, so a quote can still be created live.
"""
import csv, io, os, re, json, shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
K = os.path.join(ROOT, 'demo-types', 'construction')
M = os.path.join(K, 'main', 'default')
NS = 'http://soap.sforce.com/2006/04/metadata'
RT = 'Construction_Quote_RPDemo'
HERO = 'construction-0144'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
def xml(body, root): return '<?xml version="1.0" encoding="UTF-8"?>\n<%s xmlns="%s">\n%s</%s>\n' % (root, NS, body, root)
def move(old, new, edit=lambda t: t):
    o, n = os.path.join(M, old), os.path.join(M, new)
    if os.path.exists(o):
        wr(n, edit(rd(o))); os.remove(o)

# ---- configuration
move('layouts/Quote-RC Quote Layout.layout-meta.xml', 'layouts/Quote-Construction Quote (RPDemo).layout-meta.xml')
move('flexipages/Quote_Record_Page.flexipage-meta.xml', 'flexipages/%s.flexipage-meta.xml' % RT,
     lambda t: re.sub(r'<masterLabel>[^<]*', '<masterLabel>Construction Quote', t))
move('objects/Quote/compactLayouts/RC_Quote_Compact_Layout.compactLayout-meta.xml', 'objects/Quote/compactLayouts/%s.compactLayout-meta.xml' % RT,
     lambda t: t.replace('<fullName>RC_Quote_Compact_Layout<', '<fullName>%s<' % RT).replace('<label>RC Quote Compact Layout<', '<label>Construction Quote<'))

STATUSES = ['Draft', 'Needs Review', 'In Review', 'Presented', 'Accepted', 'Denied']
wr(os.path.join(M, 'objects/Quote/recordTypes/%s.recordType-meta.xml' % RT), xml(
    '    <fullName>%s</fullName>\n    <active>true</active>\n    <compactLayoutAssignment>%s</compactLayoutAssignment>\n'
    '    <description>Construction bids: lump-sum trade packages priced to the opportunity.</description>\n'
    '    <label>Construction Quote</label>\n    <picklistValues>\n        <picklist>Status</picklist>\n%s    </picklistValues>\n'
    % (RT, RT, ''.join('        <values>\n            <fullName>%s</fullName>\n            <default>%s</default>\n        </values>\n'
                       % (s, 'true' if s == 'Draft' else 'false') for s in STATUSES)), 'RecordType'))

def lv(obj, name, label, cols):
    wr(os.path.join(M, 'objects/%s/listViews/%s.listView-meta.xml' % (obj, name)), xml(
        '    <fullName>%s</fullName>\n%s    <filterScope>Everything</filterScope>\n    <filters>\n        <field>RPDemo_Key__c</field>\n'
        '        <operation>startsWith</operation>\n        <value>construction-</value>\n    </filters>\n    <label>%s</label>\n'
        % (name, ''.join('    <columns>%s</columns>\n' % c for c in cols), label), 'ListView'))
lv('Quote', 'Construction_Quotes_RPDemo', 'Construction – Quotes',
   ['QUOTE.NAME', 'QUOTE.QUOTENUMBER', 'QUOTE.STATUS', 'QUOTE.SUBTOTAL', 'QUOTE.EXPIRATIONDATE'])
lv('Product2', 'Construction_Bid_Items_RPDemo', 'Construction – Bid Items',
   ['PRODUCT2.NAME', 'PRODUCT2.CUSTOMER_PRODUCT_ID', 'PRODUCT2.ACTIVE'])

# App: Construction's quote page is the app's quote page (as the kit had it)
p = os.path.join(M, 'applications/Construction_RPDemo.app-meta.xml'); t = rd(p)
t = re.sub(r'[ \t]*<actionOverrides>(?:(?!</actionOverrides>).)*?<pageOrSobjectType>Quote</pageOrSobjectType>\s*</actionOverrides>\n', '', t, flags=re.S)
t = re.sub(r'[ \t]*<profileActionOverrides>(?:(?!</profileActionOverrides>).)*?<pageOrSobjectType>Quote</pageOrSobjectType>(?:(?!</profileActionOverrides>).)*?</profileActionOverrides>\n', '', t, flags=re.S)
ao = ''.join('    <actionOverrides>\n        <actionName>View</actionName>\n        <content>%s</content>\n        <formFactor>%s</formFactor>\n'
             '        <skipRecordTypeSelect>false</skipRecordTypeSelect>\n        <type>Flexipage</type>\n        <pageOrSobjectType>Quote</pageOrSobjectType>\n'
             '    </actionOverrides>\n' % (RT, f) for f in ('Large', 'Small'))
t = t.replace('    <actionOverrides>', ao + '    <actionOverrides>', 1)
wr(p, t)

# Admin profile: the Construction quote layout for its record type (visibility comes from the permission set)
p = os.path.join(M, 'profiles/Admin.profile-meta.xml'); t = rd(p)
if 'Quote.%s' % RT not in t:
    t = t.replace('    <layoutAssignments>', '    <layoutAssignments>\n        <layout>Quote-Construction Quote %%28RPDemo%%29</layout>\n'
                  '        <recordType>Quote.%s</recordType>\n    </layoutAssignments>\n    <layoutAssignments>' % RT, 1)
wr(p, t)

# Permission set: quotes, bid items, the record type and the keys
p = os.path.join(M, 'permissionsets/Construction_Access_RPDemo.permissionset-meta.xml'); t = rd(p)
def add_before(t, tag, block):
    i = t.find('    <%s>' % tag)
    return t[:i] + block + t[i:] if i >= 0 else t.replace('</PermissionSet>', block + '</PermissionSet>')
for f in ('Quote.RPDemo_Key__c', 'QuoteLineItem.RPDemo_Key__c', 'Product2.RPDemo_Key__c', 'PricebookEntry.RPDemo_Key__c'):
    if '<field>%s</field>' % f not in t:
        t = add_before(t, 'hasActivationRequired', '    <fieldPermissions>\n        <editable>false</editable>\n        <field>%s</field>\n'
                       '        <readable>true</readable>\n    </fieldPermissions>\n' % f)
def add_object(t, obj, block):
    for m in re.finditer(r'[ \t]*<objectPermissions>.*?<object>([^<]*)</object>.*?</objectPermissions>\n', t, flags=re.S):
        if m.group(1) > obj: return t[:m.start()] + block + t[m.start():]
    return add_before(t, 'recordTypeVisibilities', block)
for obj, c, e in (('Quote', 'true', 'true'), ('Product2', 'false', 'false')):
    if '<object>%s</object>' % obj not in t:
        t = add_object(t, obj, '    <objectPermissions>\n        <allowCreate>%s</allowCreate>\n        <allowDelete>false</allowDelete>\n'
                       '        <allowEdit>%s</allowEdit>\n        <allowRead>true</allowRead>\n        <modifyAllRecords>false</modifyAllRecords>\n'
                       '        <object>%s</object>\n        <viewAllFields>false</viewAllFields>\n        <viewAllRecords>false</viewAllRecords>\n'
                       '    </objectPermissions>\n' % (c, e, obj))
if 'Quote.%s' % RT not in t:
    t = t.replace('</PermissionSet>', '    <recordTypeVisibilities>\n        <recordType>Quote.%s</recordType>\n        <visible>true</visible>\n'
                  '    </recordTypeVisibilities>\n</PermissionSet>' % RT)
# keep field and object permissions in name order, as the org writes them
def sort_blocks(t, tag, key):
    blocks = re.findall(r'[ \t]*<%s>.*?</%s>\n' % (tag, tag), t, flags=re.S)
    if not blocks: return t
    start = t.index(blocks[0]); end = t.index(blocks[-1]) + len(blocks[-1])
    if t[start:end] != ''.join(blocks): return t      # other elements sit between them: leave the order alone
    return t[:start] + ''.join(sorted(blocks, key=lambda b: re.search(key, b).group(1))) + t[end:]
t = sort_blocks(t, 'fieldPermissions', r'<field>([^<]*)'); t = sort_blocks(t, 'objectPermissions', r'<object>([^<]*)')
t = sort_blocks(t, 'recordTypeVisibilities', r'<recordType>([^<]*)')
wr(p, t)

# ---- data
D = os.path.join(K, 'data')
def write(name, cols, rows):
    s = io.StringIO(); w = csv.DictWriter(s, cols, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    wr(os.path.join(D, name), s.getvalue())

ITEMS = [  # (name, code, share of the bid %, scope)
    ('General Conditions', 'GC-01', 8, 'Supervision, temporary facilities, insurance and bonds'),
    ('Sitework & Earthwork', 'SW-31', 7, 'Excavation, grading, utilities and paving'),
    ('Concrete', 'CN-03', 12, 'Foundations, slabs and site concrete'),
    ('Structural Steel', 'ST-05', 10, 'Structural framing, deck and miscellaneous metals'),
    ('Masonry', 'MS-04', 6, 'Masonry veneer and block walls'),
    ('Roofing & Building Envelope', 'RF-07', 8, 'Roofing, insulation, air barrier and sealants'),
    ('Interiors & Finishes', 'IN-09', 14, 'Framing, drywall, ceilings, flooring and paint'),
    ('Mechanical & Plumbing', 'ME-23', 15, 'HVAC, controls and plumbing'),
    ('Electrical', 'EL-26', 11, 'Power, lighting, fire alarm and low voltage'),
    ('Contractor Fee', 'FE-00', 6, 'Overhead and profit'),
    ('Contingency', 'CT-00', 3, 'Construction contingency'),
]
products, pbes = [], []
for n, (name, code, _, scope) in enumerate(ITEMS, 1):
    products.append({'RPDemo_Key__c': 'construction-prod-%04d' % n, 'Name': name, 'ProductCode': 'CON-' + code,
                     'Description': scope, 'IsActive': 'true', 'QuantityUnitOfMeasure': 'Lump Sum'})
    pbes.append({'RPDemo_Key__c': 'construction-pbe-%04d' % n, 'Pricebook2Id@Pricebook2': 'STANDARD',
                 'Product2Id@Product2': 'construction-prod-%04d' % n, 'UnitPrice': '0', 'IsActive': 'true'})
write('07_Product2.csv', list(products[0]), products)
write('08_PricebookEntry.csv', list(pbes[0]), pbes)

opps = list(csv.DictReader(open(os.path.join(D, '03_Opportunity.csv'), encoding='utf-8')))
primary = {r['OpportunityId@Opportunity']: r['ContactId@Contact']
           for r in csv.DictReader(open(os.path.join(D, '04_OpportunityContactRole.csv'), encoding='utf-8')) if r['IsPrimary'] == 'true'}
def days(v):
    m = re.fullmatch(r'D([+-]\d+)', v or ''); return int(m.group(1)) if m else None
def rel(n): return 'D%+d' % n

quotes, lines = [], []
def add_quote(o, version, of, status, total, note):
    q = 'construction-quote-%04d' % (len(quotes) + 1)
    sent = days(o['Proposal_Submitted_Date_RPDemo__c']) or days(o['Bid_Due_Date_RPDemo__c']) or days(o['CloseDate']) or 0
    name = o['Name'] + (' – Bid' if of == 1 else ' – Bid V%d' % version)
    quotes.append({'RPDemo_Key__c': q, 'Name': name, 'OpportunityId@Opportunity': o['RPDemo_Key__c'],
                   'ContactId@Contact': primary.get(o['RPDemo_Key__c'], ''), 'Status': status, 'ExpirationDate': rel(sent + 90),
                   'Description': note, 'Pricebook2Id@Pricebook2': 'STANDARD'})
    # trade packages: the standard split, nudged per bid so no two quotes look alike, summing exactly to the total
    seed = int(o['RPDemo_Key__c'][-4:]) * 7 + version
    weights = [pct * (1 + ((seed * (i + 3)) % 9 - 4) / 40) for i, (_, _, pct, _) in enumerate(ITEMS)]
    amounts = [round(total * w / sum(weights)) for w in weights]
    amounts[-1] += total - sum(amounts)
    for i, ((name_, _, _, scope), amt) in enumerate(zip(ITEMS, amounts), 1):
        lines.append({'RPDemo_Key__c': 'construction-ql-%05d' % (len(lines) + 1), 'QuoteId@Quote': q,
                      'PricebookEntryId@PricebookEntry': 'construction-pbe-%04d' % i, 'Product2Id@Product2': 'construction-prod-%04d' % i,
                      'Quantity': '1', 'UnitPrice': str(amt), 'Description': scope})

TERMS = 'Lump-sum bid, valid 90 days. Excludes permits, testing and owner contingency.'
STATUS = {'Proposal Submitted': 'Presented', 'Awarded': 'Accepted', 'Closed Lost': 'Denied'}
counter = 0
for o in opps:
    key, stage = o['RPDemo_Key__c'], o['StageName']
    if key == HERO or not o['Amount']: continue
    total = int(float(o['Amount']))
    if stage in STATUS:
        counter += 1
        if stage != 'Closed Lost' and counter % 5 == 0:
            add_quote(o, 1, 2, 'Denied', round(total * 1.06), 'Original bid. Superseded by Version 2 after value engineering.')
            add_quote(o, 2, 2, STATUS[stage], total, 'Value-engineered bid. ' + TERMS)
        else:
            add_quote(o, 1, 1, STATUS[stage], total, TERMS)
    elif stage == 'Estimating' and (days(o['Bid_Due_Date_RPDemo__c']) is not None and 0 <= days(o['Bid_Due_Date_RPDemo__c']) <= 45):
        add_quote(o, 1, 1, 'Draft', total, 'Pricing in progress. ' + TERMS)
write('09_Quote.csv', list(quotes[0]), quotes)
write('10_QuoteLineItem.csv', list(lines[0]), lines)

# load plan
p = os.path.join(D, 'load-plan.json'); plan = json.load(open(p))
plan['steps'] = [s for s in plan['steps'] if s['object'] not in ('Product2', 'PricebookEntry', 'Quote', 'QuoteLineItem')] + [
    {'file': '07_Product2.csv', 'object': 'Product2', 'mode': 'upsert'},
    {'file': '08_PricebookEntry.csv', 'object': 'PricebookEntry', 'mode': 'upsert'},
    {'file': '09_Quote.csv', 'object': 'Quote', 'mode': 'upsert', 'recordType': RT, 'blankUnknownPicklists': ['Status']},
    {'file': '10_QuoteLineItem.csv', 'object': 'QuoteLineItem', 'mode': 'upsert'}]
wr(p, json.dumps(plan, indent=2) + '\n')

# manifest
p = os.path.join(K, 'manifest/package.xml'); t = rd(p)
t = t.replace('<members>Quote_Record_Page</members>', '<members>%s</members>' % RT)
t = t.replace('<members>Quote-RC Quote Layout</members>', '<members>Quote-Construction Quote (RPDemo)</members>')
t = t.replace('<members>Quote-Construction Quote %28RPDemo%29</members>', '<members>Quote-Construction Quote (RPDemo)</members>')
t = t.replace('<members>Quote.RC_Quote_Compact_Layout</members>', '<members>Quote.%s</members>' % RT)
def add_member(t, typ, member):
    m = re.search(r'(<types>\n)((?:\s*<members>[^<]*</members>\n)*)(\s*<name>%s</name>)' % typ, t)
    if m and '<members>%s</members>' % member in m.group(2): return t     # already listed under this type
    if m:
        mem = sorted(re.findall(r'<members>([^<]*)</members>', m.group(2)) + [member])
        return t[:m.start(2)] + ''.join('        <members>%s</members>\n' % x for x in mem) + t[m.start(3):]
    return t.replace('    <version>', '    <types>\n        <members>%s</members>\n        <name>%s</name>\n    </types>\n    <version>' % (member, typ), 1)
for typ, mem in (('RecordType', 'Quote.' + RT), ('ListView', 'Quote.Construction_Quotes_RPDemo'), ('ListView', 'Product2.Construction_Bid_Items_RPDemo')):
    t = add_member(t, typ, mem)
wr(p, t)

stages = {}
for q in quotes: stages[q['Status']] = stages.get(q['Status'], 0) + 1
print('Construction quotes: %d quotes (%s), %d line items, %d bid items' % (
    len(quotes), ', '.join('%s %d' % kv for kv in sorted(stages.items())), len(lines), len(products)))

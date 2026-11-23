#!/usr/bin/env python3
"""Logistics review fixes (Nov 20, 2026, from Marc's walkthrough in the fresh SDO). Safe to rerun.

    python3 -I tools/demo-builder/logistics-review/build.py

Edits demo-types/logistics in place (the folder is past the harvest, so the harvest is not rerun). Modeled on the
Max Trans demo as shown (archive/max-trans/screens 07 and 08): spot quotes take seconds, RFPs read at a glance.

  Contact     Details and Activity only (Related had nothing in it). Layout and compact layout: see
              tools/demo-builder/logistics-contact-page/build.py, which this replaces for the page.
  Quote       One "Quote Information" section (Account, Quote Name, Description, Price, Estimate Date, Status,
              Lost Reason), path, Activity. Header: Quote Number and Account; Edit, Delete, Change Owner.
              The layout (the New Spot Quote form) is cut to the same fields. No Related tab: spot quotes have no lines.
  Quote path  Sent, Countered, Accepted, Rejected: the Quote Status list keeps the order this demo lists (see
              scripts/merge-value-sets.js, "keep-order").
  Opportunity Its own RFP page instead of the SDO's: header Amount, Close Date, Bid Due Date; a path; one
              "Opportunity Summary" section; Activity. No Related tab (no quotes, contact roles or files on RFPs).
  TMS Order   Two balanced columns (the load | the money), no Related tab, no key or currency on the page.
"""
import os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
K = os.path.join(ROOT, 'demo-types', 'logistics')
M = os.path.join(K, 'main', 'default')
NS = 'http://soap.sforce.com/2006/04/metadata'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)

# ---------------------------------------------------------------- record pages
def prop(name, value): return '                <componentInstanceProperties>\n                    <name>%s</name>\n                    <value>%s</value>\n                </componentInstanceProperties>\n' % (name, value)
def comp(name, ident, props=''):
    return ('        <itemInstances>\n            <componentInstance>\n%s                <componentName>%s</componentName>\n'
            '                <identifier>%s</identifier>\n            </componentInstance>\n        </itemInstances>\n' % (props, name, ident))
def region(name, items, kind='Region'):
    return '    <flexiPageRegions>\n%s        <name>%s</name>\n        <type>%s</type>\n    </flexiPageRegions>\n' % (items, name, kind)
def field(f, behavior):
    return ('        <itemInstances>\n            <fieldInstance>\n                <fieldInstanceProperties>\n                    <name>uiBehavior</name>\n'
            '                    <value>%s</value>\n                </fieldInstanceProperties>\n                <fieldItem>Record.%s</fieldItem>\n'
            '                <identifier>Record%sField</identifier>\n            </fieldInstance>\n        </itemInstances>\n' % (behavior, f, re.sub(r'\W', '', f)))

def page(name, label, sobject, compact_actions, sections=None, detail_panel=False, path=False):
    """Header (highlights), optional path, the details (field sections, or the layout's detail panel), Activity."""
    out = []
    actions = ''
    if compact_actions:
        actions = ('                <componentInstanceProperties>\n                    <name>actionNames</name>\n                    <valueList>\n'
                   + ''.join('                        <valueListItems>\n                            <value>%s</value>\n                        </valueListItems>\n' % a for a in compact_actions)
                   + '                    </valueList>\n                </componentInstanceProperties>\n')
    out.append(region('header', comp('force:highlightsPanel', 'highlightsPanel',
        actions + prop('collapsed', 'false') + prop('enableActionsConfiguration', 'true' if compact_actions else 'false')
        + prop('hideChatterActions', 'false') + prop('numVisibleActions', '3'))))
    main = ''
    if detail_panel:
        main = comp('force:detailPanel', 'recordDetails')
    for n, (title, left, right) in enumerate(sections or [], 1):
        for side, fields in (('L', left), ('R', right)):
            out.append(region('Facet-s%d%s' % (n, side), ''.join(field(f, b) for f, b in fields), 'Facet'))
        out.append(region('Facet-s%dcols' % n, comp('flexipage:column', 'column%dL' % n, prop('body', 'Facet-s%dL' % n))
                          + comp('flexipage:column', 'column%dR' % n, prop('body', 'Facet-s%dR' % n)), 'Facet'))
        main += comp('flexipage:fieldSection', 'section%d' % n, prop('columns', 'Facet-s%dcols' % n) + prop('horizontalAlignment', 'false') + prop('label', title))
    if path:
        out.append(region('subheader', comp('runtime_sales_pathassistant:pathAssistant', 'path', prop('hideUpdateButton', 'false') + prop('variant', 'linear'))))
    out.append(region('main', main))
    out.append(region('sidebar', comp('runtime_sales_activities:activityPanel', 'activityPanel', prop('showLegacyActivityComposer', 'false'))))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<FlexiPage xmlns="%s">\n%s    <masterLabel>%s</masterLabel>\n    <sobjectType>%s</sobjectType>\n'
            '    <template>\n        <name>flexipage:%s</name>\n    </template>\n    <type>RecordPage</type>\n</FlexiPage>\n'
            % (NS, ''.join(out), label, sobject, 'recordHomeWithSubheaderTemplateDesktop' if path else 'recordHomeTemplateDesktop'))

E, R, Q = 'none', 'readonly', 'required'
wr(os.path.join(M, 'flexipages/Logistics_Contact_RPDemo.flexipage-meta.xml'),
   page('Logistics_Contact_RPDemo', 'Logistics Contact (RPDemo)', 'Contact', None, detail_panel=True))
wr(os.path.join(M, 'flexipages/Logistics_Quote_RPDemo.flexipage-meta.xml'),
   page('Logistics_Quote_RPDemo', 'Logistics Spot Quote (RPDemo)', 'Quote', ['Edit', 'Delete', 'ChangeOwnerOne'], path=True, sections=[
       ('Quote Information', [('QuoteAccountId', E), ('Name', Q), ('Description', E), ('Quoted_Price_RPDemo__c', E),
                              ('Estimate_Date_RPDemo__c', E), ('Status', E), ('Lost_Reason_RPDemo__c', E)], [])]))
wr(os.path.join(M, 'flexipages/Logistics_RFP_RPDemo.flexipage-meta.xml'),
   page('Logistics_RFP_RPDemo', 'Logistics RFP (RPDemo)', 'Opportunity', ['Edit'], path=True, sections=[
       ('Opportunity Summary',
        [('Name', Q), ('AccountId', E), ('Amount', E), ('Days_Since_Proposal_Sent_RPDemo__c', R), ('Proposal_Sent_Date_RPDemo__c', E), ('Days_Until_Bid_Due_RPDemo__c', R)],
        [('StageName', Q), ('Probability', E), ('CloseDate', Q), ('Bid_Due_Date_RPDemo__c', E), ('Description', E)])]))
wr(os.path.join(M, 'flexipages/Logistics_TMS_Order_RPDemo.flexipage-meta.xml'),
   page('Logistics_TMS_Order_RPDemo', 'Logistics TMS Order (RPDemo)', 'TMS_Order_RPDemo__c', None, sections=[
       ('TMS Order',
        [('Name', Q), ('Account_RPDemo__c', Q), ('Ship_Date_RPDemo__c', E), ('Origin_RPDemo__c', E), ('Destination_RPDemo__c', E), ('Team_RPDemo__c', E)],
        [('Revenue_RPDemo__c', E), ('Cost_RPDemo__c', E), ('Margin_RPDemo__c', R), ('Margin_Pct_RPDemo__c', R)])]))

# ---------------------------------------------------------------- layouts (what New and Edit open)
def item(f, behavior='Edit'): return '            <layoutItems>\n                <behavior>%s</behavior>\n                <field>%s</field>\n            </layoutItems>\n' % (behavior, f)
def col(*items): return '        <layoutColumns>\n%s        </layoutColumns>\n' % ''.join(items)
def section(label, style, *cols, custom=True):
    return ('    <layoutSections>\n        <customLabel>%s</customLabel>\n        <detailHeading>true</detailHeading>\n        <editHeading>true</editHeading>\n'
            '        <label>%s</label>\n%s        <style>%s</style>\n    </layoutSections>\n' % ('true' if custom else 'false', label, ''.join(cols), style))
def actions(*items):
    return ('    <platformActionList>\n        <actionListContext>Record</actionListContext>\n'
            + ''.join('        <platformActionListItems>\n            <actionName>%s</actionName>\n            <actionType>%s</actionType>\n'
                      '            <sortOrder>%d</sortOrder>\n        </platformActionListItems>\n' % (a, k, n) for n, (a, k) in enumerate(items))
            + '    </platformActionList>\n')
TAIL = ('    <showEmailCheckbox>false</showEmailCheckbox>\n    <showHighlightsPanel>false</showHighlightsPanel>\n    <showInteractionLogPanel>false</showInteractionLogPanel>\n'
        '    <showRunAssignmentRulesCheckbox>false</showRunAssignmentRulesCheckbox>\n    <showSubmitAndAttachButton>false</showSubmitAndAttachButton>\n')
def layout(body): return '<?xml version="1.0" encoding="UTF-8"?>\n<Layout xmlns="%s">\n%s%s</Layout>\n' % (NS, body, TAIL)

wr(os.path.join(M, 'layouts/Quote-Logistics Spot Quote Layout.layout-meta.xml'), layout(
    section('Quote Information', 'TwoColumnsTopToBottom',
            col(item('QuoteAccountId'), item('Name', 'Required'), item('Quoted_Price_RPDemo__c'), item('Estimate_Date_RPDemo__c')),
            col(item('Status'), item('Lost_Reason_RPDemo__c'), item('QuoteNumber', 'Readonly')), custom=False)
    + section('Notes', 'OneColumn', col(item('Description')))
    + section('System Information', 'TwoColumnsTopToBottom', col(item('CreatedById', 'Readonly')), col(item('LastModifiedById', 'Readonly')), custom=False)
    + actions(('Edit', 'StandardButton'), ('Delete', 'StandardButton'), ('ChangeOwnerOne', 'StandardButton'))))

wr(os.path.join(M, 'layouts/TMS_Order_RPDemo__c-TMS Order Layout.layout-meta.xml'), layout(
    section('TMS Order', 'TwoColumnsTopToBottom',
            col(item('Name', 'Required'), item('Account_RPDemo__c', 'Required'), item('Ship_Date_RPDemo__c'), item('Origin_RPDemo__c'),
                item('Destination_RPDemo__c'), item('Team_RPDemo__c')),
            col(item('Revenue_RPDemo__c'), item('Cost_RPDemo__c'), item('Margin_RPDemo__c', 'Readonly'), item('Margin_Pct_RPDemo__c', 'Readonly')), custom=False)
    + section('System Information', 'TwoColumnsTopToBottom', col(item('CreatedById', 'Readonly')), col(item('LastModifiedById', 'Readonly')), custom=False)
    + actions(('Edit', 'StandardButton'), ('Delete', 'StandardButton'))))

# ---------------------------------------------------------------- compact layouts
def compact(obj, name, label, fields):
    wr(os.path.join(M, 'objects/%s/compactLayouts/%s.compactLayout-meta.xml' % (obj, name)),
       '<?xml version="1.0" encoding="UTF-8"?>\n<CompactLayout xmlns="%s">\n    <fullName>%s</fullName>\n%s    <label>%s</label>\n</CompactLayout>\n'
       % (NS, name, ''.join('    <fields>%s</fields>\n' % f for f in fields), label))
compact('Quote', 'Logistics_Spot_Quote_Compact_RPDemo', 'Logistics Spot Quote', ['Name', 'QuoteNumber', 'QuoteAccountId'])
p = os.path.join(M, 'objects/Quote/recordTypes/Logistics_Spot_Quote_RPDemo.recordType-meta.xml'); t = rd(p)
t = re.sub(r'\s*<compactLayoutAssignment>[^<]*</compactLayoutAssignment>', '', t)
wr(p, t.replace('    <active>true</active>\n', '    <active>true</active>\n    <compactLayoutAssignment>Logistics_Spot_Quote_Compact_RPDemo</compactLayoutAssignment>\n', 1))
compact('TMS_Order_RPDemo__c', 'Logistics_TMS_Order_Compact_RPDemo', 'Logistics TMS Order', ['Name', 'Account_RPDemo__c', 'Ship_Date_RPDemo__c', 'Revenue_RPDemo__c', 'Margin_Pct_RPDemo__c'])
p = os.path.join(M, 'objects/TMS_Order_RPDemo__c/TMS_Order_RPDemo__c.object-meta.xml'); t = rd(p)
t = re.sub(r'\s*<compactLayoutAssignment>[^<]*</compactLayoutAssignment>', '', t)
t = re.sub(r'(\n    <compactLayouts>|\n    <deploymentStatus>)', '\n    <compactLayoutAssignment>Logistics_TMS_Order_Compact_RPDemo</compactLayoutAssignment>\\1', t, count=1)
assert 'Logistics_TMS_Order_Compact_RPDemo' in t
wr(p, t)

# ---------------------------------------------------------------- RFP path (the page shows it)
wr(os.path.join(M, 'pathAssistants/Logistics_RFP_Path_RPDemo.pathAssistant-meta.xml'),
   '<?xml version="1.0" encoding="UTF-8"?>\n<PathAssistant xmlns="%s">\n    <active>true</active>\n    <entityName>Opportunity</entityName>\n'
   '    <fieldName>StageName</fieldName>\n    <masterLabel>Logistics RFP (RPDemo)</masterLabel>\n    <recordTypeName>Logistics_RPDemo</recordTypeName>\n'
   '</PathAssistant>\n' % NS)

# ---------------------------------------------------------------- Quote Status keeps Logistics' order
p = os.path.join(M, 'standardValueSets/QuoteStatus.standardValueSet-meta.xml'); t = rd(p)
t = re.sub(r'\n    <!-- rpdemo:keep-order[^>]*-->', '', t)
t = t.replace('<StandardValueSet xmlns="%s">\n' % NS, '<StandardValueSet xmlns="%s">\n    <!-- rpdemo:keep-order anchor="Accepted" -->\n' % NS, 1)
assert 'anchor="Accepted"' in t
wr(p, t)

# ---------------------------------------------------------------- app: the pages, set like the account page
p = os.path.join(M, 'applications/Logistics_RPDemo.app-meta.xml'); t = rd(p)
for obj, page_name, rt in (('Opportunity', 'Logistics_RFP_RPDemo', 'Opportunity.Logistics_RPDemo'), ('TMS_Order_RPDemo__c', 'Logistics_TMS_Order_RPDemo', None)):
    if '<content>%s</content>' % page_name in t: continue
    for tag in ('actionOverrides', 'profileActionOverrides'):
        if tag == 'profileActionOverrides' and not rt: continue
        blocks = re.findall(r'[ \t]*<%s>(?:(?!</%s>).)*?<content>Logistics_Account_RPDemo</content>(?:(?!</%s>).)*?</%s>\n' % (tag, tag, tag, tag), t, flags=re.S)
        assert blocks, tag
        new = ''.join(b.replace('Logistics_Account_RPDemo', page_name).replace('<pageOrSobjectType>Account<', '<pageOrSobjectType>%s<' % obj)
                      .replace('<recordType>Account.Logistics_RPDemo<', '<recordType>%s<' % rt) for b in blocks)
        t = t.replace(blocks[-1], blocks[-1] + new, 1)
wr(p, t)

# ---------------------------------------------------------------- manifest
p = os.path.join(K, 'manifest/package.xml'); t = rd(p)
def add_member(t, typ, member):
    m = re.search(r'(<types>\n)((?:\s*<members>[^<]*</members>\n)*)(\s*<name>%s</name>)' % typ, t)
    if m and '<members>%s</members>' % member in m.group(2): return t
    if m:
        mem = sorted(re.findall(r'<members>([^<]*)</members>', m.group(2)) + [member])
        return t[:m.start(2)] + ''.join('        <members>%s</members>\n' % x for x in mem) + t[m.start(3):]
    i = t.index('    <version>')
    return t[:i] + '    <types>\n        <members>%s</members>\n        <name>%s</name>\n    </types>\n' % (member, typ) + t[i:]
for typ, mem in (('FlexiPage', 'Logistics_RFP_RPDemo'), ('FlexiPage', 'Logistics_TMS_Order_RPDemo'), ('FlexiPage', 'Logistics_Contact_RPDemo'),
                 ('CompactLayout', 'Quote.Logistics_Spot_Quote_Compact_RPDemo'), ('CompactLayout', 'TMS_Order_RPDemo__c.Logistics_TMS_Order_Compact_RPDemo'),
                 ('PathAssistant', 'Logistics_RFP_Path_RPDemo')):
    t = add_member(t, typ, mem)
wr(p, t)
print('Logistics review: contact, quote, RFP and TMS order pages; quote and TMS layouts; compact layouts; RFP path; quote status order')

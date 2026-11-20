#!/usr/bin/env python3
"""Pares down the Logistics contact (Nov 20, 2026, from Marc's review: "way too busy, should not start with Related").

    python3 -I tools/demo-builder/logistics-contact-page/build.py

Edits demo-types/logistics in place (it is past the harvest, so the harvest is not rerun):
  - Logistics Contact record page: highlights, Details tab first and Related second, Activity on the side.
    Replaces the SDO's default contact page (duplicate check, Einstein Scoring, Cases, Campaign History, Chatter).
  - Logistics Contact Layout: who they are, how to reach them, address, notes, system info. No fax, assistant,
    stay-in-touch, birthday, currency or Google links. Related: the RFPs (opportunities) they're on, and files.
  - Logistics Contact compact layout: Title, Account, Phone, Email.
"""
import os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
K = os.path.join(ROOT, 'demo-types', 'logistics')
M = os.path.join(K, 'main', 'default')
NS = 'http://soap.sforce.com/2006/04/metadata'
PAGE, COMPACT = 'Logistics_Contact_RPDemo', 'Logistics_Contact_RPDemo'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)

# Record page: the Construction contact page's simple shape (Details first), labelled for Logistics
page = rd(os.path.join(ROOT, 'demo-types/construction/main/default/flexipages/Construction_Contact_RPDemo.flexipage-meta.xml'))
page = page.replace('<masterLabel>Construction Contact (RPDemo)</masterLabel>', '<masterLabel>Logistics Contact (RPDemo)</masterLabel>')
assert '<value>details</value>' in page and page.index('detailsTab') < page.index('relatedTab')
wr(os.path.join(M, 'flexipages/%s.flexipage-meta.xml' % PAGE), page)

# Layout
def item(field, behavior='Edit'):
    return '            <layoutItems>\n                <behavior>%s</behavior>\n                <field>%s</field>\n            </layoutItems>\n' % (behavior, field)
def col(*items): return '        <layoutColumns>\n%s        </layoutColumns>\n' % ''.join(items)
def section(label, style, *cols, custom=True):
    return ('    <layoutSections>\n        <customLabel>%s</customLabel>\n        <detailHeading>true</detailHeading>\n        <editHeading>true</editHeading>\n'
            '        <label>%s</label>\n%s        <style>%s</style>\n    </layoutSections>\n' % ('true' if custom else 'false', label, ''.join(cols), style))
def action(name, kind, n):
    return ('        <platformActionListItems>\n            <actionName>%s</actionName>\n            <actionType>%s</actionType>\n'
            '            <sortOrder>%d</sortOrder>\n        </platformActionListItems>\n' % (name, kind, n))
layout = ('<?xml version="1.0" encoding="UTF-8"?>\n<Layout xmlns="%s">\n' % NS
    + section('Contact Information', 'TwoColumnsTopToBottom',
              col(item('Name', 'Required'), item('AccountId'), item('Title'), item('ReportsToId')),
              col(item('OwnerId'), item('Phone'), item('MobilePhone'), item('Email')), custom=False)
    + section('Address', 'TwoColumnsTopToBottom', col(item('MailingAddress')), col())
    + section('Notes', 'OneColumn', col(item('Description')))
    + section('System Information', 'TwoColumnsTopToBottom', col(item('CreatedById', 'Readonly')), col(item('LastModifiedById', 'Readonly')), custom=False)
    + '    <platformActionList>\n        <actionListContext>Record</actionListContext>\n'
    + action('Edit', 'StandardButton', 0) + action('LogACall', 'QuickAction', 1) + action('SendEmail', 'QuickAction', 2)
    + '    </platformActionList>\n'
    + '    <relatedLists>\n        <fields>OPPORTUNITY.NAME</fields>\n        <fields>OPPORTUNITY.STAGE_NAME</fields>\n        <fields>OPPORTUNITY.AMOUNT</fields>\n'
      '        <fields>OPPORTUNITY.CLOSE_DATE</fields>\n        <relatedList>RelatedOpportunityList</relatedList>\n    </relatedLists>\n'
    + '    <relatedLists>\n        <relatedList>RelatedFileList</relatedList>\n    </relatedLists>\n'
    + '    <showEmailCheckbox>false</showEmailCheckbox>\n    <showHighlightsPanel>false</showHighlightsPanel>\n    <showInteractionLogPanel>false</showInteractionLogPanel>\n'
      '    <showRunAssignmentRulesCheckbox>false</showRunAssignmentRulesCheckbox>\n    <showSubmitAndAttachButton>false</showSubmitAndAttachButton>\n'
    + '</Layout>\n')
wr(os.path.join(M, 'layouts/Contact-Logistics Contact Layout.layout-meta.xml'), layout)

# Compact layout, assigned to the Logistics contact record type
wr(os.path.join(M, 'objects/Contact/compactLayouts/%s.compactLayout-meta.xml' % COMPACT),
   '<?xml version="1.0" encoding="UTF-8"?>\n<CompactLayout xmlns="%s">\n    <fullName>%s</fullName>\n'
   '    <fields>Name</fields>\n    <fields>Title</fields>\n    <fields>AccountId</fields>\n    <fields>Phone</fields>\n    <fields>Email</fields>\n'
   '    <label>Logistics Contact</label>\n</CompactLayout>\n' % (NS, COMPACT))
p = os.path.join(M, 'objects/Contact/recordTypes/Logistics_RPDemo.recordType-meta.xml'); t = rd(p)
if '<compactLayoutAssignment>' not in t:
    t = t.replace('    <active>true</active>\n', '    <active>true</active>\n    <compactLayoutAssignment>%s</compactLayoutAssignment>\n' % COMPACT, 1)
wr(p, t)

# App: the contact page, set the same way as the account page (app default, and for the Logistics record type)
p = os.path.join(M, 'applications/Logistics_RPDemo.app-meta.xml'); t = rd(p)
if '<content>%s</content>' % PAGE not in t:
    for tag in ('actionOverrides', 'profileActionOverrides'):
        blocks = re.findall(r'[ \t]*<%s>(?:(?!</%s>).)*?<content>Logistics_Account_RPDemo</content>(?:(?!</%s>).)*?</%s>\n' % (tag, tag, tag, tag), t, flags=re.S)
        assert blocks, tag
        new = ''.join(b.replace('Logistics_Account_RPDemo', PAGE).replace('<pageOrSobjectType>Account<', '<pageOrSobjectType>Contact<')
                      .replace('<recordType>Account.Logistics_RPDemo<', '<recordType>Contact.Logistics_RPDemo<') for b in blocks)
        t = t.replace(blocks[-1], blocks[-1] + new, 1)
wr(p, t)

# Manifest
p = os.path.join(K, 'manifest/package.xml'); t = rd(p)
def add_member(t, typ, member):
    m = re.search(r'(<types>\n)((?:\s*<members>[^<]*</members>\n)*)(\s*<name>%s</name>)' % typ, t)
    if m and '<members>%s</members>' % member in m.group(2): return t
    if m:
        mem = sorted(re.findall(r'<members>([^<]*)</members>', m.group(2)) + [member])
        return t[:m.start(2)] + ''.join('        <members>%s</members>\n' % x for x in mem) + t[m.start(3):]
    return t.replace('    <version>', '    <types>\n        <members>%s</members>\n        <name>%s</name>\n    </types>\n    <version>' % (member, typ), 1)
t = add_member(t, 'FlexiPage', PAGE); t = add_member(t, 'CompactLayout', 'Contact.' + COMPACT)
wr(p, t)
print('Logistics contact: record page, pared layout and compact layout written')

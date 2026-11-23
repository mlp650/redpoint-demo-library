"""The opportunity record page from the Honc demo (July 9, 2026 recording, 21:04 - 23:37), as a generator.

Header (Amount, Close Date, Opportunity Owner; Follow only), the stage path across the top, Details and Related
tabs (Related holds only the Quotes list), Activity on the right with Files under it. Details holds two sections: "Opportunity Summary" (the same for
everyone) and a second section of the demo's own job fields.

Used by tools/demo-builder/honc-restorable/build.py (Honc's dock fields, exactly as shown) and
tools/demo-builder/residential-opportunity-page/build.py (the Residential Contractor version, not dock-specific).
"""
import re

NS = 'http://soap.sforce.com/2006/04/metadata'


def _prop(name, value):
    return ('                <componentInstanceProperties>\n                    <name>%s</name>\n                    <value>%s</value>\n'
            '                </componentInstanceProperties>\n' % (name, value))


def _comp(name, ident, props=''):
    return ('        <itemInstances>\n            <componentInstance>\n%s                <componentName>%s</componentName>\n'
            '                <identifier>%s</identifier>\n            </componentInstance>\n        </itemInstances>\n' % (props, name, ident))


def _region(name, items, kind='Region'):
    return '    <flexiPageRegions>\n%s        <name>%s</name>\n        <type>%s</type>\n    </flexiPageRegions>\n' % (items, name, kind)


def _field(f, behavior):
    return ('        <itemInstances>\n            <fieldInstance>\n                <fieldInstanceProperties>\n                    <name>uiBehavior</name>\n'
            '                    <value>%s</value>\n                </fieldInstanceProperties>\n                <fieldItem>Record.%s</fieldItem>\n'
            '                <identifier>Record%sField</identifier>\n            </fieldInstance>\n        </itemInstances>\n' % (behavior, f, re.sub(r'\W', '', f)))


def opportunity_page(label, description, summary, job_title, job_left, job_right, read_only=(), related=('Quotes',), files=True, sections=None):
    """summary = (left fields, right fields); job_* = field API names. Fields in read_only show without a pencil.
    sections, if given, replaces the two default sections: [(title, left, right), ...]. related=None shows the
    layout's related lists; files=False leaves the Files card out of the side column."""
    def fields(names):
        return ''.join(_field(f, 'readonly' if f in read_only else 'required' if f in ('Name', 'StageName', 'CloseDate') else 'none') for f in names)
    regions = [_region('header', _comp('force:highlightsPanel', 'highlightsPanel',
                       _prop('collapsed', 'false') + _prop('enableActionsConfiguration', 'true') + _prop('hideChatterActions', 'false')
                       + _prop('numVisibleActions', '3'))),
               _region('subheader', _comp('runtime_sales_pathassistant:pathAssistant', 'path', _prop('hideUpdateButton', 'false') + _prop('variant', 'linear')))]
    section_xml = ''
    for n, (title, left, right) in enumerate(sections or (('Opportunity Summary',) + tuple(summary), (job_title, job_left, job_right)), 1):
        regions.append(_region('Facet-s%dL' % n, fields(left), 'Facet'))
        regions.append(_region('Facet-s%dR' % n, fields(right), 'Facet'))
        regions.append(_region('Facet-s%dcols' % n, _comp('flexipage:column', 'column%dL' % n, _prop('body', 'Facet-s%dL' % n))
                               + _comp('flexipage:column', 'column%dR' % n, _prop('body', 'Facet-s%dR' % n)), 'Facet'))
        section_xml += _comp('flexipage:fieldSection', 'section%d' % n, _prop('columns', 'Facet-s%dcols' % n) + _prop('horizontalAlignment', 'false') + _prop('label', title))
    regions.append(_region('Facet-details', section_xml, 'Facet'))
    # Related tab: just the lists named (the Honc demo showed Quotes and nothing else)
    regions.append(_region('Facet-related', _comp('force:relatedListContainer', 'relatedLists', _prop('relatedListComponentOverride', 'NONE')), 'Facet')
                   if related is None else _region('Facet-related', ''.join(
        _comp('force:relatedListSingleContainer', 'related%s' % name, _prop('parentFieldApiName', 'Opportunity.Id') + _prop('relatedListApiName', name)
              + _prop('relatedListComponentOverride', 'NONE') + _prop('rowsToDisplay', '10') + _prop('showActionBar', 'true')) for name in related), 'Facet'))
    regions.append(_region('Facet-tabs',
                           _comp('flexipage:tab', 'detailTab', _prop('active', 'true') + _prop('body', 'Facet-details') + _prop('title', 'Standard.Tab.detail'))
                           + _comp('flexipage:tab', 'relatedTab', _prop('body', 'Facet-related') + _prop('title', 'Standard.Tab.relatedLists')), 'Facet'))
    regions.append(_region('main', _comp('flexipage:tabset', 'tabs', _prop('tabs', 'Facet-tabs'))))
    regions.append(_region('sidebar',
                           _comp('runtime_sales_activities:activityPanel', 'activityPanel', _prop('showLegacyActivityComposer', 'false'))
                           + ('' if not files else _comp('force:relatedListSingleContainer', 'files', _prop('parentFieldApiName', 'Opportunity.Id')
                                   + _prop('relatedListApiName', 'AttachedContentDocuments') + _prop('relatedListComponentOverride', 'NONE')
                                   + _prop('rowsToDisplay', '10') + _prop('showActionBar', 'true')))))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<FlexiPage xmlns="%s">\n%s    <description>%s</description>\n    <masterLabel>%s</masterLabel>\n'
            '    <sobjectType>Opportunity</sobjectType>\n    <template>\n        <name>flexipage:recordHomeWithSubheaderTemplateDesktop</name>\n'
            '    </template>\n    <type>RecordPage</type>\n</FlexiPage>\n' % (NS, ''.join(regions), description, label))


def compact_layout(name, label):
    """The header in the recording: Amount, Close Date, Opportunity Owner."""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<CompactLayout xmlns="%s">\n    <fullName>%s</fullName>\n    <fields>Name</fields>\n'
            '    <fields>Amount</fields>\n    <fields>CloseDate</fields>\n    <fields>OwnerId</fields>\n    <label>%s</label>\n</CompactLayout>\n' % (NS, name, label))


def assign_compact(record_type_xml, name):
    t = re.sub(r'\s*<compactLayoutAssignment>[^<]*</compactLayoutAssignment>', '', record_type_xml)
    line = '    <compactLayoutAssignment>%s</compactLayoutAssignment>\n' % name
    m = re.search(r'    <businessProcess>[^<]*</businessProcess>\n', t) or re.search(r'    <active>[^<]*</active>\n', t)
    return t[:m.end()] + line + t[m.end():]        # schema order: active, businessProcess, compactLayoutAssignment

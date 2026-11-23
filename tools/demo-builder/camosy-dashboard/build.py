#!/usr/bin/env python3
"""Camosy restorable: the Camosy Pipeline Review dashboard on a Camosy Home page, and the full pursuit data.
(Nov 23, 2026.) Safe to rerun.

    python3 -I tools/demo-builder/camosy-dashboard/build.py

The dashboard could not be retrieved from the Camosy org (private folder). It is rebuilt here from Marc's screenshots
of it (Nov 23, 2026) on the eight reports the archive already has, component for component:

    Active Pursuits by Stage (funnel)          | Upcoming Bid: Next 30 Days (table)
    New Projects: Last 30 Days (bar)           | Pursuits by Horizon (column)
    Pursuits Awaiting Go / No-Go (table)       | Win/Loss Ratio (donut)
    Pursuits by Client Organization (bar)      | Pipeline - Wisconsin vs Illinois (stacked column)

Data: the five sample records become every Camosy account and the 193 opportunities whose stage is in the Camosy sales
process (13 at Shortlisted/Interview are left out: that stage was taken out of the process for the restore). Dates stay
as exported, so the reports read as they did in the demo. Contacts, contact roles and activities stay out: they hold
real Camosy staff names. Person fields on opportunities (Project Manager, Superintendent) stay out for the same reason.
"""
import csv, io, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
A = os.path.join(ROOT, 'archive', 'camosy')
P = os.path.join(A, 'restorable', 'package')
D = os.path.join(A, 'restorable', 'data')
NS = 'http://soap.sforce.com/2006/04/metadata'
R = 'CamosyConstructionDemo/'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)

# ---------------------------------------------------------------- dashboard
def chart(kind, header, report, groupings, legend='Right', total=False, sort='RowLabelAscending'):
    g = ''.join('                <groupingColumn>%s</groupingColumn>\n' % c for c in groupings)
    gs = ''.join('                    <groupingSorts>\n                        <groupingLevel>g%d</groupingLevel>\n'
                 '                        <inheritedReportGroupingSort>r</inheritedReportGroupingSort>\n                    </groupingSorts>\n' % (i + 1)
                 for i in range(len(groupings)))
    return ('                <autoselectColumnsFromReport>false</autoselectColumnsFromReport>\n                <chartAxisRange>Auto</chartAxisRange>\n'
            '                <chartSummary>\n                    <axisBinding>y</axisBinding>\n                    <column>RowCount</column>\n                </chartSummary>\n'
            '                <componentType>%s</componentType>\n                <decimalPrecision>-1</decimalPrecision>\n                <displayUnits>Auto</displayUnits>\n'
            '                <drillEnabled>false</drillEnabled>\n                <drillToDetailEnabled>false</drillToDetailEnabled>\n                <enableHover>true</enableHover>\n'
            '                <expandOthers>false</expandOthers>\n%s                <groupingSortProperties>\n%s                </groupingSortProperties>\n'
            '                <header>%s</header>\n                <legendPosition>%s</legendPosition>\n                <report>%s</report>\n'
            '                <showPercentage>false</showPercentage>\n                <showPicturesOnCharts>false</showPicturesOnCharts>\n%s'
            '                <showValues>true</showValues>\n                <sortBy>%s</sortBy>\n                <sortLegendValues>true</sortLegendValues>\n'
            '                <useReportChart>false</useReportChart>\n'
            % (kind, g, gs, header, legend, report, '                <showTotal>true</showTotal>\n' if total else '', sort))

def table(header, report, columns, sort=None):
    cols = ''.join('                    <flexTableColumn>\n                        <reportColumn>%s</reportColumn>\n                        <showSubTotal>false</showSubTotal>\n'
                   '                        <showTotal>false</showTotal>\n                        <type>detail</type>\n                    </flexTableColumn>\n' % c for c in columns)
    srt = ('                    <flexTableSortInfo>\n                        <sortColumn>%s</sortColumn>\n                        <sortOrder>1</sortOrder>\n'
           '                    </flexTableSortInfo>\n' % sort) if sort else ''
    return ('                <autoselectColumnsFromReport>false</autoselectColumnsFromReport>\n                <componentType>FlexTable</componentType>\n'
            '                <flexComponentProperties>\n                    <decimalPrecision>-1</decimalPrecision>\n%s%s'
            '                    <hideChatterPhotos>true</hideChatterPhotos>\n                </flexComponentProperties>\n                <groupingSortProperties/>\n'
            '                <header>%s</header>\n                <report>%s</report>\n' % (cols, srt, header, report))

def cell(row, col, span, body):
    return ('        <dashboardGridComponents>\n            <colSpan>6</colSpan>\n            <columnIndex>%d</columnIndex>\n            <dashboardComponent>\n%s'
            '            </dashboardComponent>\n            <rowIndex>%d</rowIndex>\n            <rowSpan>%d</rowSpan>\n        </dashboardGridComponents>\n' % (col, body, row, span))

H = 10
components = [
    cell(0, 0, H, chart('Funnel', 'Active Pursuits by Stage', R + 'Active_Pursuits_by_Stage_p68', ['STAGE_NAME'], sort='RowLabelAscending')),
    cell(0, 6, H, table('Upcoming Bid: Next 30 Days', R + 'Upcoming_Bid_Next_30_Days_j0V',
                        ['OPPORTUNITY_NAME', 'STAGE_NAME', 'AMOUNT', 'PROBABILITY', 'Opportunity.Bid_Due_Date__c'])),
    cell(H, 0, H, chart('Bar', 'New Projects: Last 30 Days', R + 'New_Projects_Last_30_Days_vlc', ['LEAD_SOURCE'], legend='Bottom')),
    cell(H, 6, H, chart('Column', 'Pursuits by Horizon', R + 'Puruits_by_Horizon_78w', ['Opportunity.Expected_RFP_Date__c'], legend='Bottom')),
    cell(2 * H, 0, H, table('Pursuits Awaiting Go / No-Go', R + 'Pursuits_Awaiting_Go_NoGo_B1D',
                            ['OPPORTUNITY_NAME', 'AMOUNT', 'EXP_AMOUNT', 'Opportunity.Delivery_Method__c', 'Opportunity.Project_Sector__c'], sort='OPPORTUNITY_NAME')),
    cell(2 * H, 6, H, chart('Donut', 'Win/Loss Ratio', 'unfiled$public/WinLoss_Ratio_ijV', ['STAGE_NAME'], total=True)),
    cell(3 * H, 0, 12, chart('BarGrouped', 'Pursuits by Client Organization', R + 'Pursuits_by_Client_Organization_nF7',
                             ['Account.Organization_Type__c', 'ACCOUNT_NAME'])),
    cell(3 * H, 6, 12, chart('ColumnStacked', 'Pipeline - Wisconsin vs Illinois', R + 'Pipeline_Wisconsin_vs_Illinois_XTL',
                             ['ADDRESS1_STATE', 'Opportunity.Delivery_Method__c'])),
]
wr(os.path.join(P, 'dashboards/CamoseyDashboards/Camosy_Pipeline_Review.dashboard'),
   '<?xml version="1.0" encoding="UTF-8"?>\n<Dashboard xmlns="%s">\n    <backgroundEndColor>#FFFFFF</backgroundEndColor>\n'
   '    <backgroundFadeDirection>Diagonal</backgroundFadeDirection>\n    <backgroundStartColor>#FFFFFF</backgroundStartColor>\n'
   '    <chartTheme>light</chartTheme>\n    <colorPalette>unity</colorPalette>\n    <dashboardChartTheme>light</dashboardChartTheme>\n'
   '    <dashboardColorPalette>unity</dashboardColorPalette>\n    <dashboardGridLayout>\n%s        <numberOfColumns>12</numberOfColumns>\n'
   '        <rowHeight>36</rowHeight>\n    </dashboardGridLayout>\n    <dashboardType>LoggedInUser</dashboardType>\n    <isGridLayout>true</isGridLayout>\n'
   '    <textColor>#000000</textColor>\n    <title>Camosy Pipeline Review</title>\n    <titleColor>#000000</titleColor>\n    <titleSize>12</titleSize>\n'
   '</Dashboard>\n' % (NS, ''.join(components)))

# The Win/Loss report filtered on a "Lost" stage the Camosy process doesn't have; its lost stage is Closed Lost
p = os.path.join(P, 'reports/unfiled$public/WinLoss_Ratio_ijV.report'); t = rd(p)
wr(p, t.replace('<value>Awarded,Lost</value>', '<value>Awarded,Closed Lost</value>'))

# ---------------------------------------------------------------- Home page with the dashboard, set in the Camosy app
wr(os.path.join(P, 'flexipages/Camosy_Home.flexipage'),
   '<?xml version="1.0" encoding="UTF-8"?>\n<FlexiPage xmlns="%s">\n    <flexiPageRegions>\n        <itemInstances>\n            <componentInstance>\n'
   '                <componentInstanceProperties>\n                    <name>dashboardName</name>\n                    <value>Camosy_Pipeline_Review</value>\n'
   '                </componentInstanceProperties>\n                <componentInstanceProperties>\n                    <name>hideOnError</name>\n'
   '                    <value>true</value>\n                </componentInstanceProperties>\n                <componentName>desktopDashboards:embeddedDashboard</componentName>\n'
   '                <identifier>desktopDashboards_embeddedDashboard</identifier>\n            </componentInstance>\n        </itemInstances>\n'
   '        <name>main</name>\n        <type>Region</type>\n    </flexiPageRegions>\n    <masterLabel>Camosy Home</masterLabel>\n    <template>\n'
   '        <name>industries_common:homeTemplateOneRegion</name>\n    </template>\n    <type>HomePage</type>\n</FlexiPage>\n' % NS)
p = os.path.join(P, 'applications/Camosy_Archive.app'); t = rd(p)
if '<content>Camosy_Home</content>' not in t:
    t = t.replace('    <tabs>', '    <profileActionOverrides>\n        <actionName>Tab</actionName>\n        <content>Camosy_Home</content>\n'
                  '        <formFactor>Large</formFactor>\n        <pageOrSobjectType>standard-home</pageOrSobjectType>\n        <type>Flexipage</type>\n'
                  '        <profile>Admin</profile>\n    </profileActionOverrides>\n    <tabs>', 1)
wr(p, t)

# ---------------------------------------------------------------- manifest
p = os.path.join(P, 'package.xml'); t = rd(p)
def add_member(t, typ, member):
    m = re.search(r'(<types>\n)((?:\s*<members>[^<]*</members>\n)*)(\s*<name>%s</name>)' % typ, t)
    if m and '<members>%s</members>' % member in m.group(2): return t
    if m:
        mem = sorted(re.findall(r'<members>([^<]*)</members>', m.group(2)) + [member])
        return t[:m.start(2)] + ''.join('        <members>%s</members>\n' % x for x in mem) + t[m.start(3):]
    i = t.index('    <version>')
    return t[:i] + '    <types>\n        <members>%s</members>\n        <name>%s</name>\n    </types>\n' % (member, typ) + t[i:]
for typ, mem in (('Dashboard', 'CamoseyDashboards'), ('Dashboard', 'CamoseyDashboards/Camosy_Pipeline_Review'), ('FlexiPage', 'Camosy_Home')):
    t = add_member(t, typ, mem)
wr(p, t)

# ---------------------------------------------------------------- data: every account and pursuit, no people
def read(name): return list(csv.DictReader(open(os.path.join(A, 'data', name), encoding='utf-8')))
def write(name, cols, rows):
    s = io.StringIO(); w = csv.DictWriter(s, cols, quoting=csv.QUOTE_ALL, lineterminator='\n', extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    wr(os.path.join(D, name), s.getvalue())
acc_cols = list(csv.DictReader(open(os.path.join(D, '01_Account.csv'), encoding='utf-8')).fieldnames)
opp_cols = list(csv.DictReader(open(os.path.join(D, '02_Opportunity.csv'), encoding='utf-8')).fieldnames)
accounts = {r['Id']: r for r in read('accounts.csv') + read('accounts_on_opps.csv')}
opps = read('opportunities.csv')
used = {r['AccountId'] for r in opps}
for r in accounts.values():               # a few accounts were made without a Camosy key; give the ones in use one
    if not r['External_ID__c'] and r['Id'] in used: r['External_ID__c'] = 'CAM-X-' + r['Id'][-6:]
acc_rows = []
for r in accounts.values():
    if not r['External_ID__c']: continue  # not Camosy's (no key, no pursuit on it)
    acc_rows.append(dict(r, BillingStateCode=r['BillingState'], BillingCountryCode='US' if r['BillingCountry'] in ('US', 'USA', 'United States', '') else r['BillingCountry']))
STAGES = {'Identified', 'Qualification', 'Go / No Go Decision', 'RFP Received', 'Estimating', 'Proposal Submitted', 'Awarded', 'Closed Lost'}
opp_rows = []
for r in opps:
    if r['StageName'] not in STAGES: continue
    acc = accounts.get(r['AccountId'])
    if not r['External_ID__c']: r = dict(r, External_ID__c='CAM-X-' + r['Id'][-6:])   # one pursuit was made without a key
    opp_rows.append(dict(r, **{'Account.External_ID__c': acc['External_ID__c'] if acc else ''}))
assert all(r['External_ID__c'] for r in acc_rows + opp_rows), 'every record needs External_ID__c'
write('01_Account.csv', acc_cols, sorted(acc_rows, key=lambda r: r['External_ID__c']))
write('02_Opportunity.csv', opp_cols, sorted(opp_rows, key=lambda r: r['External_ID__c']))
print('Camosy: dashboard (8 components), Camosy Home, %d accounts, %d opportunities' % (len(acc_rows), len(opp_rows)))

#!/usr/bin/env python3
"""Harvests the restorable Max Trans archive into the generic Logistics demo type.

    python3 tools/demo-builder/logistics-harvest/harvest.py

Reads archive/max-trans/restorable/package (the configuration, already cleaned so it deploys into an SDO) and
archive/max-trans/data (the exported records). Writes demo-types/logistics/main, manifest and data. It is a
rename, not a rebuild: the account and lead pages, layouts, reports and dashboards are carried over as built.
README.md, demo.json, demo-script.md and prereq/ in the demo type are written by hand and are left alone.

What changes (decided Nov 16, 2026):
  - "Max Trans" -> Logistics; the app is "RedPoint Logistics". "McLeod Order" -> "TMS Order".
  - Every field, record type, list view, page, report and dashboard gets the RPDemo ending in its API name.
  - Spot quotes get their own Quote record type, layout, page and path, so the org's Quote Layout is untouched.
  - Statuses stay Sent, Countered, Accepted, Rejected. Stages and statuses are added to the org's lists, never replaced.
  - Lusha, Optimus and Seamless leave Lead Source. A Prospecting Tool field on Lead carries generic tool names.
  - Left out: the theme, the Opportunity relabel, lead conversion mapping, the duplicate rule, quote line fields,
    the superseded dashboard, and two account fields left over from another demo.
  - "RFP Pending" is an active Pause Reason. Reports are org-wide, filtered to this demo, with no fixed dates or names.
  - Data: about 25 accounts, with dates stored relative to the load day (day 0 = the Oct 14, 2026 demo day).
The checks at the end fail the run if a Max Trans name survives, an API name is over 40 characters, a file is not
well-formed, or a page, layout, report or permission names a field the demo type does not define.
"""
import csv, datetime, io, json, os, re, shutil, sys
import xml.dom.minidom

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'archive', 'max-trans', 'restorable', 'package')
DATA_SRC = os.path.join(ROOT, 'archive', 'max-trans', 'data')
DEST = os.path.join(ROOT, 'demo-types', 'logistics')
MD = os.path.join(DEST, 'main', 'default')
NS = 'http://soap.sforce.com/2006/04/metadata'
HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'
DEMO_DAY = datetime.date(2026, 10, 14)
PREFIX = 'logistics-'

# ---- 1. What is carried over ----------------------------------------------------------------------------------
SKIP_DIRS = {'LeadConvertSettings', 'brandingSets', 'lightningExperienceThemes', 'duplicateRules', 'profiles',
             'permissionsets', 'standardValueSets'}     # the last three are rebuilt below
SKIP_FILES = {
    'package.xml',
    'objects/QuoteLineItem.object', 'layouts/QuoteLineItem-Quote Line Item Layout.layout',
    'dashboards/MaxTransSalesDashboards/gDGDCYibHDuGYmBsYnUxmNfYYORsBq.dashboard',      # superseded gauge version
}
REPORTS = {     # as-built name -> demo-type name. Reports not listed here are left out.
    'Copy_of_Leads_by_Source_TNH': 'Logistics_Leads_by_Tool_RPDemo',
    'Lead_Prioritization_8k6': 'Logistics_Lead_Prioritization_RPDemo',
    'Leads_Requiring_Followup_hAy': 'Logistics_Leads_Needing_Followup_RPDemo',
    'RFPs_by_Stage_iXf': 'Logistics_RFPs_by_Stage_RPDemo',
    'Spot_Quote_Outcome_PFB': 'Logistics_Spot_Quote_Outcome_RPDemo',
    'Upcoming_RFP_Deadlines_5GY': 'Logistics_RFP_Deadlines_RPDemo',
    'Max_Trans_Quotes_bs2': 'Logistics_Spot_Quote_Win_Rate_RPDemo',
    'McLeod_Company_Trend_oLc': 'Logistics_TMS_Company_Trend_RPDemo',
    'McLeod_Top_Customers_jY5': 'Logistics_TMS_Top_Customers_RPDemo',
    'Active_RFP_Pipeline_3KZ': 'Logistics_Active_RFP_Pipeline_RPDemo',
    'Quotes_This_Week_oOJ': 'Logistics_Quotes_This_Week_RPDemo',
    'Accounts_by_Last_Load_nZG': 'Logistics_Accounts_by_Last_Load_RPDemo',
    'McLeod_Loads_by_Account_54E': 'Logistics_TMS_Loads_by_Account_RPDemo',
}
DROP_FIELDS = {'Account': ['CompanyType__c', 'External_ID_Number__c'], 'Lead': ['Source__c'],
               'McLeod_Order__c': ['External_ID__c']}       # the order's key becomes RPDemo_Key__c
FIELDS = {      # custom fields that get the RPDemo ending
    'Account': ['Account_Priority_Score', 'Current_Month_Gross_Margin', 'Employee_Count', 'Estimated_Annual_Revenue',
                'Lane_Compatibility', 'Last_Load_Date', 'Primary_Commodity', 'Year_to_Date_Gross_Margin'],
    'Lead': ['Days_Since_Last_Contact', 'Employee_Count', 'Estimated_Annual_Revenue', 'Expected_RFP_Date',
             'Lane_Compatibility', 'Pause_Reason', 'Pool_Status', 'Primary_Commodity', 'Priority', 'Priority_Reason',
             'Priority_Score'],
    'Opportunity': ['Bid_Due_Date', 'Days_Since_Proposal_Sent', 'Days_Until_Bid_Due', 'Proposal_Sent_Date'],
    'Quote': ['Estimate_Date', 'Lost_Reason', 'Missed_Reason', 'Quoted_Price', 'Submitted_Date'],
    'McLeod_Order__c': ['Account', 'Cost', 'Destination', 'Margin', 'Margin_Pct', 'Origin', 'Revenue', 'Ship_Date', 'Team'],
}
ALL_FIELDS = sorted({f for fs in FIELDS.values() for f in fs}, key=len, reverse=True)

B0, B1 = r'(?<![A-Za-z0-9_])', r'(?![A-Za-z0-9_])'
TOKENS = [      # API names, longest first where one is the start of another
    ('Max_Trans_Account_Record', 'Logistics_RPDemo'), ('Max_Trans_Contact_Record', 'Logistics_RPDemo'),
    ('Max_Trans_Lead_Record', 'Logistics_RPDemo'), ('Max_Trans_Opportunity_Record', 'Logistics_RPDemo'),
    ('Max_Trans_Account_Compact', 'Logistics_Account_RPDemo'), ('Max_Trans_RFP_Compact', 'Logistics_RFP_RPDemo'),
    ('Max_Trans_Account_Page', 'Logistics_Account_RPDemo'), ('Max_Trans_Lead_Page', 'Logistics_Lead_RPDemo'),
    ('Max_Trans_Home', 'Logistics_Home_RPDemo'), ('Max_Trans_Sales_UtilityBar', 'Logistics_UtilityBar_RPDemo'),
    ('Max_Trans_Sales', 'Logistics_RPDemo'), ('Max_Trans_Archive_Access', 'Logistics_Access_RPDemo'),
    ('Max_Trans_Accounts', 'Logistics_Accounts_RPDemo'), ('Max_Trans_Contacts', 'Logistics_Contacts_RPDemo'),
    ('Max_Trans_Leads', 'Logistics_Leads_RPDemo'), ('Max_Trans_RFPs', 'Logistics_RFPs_RPDemo'),
    ('Max_Trans_Spot_Quotes', 'Logistics_Spot_Quotes_RPDemo'), ('Max_Trans_Lead', 'Logistics_Lead_RPDemo'),
    ('Unclaimed_Leads', 'Logistics_Unclaimed_Leads_RPDemo'), ('Prospect_Pool_Lead', 'Logistics_Prospect_Pool_RPDemo'),
    ('Prospect_Pool', 'Prospect_Pool_RPDemo'), ('New_Spot_Quote', 'New_Spot_Quote_RPDemo'),
    ('MaxTransDemoReports', 'Logistics_Reports_RPDemo'), ('MaxTransSalesDashboards', 'Logistics_Dashboards_RPDemo'),
    ('BtPpjOgltRFEBlWamJokXdBTkzWIxz', 'Logistics_Sales_Overview_RPDemo'),
    ('xrjZXiQbycnkpJZXfSQaFPFNFkKKfu', 'Logistics_Customer_Order_Trends_RPDemo'),
    ('Quotes__c', 'Logistics_Spot_Quotes_RPDemo__c'),                      # the custom report type, as reports name it
    ('McLeod_Orders__r', 'TMS_Orders_RPDemo__r'), ('McLeod_Orders', 'TMS_Orders_RPDemo'),
    ('McLeod_Order__c', 'TMS_Order_RPDemo__c'),
] + list(REPORTS.items())
TOKEN_PATTERNS = [(re.compile(B0 + re.escape(a) + B1), b) for a, b in TOKENS]
FIELD_PATTERNS = [(re.compile(B0 + re.escape(f) + r'__(c|r)' + B1), f + r'_RPDemo__\1') for f in ALL_FIELDS]
LAYOUTS = [
    ('Account-Max Trans Account Record', 'Account-Logistics Account Layout'),
    ('Contact-Max Trans Contact Record', 'Contact-Logistics Contact Layout'),
    ('Lead-Max Trans Lead Record', 'Lead-Logistics Lead Layout'),
    ('Opportunity-Max Trans Opportunity Record', 'Opportunity-Logistics RFP Layout'),
    ('McLeod_Order__c-McLeod Order Layout', 'TMS_Order_RPDemo__c-TMS Order Layout'),
    ('Quote-Quote Layout', 'Quote-Logistics Spot Quote Layout'),
]
TEXT = [        # visible wording, applied after the API names
    ('>Max Trans RFP<', '>Logistics_RFP_RPDemo<'),                          # the sales process
    ('<label>Max Trans Account Record</label>', '<label>Logistics Account</label>'),
    ('<label>Max Trans Contact Record</label>', '<label>Logistics Contact</label>'),
    ('<label>Max Trans Lead Record</label>', '<label>Logistics Lead</label>'),
    ('<label>Max Trans Opportunity Record</label>', '<label>Logistics RFP</label>'),
    ('<name>Max Trans Sales Dashboards</name>', '<name>Logistics Dashboards</name>'),
    ('<name>Max Trans Demo Reports</name>', '<name>Logistics Reports</name>'),
    ('<name>Max Trans Quotes</name>', '<name>Spot Quote Win Rate</name>'),
    ('<masterLabel>Max Trans Account Page</masterLabel>', '<masterLabel>Logistics Account (RPDemo)</masterLabel>'),
    ('<masterLabel>Max Trans Lead Page</masterLabel>', '<masterLabel>Logistics Lead (RPDemo)</masterLabel>'),
    ('<masterLabel>Max Trans Home</masterLabel>', '<masterLabel>Logistics Home (RPDemo)</masterLabel>'),
    ('<masterLabel>Max Trans Sales UtilityBar</masterLabel>', '<masterLabel>Logistics UtilityBar (RPDemo)</masterLabel>'),
    ('<description>SDO Homepage - Sales App Default</description>', '<description>Logistics home: the sales overview dashboard.</description>'),
    ('<title>2026 year to date</title>', '<title>All loads to date</title>'),
    ('McLeod Order Name', 'TMS Order Name'), ('McLeod Orders', 'TMS Orders'), ('McLeod Order', 'TMS Order'),
    ('McLeod', 'TMS'), ('Max Trans', 'Logistics'),
]


def rename(s):
    for a, b in LAYOUTS:
        s = s.replace(a, b)
    for pat, new in TOKEN_PATTERNS:
        s = pat.sub(new, s)
    for pat, new in FIELD_PATTERNS:
        s = pat.sub(new, s)
    for a, b in TEXT:
        s = s.replace(a, b)
    return s


def write(rel, text):
    p = os.path.join(MD, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text if text.endswith('\n') else text + '\n')


def wrap(tag, inner):
    return f'{HEAD}<{tag} xmlns="{NS}">\n{inner.rstrip()}\n</{tag}>\n'


def block(tag, body):
    """An element of a metadata file, one level in. body lines are given without indentation."""
    return f'    <{tag}>\n' + ''.join(f'        {ln}\n' for ln in body) + f'    </{tag}>\n'


def cut(text, pattern, what, count=1, flags=re.S):
    out, n = re.subn(pattern, '', text, flags=flags)
    if n != count:
        sys.exit(f'HARVEST STOPPED: expected to remove {count} x {what}, found {n}. The source has changed; update harvest.py.')
    return out


def swap(text, old, new, what=None, count=1):
    if text.count(old) != count:
        sys.exit(f'HARVEST STOPPED: expected {count} x {what or old[:60]!r}, found {text.count(old)}. The source has changed; update harvest.py.')
    return text.replace(old, new)


# ---- 2. Objects: one file in the archive becomes one file per field, record type, list view... ------------------
CHILD = {'fields': ('fields', 'CustomField', 'field'), 'recordTypes': ('recordTypes', 'RecordType', 'recordType'),
         'listViews': ('listViews', 'ListView', 'listView'), 'compactLayouts': ('compactLayouts', 'CompactLayout', 'compactLayout'),
         'webLinks': ('webLinks', 'WebLink', 'webLink'), 'businessProcesses': ('businessProcesses', 'BusinessProcess', 'businessProcess')}


def split_object(text):
    """Returns (top-level lines, [(kind, fullName, inner text)])."""
    lines = text.rstrip('\n').split('\n')[2:-1]
    top, kids, cur = [], [], None
    for ln in lines:
        if cur is None:
            m = re.match(r'^    <(' + '|'.join(CHILD) + r')>$', ln)
            if m:
                cur = (m.group(1), [])
            else:
                top.append(ln)
        elif ln == f'    </{cur[0]}>':
            inner = '\n'.join(cur[1]) + '\n'
            kids.append((cur[0], re.search(r'<fullName>([^<]*)</fullName>', inner).group(1), inner))
            cur = None
        else:
            cur[1].append(ln[4:] if ln.startswith('    ') else ln)
    return top, kids


def picklist(name, values, default=None):
    out = [f'    <picklistValues>\n        <picklist>{name}</picklist>\n']
    for v in values:
        out.append(f'        <values>\n            <fullName>{esc(v)}</fullName>\n            <default>{"true" if v == default else "false"}</default>\n        </values>\n')
    return ''.join(out) + '    </picklistValues>\n'


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


TOOLS = {'Seamless': 'AI Prospecting Tool', 'Lusha': 'Contact Database', 'Optimus': 'Purchased List'}
TOOL_FIELD = '''    <fullName>Prospecting_Tool_RPDemo__c</fullName>
    <description>Where the rep found this prospect. Kept off Lead Source so the org's own source list stays as it is.</description>
    <externalId>false</externalId>
    <label>Prospecting Tool</label>
    <required>false</required>
    <trackFeedHistory>false</trackFeedHistory>
    <type>Picklist</type>
    <valueSet>
        <restricted>true</restricted>
        <valueSetDefinition>
            <sorted>false</sorted>
''' + ''.join(f'            <value>\n                <fullName>{v}</fullName>\n                <default>false</default>\n                <label>{v}</label>\n            </value>\n'
              for v in TOOLS.values()) + '''        </valueSetDefinition>
    </valueSet>
'''
KEY_FIELD = '''    <fullName>RPDemo_Key__c</fullName>
    <caseSensitive>false</caseSensitive>
    <externalId>true</externalId>
    <label>RPDemo Key</label>
    <length>100</length>
    <required>false</required>
    <type>Text</type>
    <unique>true</unique>
'''
QUOTE_STATUSES = ['Sent', 'Countered', 'Accepted', 'Rejected']
QUOTE_RT = ('''    <fullName>Logistics_Spot_Quote_RPDemo</fullName>
    <active>true</active>
    <description>Spot quotes: a price for one load, attached straight to the account with no opportunity.</description>
    <label>Logistics Spot Quote</label>
''' + picklist('Lost_Reason_RPDemo__c', ['Capacity', 'Competitor', 'No Response', 'Price'])
            + picklist('Missed_Reason_RPDemo__c', ['Customer Deadline Passed', 'Request Overlooked', 'Response Delayed'])
            + picklist('Status', sorted(QUOTE_STATUSES), default='Sent'))
QUOTE_LIST = '''    <fullName>Logistics_Spot_Quotes_RPDemo</fullName>
    <columns>QUOTE.QUOTENUMBER</columns>
    <columns>QUOTE.NAME</columns>
    <columns>QUOTE.STATUS</columns>
    <columns>Quoted_Price_RPDemo__c</columns>
    <columns>Estimate_Date_RPDemo__c</columns>
    <columns>Lost_Reason_RPDemo__c</columns>
    <filterScope>Everything</filterScope>
    <filters>
        <field>QUOTE.RECORDTYPE</field>
        <operation>equals</operation>
        <value>Quote.Logistics_Spot_Quote_RPDemo</value>
    </filters>
    <label>Logistics Spot Quotes</label>
'''
defined = {}        # object -> set of custom field names the demo type defines (for the checks)


def do_object(rel, text):
    obj = os.path.basename(rel)[:-len('.object')]
    top, kids = split_object(text)
    out_obj = rename(obj)
    kept = []
    for kind, name, inner in kids:
        if kind == 'fields' and name in DROP_FIELDS.get(obj, []):
            continue
        inner = rename(inner)
        name = re.search(r'<fullName>([^<]*)</fullName>', inner).group(1)
        if obj == 'Account' and kind == 'recordTypes':
            inner = cut(inner, r'    <picklistValues>\n        <picklist>CompanyType__c</picklist>.*?    </picklistValues>\n', 'CompanyType on the account record type')
        if obj == 'Contact' and kind == 'recordTypes':
            # Buyer attributes, gender identity and pronouns are not in every SDO: only the two lists every org has stay.
            for p in ('BuyerAttributes', 'GenderIdentity', 'Pronouns'):
                inner = cut(inner, rf'    <picklistValues>\n        <picklist>{p}</picklist>.*?    </picklistValues>\n', f'{p} on the contact record type')
        if obj == 'Account' and kind == 'recordTypes':
            for tool in TOOLS:          # the three tools were Account Source values too
                inner = cut(inner, rf'        <values>\n            <fullName>{tool}</fullName>\n            <default>false</default>\n        </values>\n', f'{tool} in the account record type')
        if obj == 'Lead' and kind == 'recordTypes':
            # As built the record type offered one Lead Source and no "RFP Pending": it gets the usual sources and every pause reason.
            inner = cut(inner, r'    <picklistValues>\n        <picklist>LeadSource</picklist>.*?    </picklistValues>\n', 'Lead Source on the lead record type')
            inner = cut(inner, r'    <picklistValues>\n        <picklist>Pause_Reason_RPDemo__c</picklist>.*?    </picklistValues>\n', 'Pause Reason on the lead record type')
            inner = (inner.rstrip('\n') + '\n' + picklist('LeadSource', ['Cold Call', 'Inbound Call', 'Partner', 'Referral', 'Website'])
                     + picklist('Pause_Reason_RPDemo__c', ['Call Back Later', 'No Response', 'Not Interested', 'RFP Pending', 'Rep Left Company', 'Seasonal'])
                     + picklist('Prospecting_Tool_RPDemo__c', sorted(TOOLS.values())))
        if obj == 'Lead' and name == 'Priority_RPDemo__c':
            # As built this was a badge image that never existed in the org. It now reads High, Medium or Low from the score.
            inner = swap(inner, '<formula>TEXT(Rating)</formula>',
                         '<formula>IF(Priority_Score_RPDemo__c &gt;= 60, &quot;High&quot;, IF(Priority_Score_RPDemo__c &gt;= 35, &quot;Medium&quot;, &quot;Low&quot;))</formula>')
        if obj == 'Lead' and name == 'Pause_Reason_RPDemo__c':
            inner = cut(inner, r'\n\s*<isActive>false</isActive>', 'the inactive flag on RFP Pending')
        if obj == 'Quote' and kind == 'listViews':
            inner = QUOTE_LIST
        if kind == 'webLinks' and obj == 'Quote':
            inner = swap(inner, 'Estimate_Date_RPDemo__c={!TEXT(TODAY())}', 'Estimate_Date_RPDemo__c={!TEXT(TODAY())}')
        if kind == 'webLinks' and obj == 'Account':
            # The button on the account also starts the quote as Sent, dated today, like the one on the Quotes list.
            inner = swap(inner, 'defaultFieldValues=QuoteAccountId={!Account.Id}',
                         'defaultFieldValues=QuoteAccountId={!Account.Id},Status=Sent,Estimate_Date_RPDemo__c={!TEXT(TODAY())}')
        kept.append((kind, name, inner))
    if obj == 'Lead':
        kept.append(('fields', 'Prospecting_Tool_RPDemo__c', TOOL_FIELD))
    if obj == 'Quote':
        kept.append(('recordTypes', 'Logistics_Spot_Quote_RPDemo', QUOTE_RT))
    if obj == 'McLeod_Order__c':
        kept.append(('fields', 'RPDemo_Key__c', KEY_FIELD))
    for kind, name, inner in kept:
        folder, tag, suffix = CHILD[kind]
        write(f'objects/{out_obj}/{folder}/{name}.{suffix}-meta.xml', wrap(tag, inner))
        if kind == 'fields':
            defined.setdefault(out_obj, set()).add(name)
    if obj.endswith('__c'):
        body = rename('\n'.join(top))
        body = swap(body, '    <enableActivities>', '    <description>One load moved for a customer, as it comes from the transportation management system (TMS): revenue, cost and margin.</description>\n    <enableActivities>')
        write(f'objects/{out_obj}/{out_obj}.object-meta.xml', wrap('CustomObject', body))


# ---- 3. Everything else ---------------------------------------------------------------------------------------
LEAD_FILTER = block('filter', ['<criteriaItems>', '    <column>RECORDTYPE</column>', '    <columnToColumn>false</columnToColumn>',
                               '    <isUnlocked>true</isUnlocked>', '    <operator>equals</operator>',
                               '    <value>Lead.Logistics_RPDemo</value>', '</criteriaItems>',
                               '<criteriaItems>', '    <column>CONVERTED</column>', '    <columnToColumn>false</columnToColumn>',
                               '    <isUnlocked>true</isUnlocked>', '    <operator>equals</operator>', '    <value>0</value>',
                               '</criteriaItems>', '<language>en_US</language>'])
def criterion(column, operator, value):
    return ['<criteriaItems>', f'    <column>{column}</column>', '    <columnToColumn>false</columnToColumn>', '    <isUnlocked>true</isUnlocked>',
            f'    <operator>{operator}</operator>', f'    <value>{value}</value>', '</criteriaItems>']


QUOTE_RT_CRITERION = ''.join(f'        {ln}\n' for ln in criterion('Quote$QuoteAccount.RecordType', 'equals', 'Account.Logistics_RPDemo'))
QUOTE_FILTER = block('filter', criterion('Quote$QuoteAccount.RecordType', 'equals', 'Account.Logistics_RPDemo') + ['<language>en_US</language>'])
ACCOUNT_FILTER = block('filter', criterion('Account.Last_Load_Date_RPDemo__c', 'notEqual', '') + ['<language>en_US</language>'])
TOOL_FILTER = LEAD_FILTER.replace('        <language>en_US</language>\n    </filter>\n', '''        <criteriaItems>
            <column>Lead.Prospecting_Tool_RPDemo__c</column>
            <columnToColumn>false</columnToColumn>
            <isUnlocked>true</isUnlocked>
            <operator>notEqual</operator>
            <value></value>
        </criteriaItems>
        <language>en_US</language>
    </filter>
''')
FIVE_NAMES = 'Great Lakes Bar &amp; Steel,Hoosier Auto Components,Ozark Fresh Foods,Bluewater Beverage Group,Midwest Coil Processing'


def do_report(name, text):
    text = rename(text)
    # No fixed dates: a window that started on a calendar date becomes "all time".
    text = re.sub(r'\n\s*<(startDate|endDate)>[^<]*</\1>', '', text)
    # Org-wide, not "my records": whoever installs the demo sees the same numbers.
    text = text.replace('<scope>user</scope>', '<scope>org</scope>' if '<reportType>LeadList</reportType>' in text else '<scope>organization</scope>')
    # No hard-coded customer names.
    if FIVE_NAMES in text:
        text = cut(text, r'    <filter>\n(?:(?!</filter>).)*?' + re.escape(FIVE_NAMES) + r'.*?    </filter>\n', 'the five-customer filter')
    if name in ('Copy_of_Leads_by_Source_TNH', 'Lead_Prioritization_8k6', 'Leads_Requiring_Followup_hAy'):
        if '<filter>' in text:
            sys.exit(f'HARVEST STOPPED: {name} already has a filter; update harvest.py.')
        text = swap(text, '    <format>', (TOOL_FILTER if name.startswith('Copy_of') else LEAD_FILTER) + '    <format>')
    # Every report shows this demo's records only, whatever else the org holds.
    if name in ('Accounts_by_Last_Load_nZG', 'Quotes_This_Week_oOJ'):
        if '<filter>' in text:
            sys.exit(f'HARVEST STOPPED: {name} still has a filter; update harvest.py.')
        text = swap(text, '    <format>', (ACCOUNT_FILTER if name.startswith('Accounts') else QUOTE_FILTER) + '    <format>')
    if name == 'Max_Trans_Quotes_bs2':
        text = swap(text, '    <filter>\n', '    <filter>\n' + QUOTE_RT_CRITERION)
    if name == 'Copy_of_Leads_by_Source_TNH':
        text = swap(text, '<field>LEAD_SOURCE</field>', '<field>Lead.Prospecting_Tool_RPDemo__c</field>')
        text = swap(text, '<name>Leads by Source</name>', '<name>Leads by Prospecting Tool</name>')
    return text


def do_dashboard(text):
    text = rename(text)
    if 'Logistics_Leads_by_Tool_RPDemo' in text:
        text = swap(text, '<groupingColumn>LEAD_SOURCE</groupingColumn>', '<groupingColumn>Lead.Prospecting_Tool_RPDemo__c</groupingColumn>')
        text = swap(text, '<header>Leads by Source</header>', '<header>Leads by Prospecting Tool</header>')
        text = swap(text, '<header>Spot Quote Conversion Rate (YTD)</header>', '<header>Spot Quote Win Rate (YTD)</header>')
    # Bars of customers or prospecting tools read best biggest first. Months, stages and statuses keep their order.
    def by_value(m):
        c = m.group(0)
        if '<componentType>Bar</componentType>' in c and re.search(r'<header>[^<]*(by Customer|by Prospecting Tool)</header>', c):
            c = c.replace('<sortBy>RowLabelAscending</sortBy>', '<sortBy>RowValueDescending</sortBy>')
        return c
    text = re.sub(r'<dashboardComponent>.*?</dashboardComponent>', by_value, text, flags=re.S)
    return text


def do_app(text):
    text = rename(text)
    text = cut(text, r'    <profileActionOverrides>.*?    </profileActionOverrides>\n', 'record-type page assignments in the app', count=2)
    # Pages are the app's defaults: inside RedPoint Logistics every account, lead and quote opens on the demo's page.
    pages = ''.join(block('actionOverrides', ['<actionName>View</actionName>', f'<content>{page}</content>', '<formFactor>Large</formFactor>',
                                              '<skipRecordTypeSelect>false</skipRecordTypeSelect>', '<type>Flexipage</type>',
                                              f'<pageOrSobjectType>{obj}</pageOrSobjectType>'])
                    for obj, page in (('Account', 'Logistics_Account_RPDemo'), ('Lead', 'Logistics_Lead_RPDemo'), ('Quote', 'Logistics_Quote_RPDemo')))
    text = swap(text, '    <brand>', pages + '    <brand>')
    # Also assign each page to the demo's own record type for System Administrators, as every other demo type does.
    # The app default alone was not enough: in build-sdo the Logistics accounts opened on the SDO's generic page.
    by_rt = ''.join(block('profileActionOverrides', ['<actionName>View</actionName>', f'<content>{page}</content>', '<formFactor>Large</formFactor>',
                                                     f'<pageOrSobjectType>{obj}</pageOrSobjectType>', f'<recordType>{obj}.{rt}</recordType>',
                                                     '<type>Flexipage</type>', '<profile>Admin</profile>'])
                    for obj, page, rt in (('Account', 'Logistics_Account_RPDemo', 'Logistics_RPDemo'), ('Lead', 'Logistics_Lead_RPDemo', 'Logistics_RPDemo'),
                                          ('Quote', 'Logistics_Quote_RPDemo', 'Logistics_Spot_Quote_RPDemo')))
    text = swap(text, '    <tabs>standard-home</tabs>', by_rt + '    <tabs>standard-home</tabs>')
    text = swap(text, '<headerColor>#0070D2</headerColor>', '<headerColor>#1B5E7B</headerColor>')
    text = swap(text, '    <formFactors>Small</formFactors>', '    <description>RedPoint demo: freight brokerage and logistics sales. Prospect pool, spot quotes, RFPs and customer load history.</description>\n    <formFactors>Small</formFactors>')
    return swap(text, '<label>Logistics Sales</label>', '<label>RedPoint Logistics</label>')


def field_item(api, ident):
    return ('        <itemInstances>\n            <fieldInstance>\n                <fieldInstanceProperties>\n                    <name>uiBehavior</name>\n'
            '                    <value>none</value>\n                </fieldInstanceProperties>\n'
            f'                <fieldItem>Record.{api}</fieldItem>\n                <identifier>{ident}</identifier>\n            </fieldInstance>\n        </itemInstances>\n')


def do_flexipage(name, text):
    text = rename(text)
    # Opportunity keeps its name in a demo type (conventions.md); Max Trans labeled its related list for the relabel.
    text = text.replace('<value>Requests for Proposal</value>', '<value>Opportunities</value>')
    if name == 'Max_Trans_Lead_Page':
        # Prospecting Tool sits under Pause Reason, in Prospect Management.
        anchor = '                <fieldItem>Record.Pause_Reason_RPDemo__c</fieldItem>\n                <identifier>RecordPause_Reason_cField</identifier>\n            </fieldInstance>\n        </itemInstances>\n'
        text = swap(text, anchor, anchor + field_item('Prospecting_Tool_RPDemo__c', 'RecordProspecting_Tool_RPDemo_cField'), 'the Pause Reason field on the lead page')
    return text


QUOTE_PAGE = wrap('FlexiPage', '''    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>collapsed</name>
                    <value>false</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>enableActionsConfiguration</name>
                    <value>false</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>hideChatterActions</name>
                    <value>false</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>numVisibleActions</name>
                    <value>3</value>
                </componentInstanceProperties>
                <componentName>force:highlightsPanel</componentName>
                <identifier>force_highlightsPanel</identifier>
            </componentInstance>
        </itemInstances>
        <name>header</name>
        <type>Region</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>hideUpdateButton</name>
                    <value>false</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>variant</name>
                    <value>linear</value>
                </componentInstanceProperties>
                <componentName>runtime_sales_pathassistant:pathAssistant</componentName>
                <identifier>runtime_sales_pathassistant_pathAssistant</identifier>
            </componentInstance>
        </itemInstances>
        <name>subheader</name>
        <type>Region</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentName>force:detailPanel</componentName>
                <identifier>force_detailPanel</identifier>
            </componentInstance>
        </itemInstances>
        <name>Facet-l-detail</name>
        <type>Facet</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentName>force:relatedListContainer</componentName>
                <identifier>force_relatedListContainer</identifier>
            </componentInstance>
        </itemInstances>
        <name>Facet-l-related</name>
        <type>Facet</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>active</name>
                    <value>true</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>body</name>
                    <value>Facet-l-detail</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>title</name>
                    <value>Standard.Tab.detail</value>
                </componentInstanceProperties>
                <componentName>flexipage:tab</componentName>
                <identifier>detailTab</identifier>
            </componentInstance>
        </itemInstances>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>body</name>
                    <value>Facet-l-related</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>title</name>
                    <value>Standard.Tab.relatedLists</value>
                </componentInstanceProperties>
                <componentName>flexipage:tab</componentName>
                <identifier>relatedListsTab</identifier>
            </componentInstance>
        </itemInstances>
        <name>Facet-l-tabs</name>
        <type>Facet</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>tabs</name>
                    <value>Facet-l-tabs</value>
                </componentInstanceProperties>
                <componentName>flexipage:tabset</componentName>
                <identifier>flexipage_tabset</identifier>
            </componentInstance>
        </itemInstances>
        <name>main</name>
        <type>Region</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>showLegacyActivityComposer</name>
                    <value>false</value>
                </componentInstanceProperties>
                <componentName>runtime_sales_activities:activityPanel</componentName>
                <identifier>runtime_sales_activities_activityPanel</identifier>
            </componentInstance>
        </itemInstances>
        <name>Facet-l-activity</name>
        <type>Facet</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>active</name>
                    <value>true</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>body</name>
                    <value>Facet-l-activity</value>
                </componentInstanceProperties>
                <componentInstanceProperties>
                    <name>title</name>
                    <value>Standard.Tab.activity</value>
                </componentInstanceProperties>
                <componentName>flexipage:tab</componentName>
                <identifier>activityTab</identifier>
            </componentInstance>
        </itemInstances>
        <name>Facet-l-sidetabs</name>
        <type>Facet</type>
    </flexiPageRegions>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>tabs</name>
                    <value>Facet-l-sidetabs</value>
                </componentInstanceProperties>
                <componentName>flexipage:tabset</componentName>
                <identifier>flexipage_tabset2</identifier>
            </componentInstance>
        </itemInstances>
        <name>sidebar</name>
        <type>Region</type>
    </flexiPageRegions>
    <masterLabel>Logistics Spot Quote (RPDemo)</masterLabel>
    <sobjectType>Quote</sobjectType>
    <template>
        <name>flexipage:recordHomeWithSubheaderTemplateDesktop</name>
    </template>
    <type>RecordPage</type>''')

QUOTE_PATH = wrap('PathAssistant', '''    <active>true</active>
    <entityName>Quote</entityName>
    <fieldName>Status</fieldName>
    <masterLabel>Logistics Spot Quote (RPDemo)</masterLabel>
    <pathAssistantSteps>
        <fieldNames>Quoted_Price_RPDemo__c</fieldNames>
        <fieldNames>Estimate_Date_RPDemo__c</fieldNames>
        <info>&lt;p&gt;The price is with the customer. Follow up the same day: most spot loads are awarded within hours.&lt;/p&gt;</info>
        <picklistValueName>Sent</picklistValueName>
    </pathAssistantSteps>
    <pathAssistantSteps>
        <fieldNames>Quoted_Price_RPDemo__c</fieldNames>
        <info>&lt;p&gt;The customer came back with a number. Update the price if you move, then accept or reject.&lt;/p&gt;</info>
        <picklistValueName>Countered</picklistValueName>
    </pathAssistantSteps>
    <pathAssistantSteps>
        <fieldNames>Lost_Reason_RPDemo__c</fieldNames>
        <info>&lt;p&gt;Record why it was lost. Price and capacity losses drive the spot quote outcome report.&lt;/p&gt;</info>
        <picklistValueName>Rejected</picklistValueName>
    </pathAssistantSteps>
    <recordTypeName>Logistics_Spot_Quote_RPDemo</recordTypeName>''')


def stage(name, prob, closed=False, won=False, cat='Pipeline'):
    return block('standardValue', [f'<fullName>{name}</fullName>', '<default>false</default>', f'<label>{name}</label>',
                                   f'<closed>{str(closed).lower()}</closed>', f'<forecastCategory>{cat}</forecastCategory>',
                                   f'<probability>{prob}</probability>', f'<won>{str(won).lower()}</won>'])


def quote_status(name, default=False, email=False):
    return block('standardValue', [f'<fullName>{name}</fullName>', f'<default>{str(default).lower()}</default>', f'<label>{name}</label>',
                                   f'<allowEmail>{str(email).lower()}</allowEmail>'])


def perm(field, editable=True):
    return block('fieldPermissions', [f'<editable>{str(editable).lower()}</editable>', f'<field>{field}</field>', '<readable>true</readable>'])


def do_permission_set():
    src = open(os.path.join(SRC, 'permissionsets', 'Max_Trans_Archive_Access.permissionset'), encoding='utf-8').read()
    fields = []
    for m in re.finditer(r'<fieldPermissions>\s*<editable>(true|false)</editable>\s*<field>([^<]*)</field>', src):
        obj, f = m.group(2).split('.')
        if f in DROP_FIELDS.get(obj, []) or obj == 'QuoteLineItem':
            continue
        fields.append((rename(m.group(2)), m.group(1) == 'true'))
    fields += [('Lead.Prospecting_Tool_RPDemo__c', True)]
    fields += [(f'{o}.RPDemo_Key__c', True) for o in ('Account', 'Contact', 'Lead', 'Opportunity', 'Quote', 'Task', 'Event', 'TMS_Order_RPDemo__c')]
    objects = ''.join(block('objectPermissions', [f'<allowCreate>{c}</allowCreate>', f'<allowDelete>{c}</allowDelete>', f'<allowEdit>{c}</allowEdit>',
                                                  '<allowRead>true</allowRead>', '<modifyAllRecords>false</modifyAllRecords>', f'<object>{o}</object>',
                                                  '<viewAllRecords>false</viewAllRecords>'])
                      for o, c in (('Account', 'false'), ('Contact', 'false'), ('TMS_Order_RPDemo__c', 'true')))
    rts = ''.join(block('recordTypeVisibilities', [f'<recordType>{rt}</recordType>', '<visible>true</visible>'])
                  for rt in ('Account.Logistics_RPDemo', 'Contact.Logistics_RPDemo', 'Lead.Logistics_RPDemo', 'Opportunity.Logistics_RPDemo',
                             'Quote.Logistics_Spot_Quote_RPDemo'))
    body = (block('applicationVisibilities', ['<application>Logistics_RPDemo</application>', '<visible>true</visible>'])
            + '    <description>Access to the Logistics demo: app, fields, record types and TMS Orders (RPDemo).</description>\n'
            + ''.join(perm(f, e) for f, e in sorted(fields))
            + '    <hasActivationRequired>false</hasActivationRequired>\n    <label>Logistics Access (RPDemo)</label>\n'
            + objects + rts
            + block('tabSettings', ['<tab>TMS_Order_RPDemo__c</tab>', '<visibility>Visible</visibility>']))
    write('permissionsets/Logistics_Access_RPDemo.permissionset-meta.xml', wrap('PermissionSet', body))


def do_profile():
    layouts = [('Account-Logistics Account Layout', 'Account.Logistics_RPDemo'), ('Contact-Logistics Contact Layout', 'Contact.Logistics_RPDemo'),
               ('Lead-Logistics Lead Layout', 'Lead.Logistics_RPDemo'), ('Opportunity-Logistics RFP Layout', 'Opportunity.Logistics_RPDemo'),
               ('Quote-Logistics Spot Quote Layout', 'Quote.Logistics_Spot_Quote_RPDemo'), ('TMS_Order_RPDemo__c-TMS Order Layout', None)]
    body = ''.join(block('layoutAssignments', [f'<layout>{l}</layout>'] + ([f'<recordType>{rt}</recordType>'] if rt else [])) for l, rt in layouts)
    # Spot quotes are the default Quote record type, so the New Spot Quote button creates one without asking.
    for rt, default in (('Account.Logistics_RPDemo', 'false'), ('Contact.Logistics_RPDemo', 'false'), ('Lead.Logistics_RPDemo', 'false'),
                        ('Opportunity.Logistics_RPDemo', 'false'), ('Quote.Logistics_Spot_Quote_RPDemo', 'true')):
        body += block('recordTypeVisibilities', [f'<default>{default}</default>', f'<recordType>{rt}</recordType>', '<visible>true</visible>'])
    write('profiles/Admin.profile-meta.xml', wrap('Profile', body))


def do_layout(name, text):
    for obj, drops in DROP_FIELDS.items():
        for f in drops:
            if obj == 'McLeod_Order__c':
                continue
            text = re.sub(r'\n\s*<layoutItems>\s*<behavior>[^<]*</behavior>\s*<field>' + re.escape(f) + r'</field>\s*</layoutItems>', '', text)
    if name.startswith('McLeod_Order__c'):
        text = swap(text, '<field>External_ID__c</field>', '<field>RPDemo_Key__c</field>')
    if name.startswith('Account-'):
        # Tier is an SDO field, not part of this demo.
        text = cut(text, r'\n\s*<layoutItems>\s*<behavior>[^<]*</behavior>\s*<field>Tier__c</field>\s*</layoutItems>', 'Tier on the account layout')
    if name.startswith('Quote-'):
        # The quote line fields are not part of this demo, so the Quote Lines list shows its standard columns.
        for f in ('Origin__c', 'Destination__c', 'Equipment__c', 'Pickup_Date__c'):
            text = swap(text, f'        <fields>{f}</fields>\n', '')
    text = rename(text)
    if name.startswith('Lead-'):
        anchor = '            <layoutItems>\n                <behavior>Edit</behavior>\n                <field>LeadSource</field>\n            </layoutItems>\n'
        text = swap(text, anchor, anchor + '            <layoutItems>\n                <behavior>Edit</behavior>\n                <field>Prospecting_Tool_RPDemo__c</field>\n            </layoutItems>\n', 'Lead Source on the lead layout')
    return text


def configuration():
    for base, dirs, files in os.walk(SRC):
        for f in sorted(files):
            rel = os.path.relpath(os.path.join(base, f), SRC).replace(os.sep, '/')
            top = rel.split('/')[0]
            if top in SKIP_DIRS or rel in SKIP_FILES:
                continue
            text = open(os.path.join(SRC, rel), encoding='utf-8').read().replace('\r\n', '\n')
            stem = f.rsplit('.', 1)[0]
            if top == 'objects':
                do_object(rel, text)
            elif top == 'reports':
                if f.endswith('-meta.xml'):
                    write('reports/Logistics_Reports_RPDemo.reportFolder-meta.xml', rename(text))
                elif stem in REPORTS:
                    write(f'reports/Logistics_Reports_RPDemo/{REPORTS[stem]}.report-meta.xml', do_report(stem, text))
            elif top == 'dashboards':
                if f.endswith('-meta.xml'):
                    write('dashboards/Logistics_Dashboards_RPDemo.dashboardFolder-meta.xml', rename(text))
                else:
                    write(f'dashboards/Logistics_Dashboards_RPDemo/{rename(stem)}.dashboard-meta.xml', do_dashboard(text))
            elif top == 'applications':
                write('applications/Logistics_RPDemo.app-meta.xml', do_app(text))
            elif top == 'flexipages':
                write(f'flexipages/{rename(stem)}.flexipage-meta.xml', do_flexipage(stem, text))
            elif top == 'layouts':
                write(f'layouts/{rename(stem)}.layout-meta.xml', do_layout(stem, text))
            elif top == 'queues':
                # Decided Nov 17: every internal user is a member, so any rep login can claim from the pool.
                q = swap(rename(text), '    <queueSobject>', '    <queueMembers>\n        <publicGroups>\n            <publicGroup>AllInternalUsers</publicGroup>\n        </publicGroups>\n    </queueMembers>\n    <queueSobject>')
                write(f'queues/{rename(stem)}.queue-meta.xml', q)
            elif top == 'tabs':
                write(f'tabs/{rename(stem)}.tab-meta.xml', rename(text))
            elif top == 'reportTypes':
                text = rename(text)
                text = swap(text, '<description>Quotes</description>', '<description>Spot quotes with the account they were quoted to (quotes that have no opportunity).</description>')
                text = swap(text, '<label>Quotes</label>', '<label>Logistics Spot Quotes</label>')
                # The SDO's own External ID field on Quote is not part of this demo.
                text = cut(text, r'        <columns>\n            <checkedByDefault>false</checkedByDefault>\n            <field>External_ID__c</field>\n            <table>Quote</table>\n        </columns>\n', 'External ID in the report type')
                write('reportTypes/Logistics_Spot_Quotes_RPDemo.reportType-meta.xml', text)
            else:
                sys.exit(f'HARVEST STOPPED: no rule for {rel}. Add one to harvest.py.')
    write('flexipages/Logistics_Quote_RPDemo.flexipage-meta.xml', QUOTE_PAGE)
    write('pathAssistants/Logistics_Spot_Quote_Path_RPDemo.pathAssistant-meta.xml', QUOTE_PATH)
    # Stages and statuses this demo needs. The installer adds them to the org's own lists; it never replaces a list.
    write('standardValueSets/OpportunityStage.standardValueSet-meta.xml', wrap('StandardValueSet', '    <sorted>false</sorted>\n'
          + stage('RFP Identified', 10) + stage('RFP Received', 20) + stage('Bid Preparation', 40) + stage('Submitted', 60)
          + stage('Closed Won', 100, True, True, 'Closed') + stage('Closed Lost', 0, True, False, 'Omitted')))
    write('standardValueSets/QuoteStatus.standardValueSet-meta.xml', wrap('StandardValueSet', '    <sorted>false</sorted>\n'
          + quote_status('Sent', True) + quote_status('Countered') + quote_status('Accepted', email=True) + quote_status('Rejected', email=True)))
    do_permission_set()
    do_profile()


# ---- 4. The manifest: everything written above, plus the foundation key fields this demo loads by ---------------
TYPES = {'applications': ('CustomApplication', '.app-meta.xml'), 'flexipages': ('FlexiPage', '.flexipage-meta.xml'),
         'layouts': ('Layout', '.layout-meta.xml'), 'pathAssistants': ('PathAssistant', '.pathAssistant-meta.xml'),
         'permissionsets': ('PermissionSet', '.permissionset-meta.xml'), 'profiles': ('Profile', '.profile-meta.xml'),
         'queues': ('Queue', '.queue-meta.xml'), 'reportTypes': ('ReportType', '.reportType-meta.xml'),
         'standardValueSets': ('StandardValueSet', '.standardValueSet-meta.xml'), 'tabs': ('CustomTab', '.tab-meta.xml')}
OBJ_TYPES = {'fields': 'CustomField', 'recordTypes': 'RecordType', 'listViews': 'ListView', 'compactLayouts': 'CompactLayout',
             'webLinks': 'WebLink', 'businessProcesses': 'BusinessProcess'}


def manifest():
    members = {}
    add = lambda t, m: members.setdefault(t, set()).add(m)
    for base, dirs, files in os.walk(MD):
        for f in files:
            parts = os.path.relpath(os.path.join(base, f), MD).replace(os.sep, '/').split('/')
            top = parts[0]
            if top in TYPES:
                add(TYPES[top][0], f[:-len(TYPES[top][1])])
            elif top == 'objects':
                if len(parts) == 3:
                    add('CustomObject', parts[1])
                else:
                    add(OBJ_TYPES[parts[2]], f'{parts[1]}.{f.split(".")[0]}')
            elif top in ('reports', 'dashboards'):
                t = 'Report' if top == 'reports' else 'Dashboard'
                add(t, f.split('.')[0] if len(parts) == 2 else f'{parts[1]}/{f.split(".")[0]}')
            else:
                sys.exit(f'HARVEST STOPPED: no manifest rule for {top}.')
    for o in ('Account', 'Contact', 'Lead', 'Opportunity', 'Quote', 'Activity'):
        add('CustomField', f'{o}.RPDemo_Key__c')
    out = [HEAD.rstrip('\n'), f'<Package xmlns="{NS}">']
    for t in sorted(members):
        out.append('    <types>')
        out += [f'        <members>{esc(m)}</members>' for m in sorted(members[t])]
        out += [f'        <name>{t}</name>', '    </types>']
    out += ['    <version>68.0</version>', '</Package>']
    os.makedirs(os.path.join(DEST, 'manifest'), exist_ok=True)
    with open(os.path.join(DEST, 'manifest', 'package.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out) + '\n')
    return sum(len(v) for v in members.values())


# ---- 5. Data: a slice of the archive's records, keyed, with dates relative to the load day ----------------------
def rows(name):
    with open(os.path.join(DATA_SRC, name), encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def rel_date(v):
    """2026-10-20 -> D+6 ; 2026-10-13T18:00:00.000+0000 -> D-1T18:00:00Z ; blank stays blank."""
    if not v:
        return ''
    d = datetime.date.fromisoformat(v[:10])
    n = (d - DEMO_DAY).days
    out = f'D{"+" if n >= 0 else "-"}{abs(n)}'
    return out + f'T{v[11:19]}Z' if 'T' in v else out


def spread(items, n):
    """n items taken evenly across a list, keeping the first."""
    if len(items) <= n:
        return list(items)
    step = len(items) / n
    return [items[int(i * step)] for i in range(n)]


def save(name, cols, recs):
    os.makedirs(os.path.join(DEST, 'data'), exist_ok=True)
    with open(os.path.join(DEST, 'data', name), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\n')
        w.writerow(cols)
        for r in recs:
            w.writerow([r.get(c, '') for c in cols])
    return len(recs)


HEROES = ['Great Lakes Bar & Steel', 'Hoosier Auto Components', 'Ozark Fresh Foods', 'Bluewater Beverage Group', 'Midwest Coil Processing']
STATE = {'USA': 'US', 'United States': 'US', 'US': 'US', '': ''}


def generic(v):
    """Free text from the archive, with the three tool names swapped for the generic ones."""
    for tool, name in TOOLS.items():
        v = re.sub(r'(^|(?<=[.;:] ))' + tool + r'\b', name, v)                       # at the start of a sentence
        v = re.sub(r'\b' + tool + r'(\.AI)?\b', 'the ' + name[0].lower() + name[1:], v)
    return v


def data():
    acc = [a for a in rows('01_accounts.csv') if a['External_ID__c']]
    opp, quo, tms = rows('04_opportunities.csv'), rows('05_quotes.csv'), rows('07_mcleod_orders.csv')
    busy = {}
    for o in opp: busy[o['AccountId']] = busy.get(o['AccountId'], 0) + 3
    for q in quo: busy[q['QuoteAccountId']] = busy.get(q['QuoteAccountId'], 0) + 1
    for t in tms: busy[t['Account__c']] = busy.get(t['Account__c'], 0) + 0.02
    parents = [a for a in acc if not a['ParentId']]
    heroes = [a for a in parents if a['Name'] in HEROES]
    hero_ids = {a['Id'] for a in heroes}
    rest = sorted((a for a in parents if a['Id'] not in hero_ids), key=lambda a: (-busy.get(a['Id'], 0), a['Name']))
    top = heroes + rest[:13]                                   # 18 customers
    top_ids = {a['Id'] for a in top}
    kids = [a for a in acc if a['ParentId'] in hero_ids]       # the heroes' plants and yards
    a_key = {a['Id']: f'{PREFIX}acc-{i:03d}' for i, a in enumerate(top + kids, 1)}

    def account_row(a):
        return {'RPDemo_Key__c': a_key[a['Id']], 'ParentId@Account': a_key.get(a['ParentId'], ''), 'Name': a['Name'], 'Type': a['Type'],
                'Industry': a['Industry'], 'Phone': a['Phone'], 'Website': a['Website'], 'BillingStreet': a['BillingStreet'],
                'BillingCity': a['BillingCity'], 'BillingStateCode': a['BillingState'], 'BillingPostalCode': a['BillingPostalCode'],
                'BillingCountryCode': STATE.get(a['BillingCountry'], 'US'), 'Description': a['Description'],
                'Primary_Commodity_RPDemo__c': a['Primary_Commodity__c'], 'Lane_Compatibility_RPDemo__c': a['Lane_Compatibility__c'],
                'Estimated_Annual_Revenue_RPDemo__c': a['Estimated_Annual_Revenue__c'], 'Employee_Count_RPDemo__c': a['Employee_Count__c'],
                'Current_Month_Gross_Margin_RPDemo__c': a['Current_Month_Gross_Margin__c'],
                'Year_to_Date_Gross_Margin_RPDemo__c': a['Year_to_Date_Gross_Margin__c'], 'Last_Load_Date_RPDemo__c': rel_date(a['Last_Load_Date__c'])}
    a_cols = ['RPDemo_Key__c', 'Name', 'Type', 'Industry', 'Phone', 'Website', 'BillingStreet', 'BillingCity', 'BillingStateCode',
              'BillingPostalCode', 'BillingCountryCode', 'Description', 'Primary_Commodity_RPDemo__c', 'Lane_Compatibility_RPDemo__c',
              'Estimated_Annual_Revenue_RPDemo__c', 'Employee_Count_RPDemo__c', 'Current_Month_Gross_Margin_RPDemo__c',
              'Year_to_Date_Gross_Margin_RPDemo__c', 'Last_Load_Date_RPDemo__c']
    counts = {'customers': save('01_Account.csv', a_cols, [account_row(a) for a in top]),
              'customer locations': save('02_Account_Location.csv', ['RPDemo_Key__c', 'ParentId@Account'] + a_cols[1:], [account_row(a) for a in kids])}

    con = [c for c in rows('02_contacts.csv') if c['AccountId'] in a_key]
    per = {}
    keep_con = []
    for c in con:                                               # up to three people per account
        per[c['AccountId']] = per.get(c['AccountId'], 0) + 1
        if per[c['AccountId']] <= 3:
            keep_con.append(c)
    c_key = {c['Id']: f'{PREFIX}con-{i:03d}' for i, c in enumerate(keep_con, 1)}
    counts['contacts'] = save('03_Contact.csv', ['RPDemo_Key__c', 'AccountId@Account', 'FirstName', 'LastName', 'Title', 'Email', 'Phone', 'MobilePhone',
                                                 'MailingStreet', 'MailingCity', 'MailingStateCode', 'MailingPostalCode'],
                              [{'RPDemo_Key__c': c_key[c['Id']], 'AccountId@Account': a_key[c['AccountId']], 'FirstName': c['FirstName'],
                                'LastName': c['LastName'], 'Title': c['Title'], 'Email': c['Email'], 'Phone': c['Phone'], 'MobilePhone': c['MobilePhone'],
                                'MailingStreet': c['MailingStreet'], 'MailingCity': c['MailingCity'], 'MailingStateCode': c['MailingState'],
                                'MailingPostalCode': c['MailingPostalCode']} for c in keep_con])

    # Leads: Ashley Owens first, then an even slice of the pool and of the owned leads, one person per email.
    leads = [l for l in rows('03_leads.csv') if l['IsConverted'] != 'true']
    seen, uniq = set(), []
    for l in leads:
        k = (l['Email'].lower() or l['FirstName'] + l['LastName'], l['Company'].lower())
        if k[0] in seen or (l['FirstName'], l['LastName'], l['Company']) in seen:
            continue
        seen.add(k[0]); seen.add((l['FirstName'], l['LastName'], l['Company']))
        uniq.append(l)
    hero_lead = [l for l in uniq if l['FirstName'] == 'Ashley' and l['LastName'] == 'Owens']
    if len(hero_lead) != 1:
        sys.exit('HARVEST STOPPED: Ashley Owens is not in the lead export exactly once.')
    pending = [l for l in uniq if l['Pause_Reason__c'] == 'RFP Pending' and l not in hero_lead]
    pool = [l for l in uniq if l['OwnerId'].startswith('00G') and l not in pending and l not in hero_lead]
    owned = [l for l in uniq if not l['OwnerId'].startswith('00G') and l not in pending and l not in hero_lead]
    keep_lead = hero_lead + spread(pending, 5) + spread(pool, 22) + spread(owned, 32)
    l_key = {l['Id']: f'{PREFIX}lead-{i:03d}' for i, l in enumerate(keep_lead, 1)}
    counts['leads'] = save('04_Lead.csv', ['RPDemo_Key__c', 'OwnerId@Queue', 'FirstName', 'LastName', 'Company', 'Title', 'Email', 'Phone', 'Status',
                                           'LeadSource', 'Prospecting_Tool_RPDemo__c', 'Street', 'City', 'StateCode', 'PostalCode', 'CountryCode',
                                           'Priority_Reason_RPDemo__c', 'Pause_Reason_RPDemo__c', 'Expected_RFP_Date_RPDemo__c',
                                           'Primary_Commodity_RPDemo__c', 'Lane_Compatibility_RPDemo__c', 'Estimated_Annual_Revenue_RPDemo__c',
                                           'Employee_Count_RPDemo__c', 'Description'],
                           [{'RPDemo_Key__c': l_key[l['Id']], 'OwnerId@Queue': 'Prospect_Pool_RPDemo' if l['OwnerId'].startswith('00G') else '',
                             'FirstName': l['FirstName'], 'LastName': l['LastName'], 'Company': l['Company'], 'Title': l['Title'], 'Email': l['Email'],
                             'Phone': l['Phone'], 'Status': l['Status'],
                             'LeadSource': '' if l['LeadSource'] in TOOLS else l['LeadSource'], 'Prospecting_Tool_RPDemo__c': TOOLS.get(l['LeadSource'], ''),
                             'Street': l['Street'], 'City': l['City'], 'StateCode': l['State'], 'PostalCode': l['PostalCode'],
                             'CountryCode': STATE.get(l['Country'], 'US'), 'Priority_Reason_RPDemo__c': generic(l['Priority_Reason__c']),
                             'Pause_Reason_RPDemo__c': l['Pause_Reason__c'], 'Expected_RFP_Date_RPDemo__c': rel_date(l['Expected_RFP_Date__c']),
                             'Primary_Commodity_RPDemo__c': l['Primary_Commodity__c'], 'Lane_Compatibility_RPDemo__c': l['Lane_Compatibility__c'],
                             'Estimated_Annual_Revenue_RPDemo__c': l['Estimated_Annual_Revenue__c'], 'Employee_Count_RPDemo__c': l['Employee_Count__c'],
                             'Description': generic(l['Description'])} for l in keep_lead])

    # RFPs: every one on a hero, then an even slice of the rest, so each stage is represented.
    mine = [o for o in opp if o['AccountId'] in top_ids]
    hero_o = [o for o in mine if o['AccountId'] in hero_ids]
    other_o = sorted((o for o in mine if o['AccountId'] not in hero_ids), key=lambda o: (o['StageName'], o['CloseDate']))
    keep_opp = hero_o + spread(other_o, max(0, 22 - len(hero_o)))
    o_key = {o['Id']: f'{PREFIX}rfp-{i:03d}' for i, o in enumerate(keep_opp, 1)}
    counts['RFPs'] = save('05_Opportunity.csv', ['RPDemo_Key__c', 'AccountId@Account', 'Name', 'StageName', 'Amount', 'CloseDate', 'Type', 'NextStep',
                                                 'Description', 'Bid_Due_Date_RPDemo__c', 'Proposal_Sent_Date_RPDemo__c'],
                          [{'RPDemo_Key__c': o_key[o['Id']], 'AccountId@Account': a_key[o['AccountId']], 'Name': o['Name'], 'StageName': o['StageName'],
                            'Amount': o['Amount'], 'CloseDate': rel_date(o['CloseDate']), 'Type': o['Type'], 'NextStep': o['NextStep'],
                            'Description': o['Description'], 'Bid_Due_Date_RPDemo__c': rel_date(o['Bid_Due_Date__c']),
                            'Proposal_Sent_Date_RPDemo__c': rel_date(o['Proposal_Sent_Date__c'])} for o in keep_opp])

    # Spot quotes: every one on Great Lakes Bar & Steel (the walkthrough account), then an even slice per status.
    mine = [q for q in quo if q['QuoteAccountId'] in a_key]
    glbs = next(a['Id'] for a in top if a['Name'] == 'Great Lakes Bar & Steel')
    hero_q = [q for q in mine if q['QuoteAccountId'] == glbs]
    keep_quo = list(hero_q)
    for status, n in (('Sent', 12), ('Countered', 6), ('Accepted', 18), ('Rejected', 18)):
        pool_q = sorted((q for q in mine if q['Status'] == status and q not in hero_q), key=lambda q: (q['Estimate_Date__c'], q['Name']))
        keep_quo += spread(pool_q, n)
    q_key = {q['Id']: f'{PREFIX}quote-{i:03d}' for i, q in enumerate(keep_quo, 1)}
    counts['spot quotes'] = save('06_Quote.csv', ['RPDemo_Key__c', 'QuoteAccountId@Account', 'ContactId@Contact', 'Name', 'Status', 'Description', 'ExpirationDate',
                                                  'Quoted_Price_RPDemo__c', 'Estimate_Date_RPDemo__c', 'Submitted_Date_RPDemo__c', 'Lost_Reason_RPDemo__c',
                                                  'Missed_Reason_RPDemo__c'],
                                 [{'RPDemo_Key__c': q_key[q['Id']], 'QuoteAccountId@Account': a_key[q['QuoteAccountId']], 'ContactId@Contact': c_key.get(q['ContactId'], ''),
                                   'Name': q['Name'], 'Status': q['Status'], 'Description': q['Description'], 'ExpirationDate': rel_date(q['ExpirationDate']),
                                   'Quoted_Price_RPDemo__c': q['Quoted_Price__c'], 'Estimate_Date_RPDemo__c': rel_date(q['Estimate_Date__c']),
                                   'Submitted_Date_RPDemo__c': rel_date(q['Submitted_Date__c']), 'Lost_Reason_RPDemo__c': q['Lost_Reason__c'],
                                   'Missed_Reason_RPDemo__c': q['Missed_Reason__c']} for q in keep_quo])

    # TMS orders: an even slice through each account's history, so monthly trends keep their shape.
    keep_tms = []
    for a in top + kids:
        own = sorted((t for t in tms if t['Account__c'] == a['Id']), key=lambda t: t['Ship_Date__c'])
        keep_tms += spread(own, 50)
    counts['TMS orders'] = save('07_TMS_Order.csv', ['RPDemo_Key__c', 'Account_RPDemo__c@Account', 'Name', 'Ship_Date_RPDemo__c', 'Revenue_RPDemo__c', 'Cost_RPDemo__c',
                                                     'Origin_RPDemo__c', 'Destination_RPDemo__c', 'Team_RPDemo__c'],
                                [{'RPDemo_Key__c': f'{PREFIX}tms-{i:04d}', 'Account_RPDemo__c@Account': a_key[t['Account__c']], 'Name': re.sub(r'^\D*', 'TMS-', t['Name']) if re.search(r'\d', t['Name']) else t['Name'],
                                  'Ship_Date_RPDemo__c': rel_date(t['Ship_Date__c']), 'Revenue_RPDemo__c': t['Revenue__c'], 'Cost_RPDemo__c': t['Cost__c'],
                                  'Origin_RPDemo__c': t['Origin__c'], 'Destination_RPDemo__c': t['Destination__c'], 'Team_RPDemo__c': t['Team__c']}
                                 for i, t in enumerate(keep_tms, 1)])

    # Activities on the records that were kept.
    what = {**{k: f'Account:{v}' for k, v in a_key.items()}, **{k: f'Opportunity:{v}' for k, v in o_key.items()}, **{k: f'Quote:{v}' for k, v in q_key.items()}}
    who = {**{k: f'Contact:{v}' for k, v in c_key.items()}, **{k: f'Lead:{v}' for k, v in l_key.items()}}
    tasks, seen_t = [], set()
    for f in ('08_tasks_accounts.csv', '09_tasks_opportunities.csv', '10_tasks_leads.csv', '15_tasks_contacts.csv'):
        for t in rows(f):
            if t['Id'] in seen_t:
                continue
            w, p = what.get(t.get('WhatId', ''), ''), who.get(t.get('WhoId', ''), '')
            if (t.get('WhatId') and not w) or (t.get('WhoId') and not p) or not (w or p):
                continue                                        # points at a record that was not kept
            seen_t.add(t['Id'])
            tasks.append({'WhatId@': w, 'WhoId@': p, 'Subject': t['Subject'].replace('RingCentral - Outbound call', 'Outbound call (logged by phone system)'), 'Status': t['Status'], 'Priority': t['Priority'],
                          'ActivityDate': rel_date(t['ActivityDate']), 'TaskSubtype': t['TaskSubtype'], 'Description': t['Description']})
    for i, t in enumerate(tasks, 1):
        t['RPDemo_Key__c'] = f'{PREFIX}task-{i:04d}'
    counts['tasks'] = save('08_Task.csv', ['RPDemo_Key__c', 'WhatId@', 'WhoId@', 'Subject', 'Status', 'Priority', 'ActivityDate', 'TaskSubtype', 'Description'], tasks)
    events, seen_e = [], set()
    for f in ('11_events.csv', '12_events_opportunities.csv', '13_events_leads.csv', '14_events_contacts.csv'):
        for e in rows(f):
            if e['Id'] in seen_e:
                continue
            w, p = what.get(e.get('WhatId', ''), ''), who.get(e.get('WhoId', ''), '')
            if (e.get('WhatId') and not w) or (e.get('WhoId') and not p) or not (w or p):
                continue
            seen_e.add(e['Id'])
            events.append({'WhatId@': w, 'WhoId@': p, 'Subject': e['Subject'], 'StartDateTime': rel_date(e['StartDateTime']),
                           'EndDateTime': rel_date(e['EndDateTime']), 'Location': e['Location'], 'Description': e['Description']})
    for i, e in enumerate(events, 1):
        e['RPDemo_Key__c'] = f'{PREFIX}event-{i:03d}'
    counts['events'] = save('09_Event.csv', ['RPDemo_Key__c', 'WhatId@', 'WhoId@', 'Subject', 'StartDateTime', 'EndDateTime', 'Location', 'Description'], events)

    plan = {'keyPrefix': PREFIX, 'steps': [
        {'file': '01_Account.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': 'Logistics_RPDemo', 'blankUnknownPicklists': ['Type', 'Industry']},
        {'file': '02_Account_Location.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': 'Logistics_RPDemo', 'blankUnknownPicklists': ['Type', 'Industry']},
        {'file': '03_Contact.csv', 'object': 'Contact', 'mode': 'upsert', 'recordType': 'Logistics_RPDemo'},
        {'file': '04_Lead.csv', 'object': 'Lead', 'mode': 'upsert', 'recordType': 'Logistics_RPDemo', 'blankUnknownPicklists': ['LeadSource']},
        {'file': '05_Opportunity.csv', 'object': 'Opportunity', 'mode': 'upsert', 'recordType': 'Logistics_RPDemo', 'blankUnknownPicklists': ['Type']},
        {'file': '06_Quote.csv', 'object': 'Quote', 'mode': 'upsert', 'recordType': 'Logistics_Spot_Quote_RPDemo'},
        {'file': '07_TMS_Order.csv', 'object': 'TMS_Order_RPDemo__c', 'mode': 'upsert'},
        {'file': '08_Task.csv', 'object': 'Task', 'mode': 'replace'},
        {'file': '09_Event.csv', 'object': 'Event', 'mode': 'replace'}],
        'check': [
            {'label': 'Hero account', 'file': '01_Account.csv', 'match': {'Name': 'Great Lakes Bar & Steel'},
             'fields': ['Estimated_Annual_Revenue_RPDemo__c', 'Lane_Compatibility_RPDemo__c', 'Last_Load_Date_RPDemo__c']},
            {'label': 'Hero lead', 'file': '04_Lead.csv', 'match': {'LastName': 'Owens', 'FirstName': 'Ashley'},
             'fields': ['Pause_Reason_RPDemo__c', 'Expected_RFP_Date_RPDemo__c', 'Prospecting_Tool_RPDemo__c']},
            {'label': 'Hero RFP', 'file': '05_Opportunity.csv', 'match': {'Name': 'GLBS 2027'}, 'fields': ['StageName', 'Bid_Due_Date_RPDemo__c', 'Amount']},
            {'label': 'Hero spot quote', 'file': '06_Quote.csv', 'match': {'Name': 'Chicago to Atlanta'}, 'fields': ['Status', 'Quoted_Price_RPDemo__c', 'Lost_Reason_RPDemo__c']}]}
    with open(os.path.join(DEST, 'data', 'load-plan.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(plan, indent=2) + '\n')
    return counts


# ---- 6. Checks ------------------------------------------------------------------------------------------------
def check():
    problems = []
    banned = re.compile(r'max.?trans|mcleod|lusha|optimus|seamless|ringcentral|\bMT-', re.I)
    names = set()
    for base, dirs, files in os.walk(DEST):
        if os.path.relpath(base, DEST).split(os.sep)[0] not in ('main', 'manifest', 'data'):
            continue
        for f in files:
            p = os.path.join(base, f)
            rel = os.path.relpath(p, DEST)
            text = open(p, encoding='utf-8').read()
            m = banned.search(rel) or banned.search(text)
            if m:
                line = text[text.rfind('\n', 0, m.start()) + 1: text.find('\n', m.end())] if banned.search(text) else rel
                problems.append(f'source name left in {rel}: {line.strip()[:110]}')
            if f.endswith('.xml'):
                try:
                    xml.dom.minidom.parseString(text.encode('utf-8'))
                except Exception as e:
                    problems.append(f'not well-formed: {rel}: {e}')
                names.update(re.findall(r'(?<![A-Za-z0-9_])((?:Logistics|TMS|Prospect|New_Spot)[A-Za-z0-9_]*?RPDemo)(?:__c)?(?![A-Za-z0-9])', text))
                if f.endswith('.listView-meta.xml'):
                    problems += [f'list view label over 40 characters: {lab}' for lab in re.findall(r'<label>([^<]*)</label>', text) if len(lab) > 40]
                # every custom field a file names must be one this demo defines (or a foundation key)
                for obj, fld in re.findall(r'(?<![A-Za-z0-9_$])([A-Za-z0-9_]+)\.([A-Za-z0-9_]+__c)(?![A-Za-z0-9_])', text):
                    if obj in ('Task', 'Event', 'Activity'):
                        obj = 'Activity'
                    if obj in defined or obj == 'Activity':
                        if fld != 'RPDemo_Key__c' and fld not in defined.get(obj, ()):
                            problems.append(f'{rel} names {obj}.{fld}, which the demo type does not define')
                if '/layouts/' in p.replace(os.sep, '/') or 'flexipages' in p:
                    obj = f.split('-')[0] if '/layouts/' in p.replace(os.sep, '/') else (re.search(r'<sobjectType>([^<]*)<', text) or [None, None])[1]
                    for fld in re.findall(r'<field>([A-Za-z0-9_]+__c)</field>|Record\.([A-Za-z0-9_]+__c)', text):
                        fld = fld[0] or fld[1]
                        if obj in defined and fld != 'RPDemo_Key__c' and fld not in defined[obj]:
                            problems.append(f'{rel} shows {obj}.{fld}, which the demo type does not define')
    problems += [f'API name over 40 characters ({len(n)}): {n}' for n in sorted(names) if len(n) > 40]
    if problems:
        print('HARVEST CHECK FAILED:')
        for x in sorted(set(problems))[:60]:
            print('  ' + x)
        sys.exit(1)
    print(f'Checks passed: no source names left, {len(names)} API names within 40 characters, every file well-formed, every field named is defined.')


def main():
    for part in ('main', 'manifest', 'data'):
        shutil.rmtree(os.path.join(DEST, part), ignore_errors=True)
    configuration()
    n = manifest()
    counts = data()
    files = sum(len(fs) for _, _, fs in os.walk(MD))
    print(f'Wrote {files} configuration files ({n} manifest members) to demo-types/logistics')
    print('Data: ' + ', '.join(f'{v} {k}' for k, v in counts.items()))
    check()


if __name__ == '__main__':
    main()

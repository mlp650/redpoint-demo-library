from lib import *
from objects import CP, PH
FOLDER = 'MFG_Chemical_RPDemo'; DFOLDER = 'MFG_Chemical_Dashboards_RPDemo'
USER = 'marc@redpointcrm.com2026_10_30_11-20-0.demo'

# ---------- custom report types (base object + lookups, the Max Trans "Quotes" pattern) ----------
def crt(name, label, base, fields, desc):
    cols = ''.join(f'\n        <columns>\n            <checkedByDefault>false</checkedByDefault>\n            <field>{f}</field>\n            <table>{base}</table>\n        </columns>' for f in fields)
    write(f'{P}/reportTypes/{name}.reportType-meta.xml', wrap('ReportType',
          f'    <baseObject>{base}</baseObject>\n    <category>other</category>\n    <deployed>true</deployed>\n    <description>{esc(desc)}</description>\n    <label>{esc(label)}</label>\n    <sections>{cols}\n        <masterLabel>{esc(label)}</masterLabel>\n    </sections>'))
    add('ReportType', name)
crt('MFG_Purchase_History_RPDemo', 'MFG Purchase History', PH,
    ['Name', 'ERP_Order_Number_RPDemo__c', 'Order_Date_RPDemo__c', 'Lbs_RPDemo__c', 'Price_per_Lb_RPDemo__c', 'Cost_per_Lb_RPDemo__c', 'Revenue_RPDemo__c',
     'Margin_RPDemo__c', 'Margin_per_Lb_RPDemo__c', 'Division_RPDemo__c', 'ERP_Source_RPDemo__c', 'Product_RPDemo__c', 'Customer_Product_RPDemo__c',
     'Account_RPDemo__c', 'Account_RPDemo__c.Owner', 'Account_RPDemo__c.RecordType', 'Account_RPDemo__c.Volume_Rank_RPDemo__c'], 'ERP order lines with their account and product.')
crt('MFG_Customer_Products_RPDemo', 'MFG Customer Products', CP,
    ['Name', 'Account_RPDemo__c', 'Account_RPDemo__c.Owner', 'Account_RPDemo__c.RecordType', 'Product_RPDemo__c', 'Division_RPDemo__c', 'ERP_Source_RPDemo__c',
     'Last_Order_Date_RPDemo__c', 'Lbs_Last_12_Months_RPDemo__c', 'Lbs_Prior_12_Months_RPDemo__c', 'Volume_Trend_RPDemo__c', 'Trend_RPDemo__c',
     'Margin_per_Lb_12_Months_RPDemo__c', 'Target_Margin_per_Lb_RPDemo__c', 'Below_Target_RPDemo__c', 'Last_Price_per_Lb_RPDemo__c'], 'Products each customer buys, with trend and margin.')
crt('MFG_Accounts_RPDemo', 'MFG Customers', 'Account',
    ['Name', 'Owner', 'RecordType', 'BillingCity', 'BillingState', 'Customer_Grade_RPDemo__c', 'Customer_Score_RPDemo__c', 'Grade_Reason_RPDemo__c',
     'Last_Order_Date_RPDemo__c', 'Days_Since_Last_Order_RPDemo__c', 'Divisions_RPDemo__c', 'Lbs_Last_12_Months_RPDemo__c', 'Trend_RPDemo__c',
     'Revenue_Last_12_Months_RPDemo__c', 'Avg_Margin_per_Lb_RPDemo__c'], 'MFG customer accounts with grade and purchasing summary.')
crt('MFG_Quotes_RPDemo', 'MFG Quotes', 'Quote',
    ['Name', 'QuoteNumber', 'Status', 'Subtotal', 'ExpirationDate', 'CreatedDate', 'Total_Lbs_RPDemo__c', 'Decline_Reason_RPDemo__c', 'RecordType',
     'Opportunity'], 'MFG quotes and outcomes.')

# ---------- reports ----------
REPORTS = {}
def report(dev, label, rtype, fmt, cols, filters=(), groups=(), aggs=(), sort=None, params=(), datecol=None, boolean=None, sums=None):
    sums = sums or {}
    c = ''.join(f'\n    <columns>' + ''.join(f'\n        <aggregateTypes>{a}</aggregateTypes>' for a in sums.get(f, [])) + f'\n        <field>{f}</field>\n    </columns>' for f in cols)
    ag = ''.join(f'''
    <aggregates>
        <calculatedFormula>{esc(fx)}</calculatedFormula>
        <datatype>{dt}</datatype>
        <developerName>{dn}</developerName>
        <isActive>true</isActive>
        <isCrossBlock>false</isCrossBlock>
        <masterLabel>{esc(ml)}</masterLabel>
        <scale>{sc}</scale>
    </aggregates>''' for dn, ml, fx, dt, sc in aggs)
    fl = ''
    if filters:
        items = ''.join(f'\n        <criteriaItems>\n            <column>{a}</column>\n            <columnToColumn>false</columnToColumn>\n            <isUnlocked>true</isUnlocked>\n            <operator>{o}</operator>\n            <value>{esc(v)}</value>\n        </criteriaItems>' for a, o, v in filters)
        bf = f'\n        <booleanFilter>{boolean}</booleanFilter>' if boolean else ''
        fl = f'\n    <filter>{bf}{items}\n        <language>en_US</language>\n    </filter>'
    g = ''.join(f'\n    <groupingsDown>\n        <dateGranularity>{gr}</dateGranularity>\n        <field>{f}</field>\n        <sortOrder>Asc</sortOrder>\n    </groupingsDown>' for f, gr in groups)
    pr = ''.join(f'\n    <params>\n        <name>{n}</name>\n        <value>{esc(v)}</value>\n    </params>' for n, v in params)
    st = f'\n    <sortColumn>{sort[0]}</sortColumn>\n    <sortOrder>{sort[1]}</sortOrder>' if sort else ''
    tf = f'\n    <timeFrameFilter>\n        <dateColumn>{datecol}</dateColumn>\n        <interval>INTERVAL_CUSTOM</interval>\n    </timeFrameFilter>' if datecol else ''
    body = (ag.lstrip('\n') + c + '\n    <currency>USD</currency>' + fl + f'\n    <format>{fmt}</format>' + g +
            f'\n    <name>{esc(label)}</name>' + pr + f'\n    <reportType>{rtype + ('__c' if rtype.startswith('MFG_') else '')}</reportType>\n    <scope>{'org' if rtype == 'LeadList' else 'organization'}</scope>\n    <showDetails>true</showDetails>'
            '\n    <showGrandTotal>true</showGrandTotal>\n    <showSubTotals>true</showSubTotals>' + st + tf)
    write(f'{P}/reports/{FOLDER}/{dev}.report-meta.xml', wrap('Report', body))
    add('Report', f'{FOLDER}/{dev}')
    REPORTS[dev] = label

ph = lambda f: f'{PH}${f}'
cp = lambda f: f'{CP}${f}'
ac = lambda f: f'Account${f}'
qt = lambda f: f'Quote${f}'
PH_RT = (ph('Account_RPDemo__c.RecordType'), 'equals', 'Account.MFG_Customer_RPDemo')
PRICE = ('FORMULA1', 'Price per Lb', f'{PH}.Revenue_RPDemo__c:SUM / {PH}.Lbs_RPDemo__c:SUM', 'currency', 2)
MARGIN = ('FORMULA2', 'Margin per Lb', f'{PH}.Margin_RPDemo__c:SUM / {PH}.Lbs_RPDemo__c:SUM', 'currency', 2)
PH_SUMS = {ph('Lbs_RPDemo__c'): ['Sum'], ph('Revenue_RPDemo__c'): ['Sum'], ph('Margin_RPDemo__c'): ['Sum']}
PH_COLS = [ph('Name'), ph('Lbs_RPDemo__c'), ph('Revenue_RPDemo__c'), ph('Margin_RPDemo__c')]
R = 'MFG_Purchase_History_RPDemo'
report('MFG_Company_Trend_RPDemo', 'Company Trend', R, 'Summary', PH_COLS, [PH_RT, (ph('Order_Date_RPDemo__c'), 'equals', 'LAST_N_MONTHS:24')],
       [(ph('Order_Date_RPDemo__c'), 'Month')], [PRICE, MARGIN], sums=PH_SUMS, datecol=ph('Order_Date_RPDemo__c'))
report('MFG_Customer_Ranking_RPDemo', 'Customer Ranking', R, 'Summary', PH_COLS, [PH_RT, (ph('Order_Date_RPDemo__c'), 'equals', 'LAST_N_MONTHS:12'),
       (ph('Account_RPDemo__c.Volume_Rank_RPDemo__c'), 'lessOrEqual', '6')],
       [(ph('Account_RPDemo__c'), 'Day')], [PRICE, MARGIN], sums=PH_SUMS, datecol=ph('Order_Date_RPDemo__c'))
report('MFG_Sales_by_Product_RPDemo', 'Sales by Product', R, 'Summary', PH_COLS, [PH_RT, (ph('Order_Date_RPDemo__c'), 'equals', 'LAST_N_MONTHS:12')],
       [(ph('Product_RPDemo__c'), 'Day')], [PRICE, MARGIN], sums=PH_SUMS, datecol=ph('Order_Date_RPDemo__c'))
report('MFG_Sales_by_ERP_Source_RPDemo', 'Sales by ERP Source', R, 'Summary', PH_COLS, [PH_RT, (ph('Order_Date_RPDemo__c'), 'equals', 'LAST_N_MONTHS:12')],
       [(ph('ERP_Source_RPDemo__c'), 'Day')], [PRICE, MARGIN], sums=PH_SUMS, datecol=ph('Order_Date_RPDemo__c'))
report('MFG_Sales_Performance_by_Manager_RPDemo', 'Sales Performance by Account Manager', R, 'Summary', PH_COLS,
       [PH_RT, (ph('Order_Date_RPDemo__c'), 'equals', 'LAST_N_MONTHS:12')], [(ph('Account_RPDemo__c.Owner'), 'Day')], [PRICE, MARGIN], sums=PH_SUMS, datecol=ph('Order_Date_RPDemo__c'))
report('MFG_Customer_Orders_Last_90_Days_RPDemo', 'Customer Orders – Last 90 Days', R, 'Summary',
       [ph('ERP_Order_Number_RPDemo__c'), ph('Order_Date_RPDemo__c'), ph('Product_RPDemo__c'), ph('ERP_Source_RPDemo__c'), ph('Lbs_RPDemo__c'), ph('Price_per_Lb_RPDemo__c'), ph('Revenue_RPDemo__c')],
       [PH_RT, (ph('Order_Date_RPDemo__c'), 'equals', 'LAST_N_DAYS:90')], [(ph('Account_RPDemo__c'), 'Day')], sums={ph('Lbs_RPDemo__c'): ['Sum'], ph('Revenue_RPDemo__c'): ['Sum']},
       datecol=ph('Order_Date_RPDemo__c'))
report('MFG_Declining_Customer_Products_RPDemo', 'Declining Customer Products', 'MFG_Customer_Products_RPDemo', 'Summary',
       [cp('Account_RPDemo__c'), cp('ERP_Source_RPDemo__c'), cp('Trend_RPDemo__c'), cp('Volume_Trend_RPDemo__c'), cp('Lbs_Last_12_Months_RPDemo__c'), cp('Lbs_Prior_12_Months_RPDemo__c')],
       [(cp('Volume_Trend_RPDemo__c'), 'lessThan', '0')], [(cp('Name'), 'Day')], datecol=cp('Last_Order_Date_RPDemo__c'))
report('MFG_Customers_by_Last_Order_RPDemo', 'Customers by Last Order', 'MFG_Accounts_RPDemo', 'Summary',
       [ac('Owner'), ac('Last_Order_Date_RPDemo__c'), ac('Days_Since_Last_Order_RPDemo__c'), ac('Customer_Grade_RPDemo__c')],
       [(ac('RecordType'), 'equals', 'Account.MFG_Customer_RPDemo')], [(ac('Name'), 'Day')], datecol=ac('Last_Order_Date_RPDemo__c'))
report('MFG_Customer_Grades_RPDemo', 'Customer Grades', 'MFG_Accounts_RPDemo', 'Summary',
       [ac('Name'), ac('Customer_Score_RPDemo__c'), ac('Grade_Reason_RPDemo__c'), ac('Owner')],
       [(ac('RecordType'), 'equals', 'Account.MFG_Customer_RPDemo')], [(ac('Customer_Grade_RPDemo__c'), 'Day')], datecol=ac('Last_Order_Date_RPDemo__c'))
OPP_RT = ('RECORDTYPE', 'equals', 'Opportunity.New_Product_RPDemo,Opportunity.Existing_Product_RPDemo')
opp_params = [('terr', 'all'), ('open', 'open'), ('probability', '>0'), ('co', '1')]
report('MFG_Open_Pipeline_by_Stage_RPDemo', 'Open Pipeline by Stage', 'Opportunity', 'Summary',
       ['OPPORTUNITY_NAME', 'ACCOUNT_NAME', 'AMOUNT', 'Opportunity.Estimated_Annual_Volume_Lbs_RPDemo__c', 'CLOSE_DATE', 'FULL_NAME'],
       [OPP_RT], [('STAGE_NAME', 'Day')], params=opp_params, datecol='CLOSE_DATE', sums={'AMOUNT': ['Sum']})
report('MFG_Pipeline_by_Account_Manager_RPDemo', 'Pipeline by Account Manager', 'Opportunity', 'Summary',
       ['OPPORTUNITY_NAME', 'ACCOUNT_NAME', 'STAGE_NAME', 'AMOUNT', 'CLOSE_DATE'], [OPP_RT], [('FULL_NAME', 'Day')], params=opp_params, datecol='CLOSE_DATE', sums={'AMOUNT': ['Sum']})
report('MFG_Open_Feasibility_Reviews_RPDemo', 'Open Feasibility Reviews', 'Opportunity', 'Tabular',
       ['OPPORTUNITY_NAME', 'ACCOUNT_NAME', 'Opportunity.Requested_Product_RPDemo__c', 'Opportunity.Days_in_Feasibility_RPDemo__c', 'FULL_NAME'],
       [('RECORDTYPE', 'equals', 'Opportunity.New_Product_RPDemo'), ('STAGE_NAME', 'equals', 'Feasibility Review')], params=opp_params,
       sort=('Opportunity.Days_in_Feasibility_RPDemo__c', 'Desc'), datecol='CLOSE_DATE')
report('MFG_No_Recent_Activity_RPDemo', 'Opportunities with No Recent Activity', 'Opportunity', 'Tabular',
       ['OPPORTUNITY_NAME', 'ACCOUNT_NAME', 'STAGE_NAME', 'AMOUNT', 'LAST_ACTIVITY', 'FULL_NAME'],
       [OPP_RT, ('LAST_ACTIVITY', 'lessThan', 'LAST_N_DAYS:30'), ('LAST_ACTIVITY', 'equals', '')], boolean='1 AND (2 OR 3)',
       params=opp_params, sort=('LAST_ACTIVITY', 'Asc'), datecol='CLOSE_DATE')
QRT = (qt('RecordType'), 'equals', 'Quote.MFG_Quote_RPDemo')
report('MFG_Quote_Outcomes_RPDemo', 'Quote Outcomes YTD', 'MFG_Quotes_RPDemo', 'Summary', [qt('Name'), qt('Opportunity'), qt('Subtotal')],
       [QRT, (qt('CreatedDate'), 'equals', 'THIS_YEAR')], [(qt('Status'), 'Day')], datecol=qt('CreatedDate'))
report('MFG_Quote_History_RPDemo', 'Quote History', 'MFG_Quotes_RPDemo', 'Tabular',
       [qt('QuoteNumber'), qt('Name'), qt('Opportunity'), qt('Status'), qt('Subtotal'), qt('Total_Lbs_RPDemo__c'), qt('Decline_Reason_RPDemo__c'), qt('CreatedDate')],
       [QRT], sort=(qt('CreatedDate'), 'Desc'), datecol=qt('CreatedDate'))
report('MFG_Leads_by_Source_RPDemo', 'Leads by Source', 'LeadList', 'Summary', ['FIRST_NAME', 'LAST_NAME', 'COMPANY', 'STATUS', 'CREATED_DATE'],
       [('RECORDTYPE', 'equals', 'Lead.MFG_Lead_RPDemo')], [('LEAD_SOURCE', 'Day')], params=[('co', '1')], datecol='CREATED_DATE')
act_params = lambda kind, closed: [('closed', closed), ('type', kind), ('co', '1')]
KEY = ('Activity.RPDemo_Key__c', 'startsWith', 'mfg-')
report('MFG_Upcoming_Follow_ups_RPDemo', 'Upcoming Follow-ups', 'Activity', 'Tabular', ['DUE_DATE', 'SUBJECT', 'ACCOUNT', 'CONTACT', 'ASSIGNED'],
       [KEY, ('DUE_DATE', 'equals', 'NEXT_N_DAYS:14')], params=act_params('t', 'open'), sort=('DUE_DATE', 'Asc'), datecol='DUE_DATE')
report('MFG_Recent_Customer_Visits_RPDemo', 'Recent Customer Visits', 'Activity', 'Tabular', ['DUE_DATE', 'SUBJECT', 'ACCOUNT', 'CONTACT', 'ASSIGNED'],
       [KEY, ('DUE_DATE', 'equals', 'LAST_N_DAYS:30')], params=act_params('e', 'all'), sort=('DUE_DATE', 'Desc'), datecol='DUE_DATE')
write(f'{P}/reports/{FOLDER}.reportFolder-meta.xml', wrap('ReportFolder', '    <folderShares>\n        <accessLevel>View</accessLevel>\n        <sharedTo>AllInternalUsers</sharedTo>\n        <sharedToType>Organization</sharedToType>\n    </folderShares>\n    <name>MFG Chemical</name>'))
add('Report', FOLDER)

# ---------- dashboards ----------
def widget(row, col, span, rows, ctype, report_dev, header, title='', grouping=None, summary=None, agg=None, sort='RowLabelAscending', maxv=None, flex=None, decimals=-1, flexsort=None):
    if ctype == 'FlexTable':
        cols = ''.join(f'''
                    <flexTableColumn>{"".join(f"<{k}>{v}</{k}>" for k, v in extra.items())}
                        <reportColumn>{c}</reportColumn>
                        <showSubTotal>false</showSubTotal>
                        <showTotal>false</showTotal>
                        <type>detail</type>
                    </flexTableColumn>''' for c, extra in flex)
        inner = f'''
                <autoselectColumnsFromReport>false</autoselectColumnsFromReport>
                <componentType>FlexTable</componentType>
                <flexComponentProperties>
                    <decimalPrecision>0</decimalPrecision>{cols}
                    <flexTableSortInfo>
                        <sortColumn>{flexsort or flex[0][0]}</sortColumn>
                        <sortOrder>1</sortOrder>
                    </flexTableSortInfo>
                    <hideChatterPhotos>true</hideChatterPhotos>
                </flexComponentProperties>
                <groupingSortProperties/>
                <header>{esc(header)}</header>
                <report>{FOLDER}/{report_dev}</report>'''
    else:
        agg_x = f'\n                    <aggregate>{agg}</aggregate>' if agg else ''
        mx = f'\n                <maxValuesDisplayed>{maxv}</maxValuesDisplayed>' if maxv else ''
        tt = f'\n                <title>{esc(title)}</title>' if title else ''
        inner = f'''
                <autoselectColumnsFromReport>false</autoselectColumnsFromReport>
                <chartAxisRange>Auto</chartAxisRange>
                <chartSummary>{agg_x}
                    <axisBinding>y</axisBinding>
                    <column>{summary}</column>
                </chartSummary>
                <componentType>{ctype}</componentType>
                <decimalPrecision>{decimals}</decimalPrecision>
                <displayUnits>Auto</displayUnits>
                <drillEnabled>false</drillEnabled>
                <drillToDetailEnabled>false</drillToDetailEnabled>
                <enableHover>true</enableHover>
                <expandOthers>false</expandOthers>
                <groupingColumn>{grouping}</groupingColumn>
                <groupingSortProperties/>
                <header>{esc(header)}</header>
                <legendPosition>Bottom</legendPosition>{mx}
                <report>{FOLDER}/{report_dev}</report>
                <showPercentage>false</showPercentage>
                <showValues>true</showValues>
                <sortBy>{sort}</sortBy>{tt}
                <useReportChart>false</useReportChart>'''
    return f'''
        <dashboardGridComponents>
            <colSpan>{span}</colSpan>
            <columnIndex>{col}</columnIndex>
            <dashboardComponent>{inner}
            </dashboardComponent>
            <rowIndex>{row}</rowIndex>
            <rowSpan>{rows}</rowSpan>
        </dashboardGridComponents>'''
def dashboard(dev, title, widgets):
    body = f'''    <backgroundEndColor>#FFFFFF</backgroundEndColor>
    <backgroundFadeDirection>Diagonal</backgroundFadeDirection>
    <backgroundStartColor>#FFFFFF</backgroundStartColor>
    <chartTheme>light</chartTheme>
    <colorPalette>unity</colorPalette>
    <dashboardChartTheme>light</dashboardChartTheme>
    <dashboardColorPalette>unity</dashboardColorPalette>
    <dashboardGridLayout>{"".join(widgets)}
        <numberOfColumns>12</numberOfColumns>
        <rowHeight>36</rowHeight>
    </dashboardGridLayout>
    <dashboardType>SpecifiedUser</dashboardType>
    <isGridLayout>true</isGridLayout>
    <owner>{USER}</owner>
    <runningUser>{USER}</runningUser>
    <textColor>#000000</textColor>
    <title>{esc(title)}</title>
    <titleColor>#000000</titleColor>
    <titleSize>12</titleSize>'''
    write(f'{P}/dashboards/{DFOLDER}/{dev}.dashboard-meta.xml', wrap('Dashboard', body))
    add('Dashboard', f'{DFOLDER}/{dev}')
OD = ph('Order_Date_RPDemo__c'); ACCT = ph('Account_RPDemo__c')
dashboard('MFG_Customer_Product_Performance_RPDemo', 'Customer and Product Performance', [
    widget(0, 0, 4, 8, 'Line', 'MFG_Company_Trend_RPDemo', 'Volume (lbs)', 'Monthly, last 24 full months', OD, ph('Lbs_RPDemo__c'), 'Sum'),
    widget(0, 4, 4, 8, 'Line', 'MFG_Company_Trend_RPDemo', 'Avg Price per Lb', 'Total revenue ÷ total lbs', OD, 'FORMULA1', decimals=2),
    widget(0, 8, 4, 8, 'Line', 'MFG_Company_Trend_RPDemo', 'Margin per Lb', 'Total margin ÷ total lbs', OD, 'FORMULA2', decimals=2),
    widget(8, 0, 4, 9, 'Bar', 'MFG_Customer_Ranking_RPDemo', 'Volume by Customer', 'Top 6 customers by lbs, last 12 months', ACCT, ph('Lbs_RPDemo__c'), 'Sum', 'RowLabelAscending'),
    widget(8, 4, 4, 9, 'Bar', 'MFG_Customer_Ranking_RPDemo', 'Avg Price per Lb by Customer', 'Same top 6, last 12 months', ACCT, 'FORMULA1', None, 'RowLabelAscending', decimals=2),
    widget(8, 8, 4, 9, 'Bar', 'MFG_Customer_Ranking_RPDemo', 'Margin per Lb by Customer', 'Same top 6, last 12 months', ACCT, 'FORMULA2', None, 'RowLabelAscending', decimals=2)])
GREEN, AMBER, RED = '29035', '13272321', '12728628'
dashboard('MFG_Sales_Management_RPDemo', 'Sales Management', [
    widget(0, 0, 4, 8, 'Bar', 'MFG_Open_Pipeline_by_Stage_RPDemo', 'Pipeline by Stage', 'Open amount', 'STAGE_NAME', 'AMOUNT', 'Sum'),
    widget(0, 4, 4, 8, 'Bar', 'MFG_Open_Pipeline_by_Stage_RPDemo', 'Pipeline by Stage', 'Open count', 'STAGE_NAME', 'RowCount'),
    widget(0, 8, 4, 8, 'Bar', 'MFG_Pipeline_by_Account_Manager_RPDemo', 'Pipeline by Account Manager', 'Open amount', 'FULL_NAME', 'AMOUNT', 'Sum', 'RowValueDescending'),
    widget(8, 0, 4, 9, 'FlexTable', 'MFG_Open_Feasibility_Reviews_RPDemo', 'Open Feasibility Reviews',
           flex=[('OPPORTUNITY_NAME', {}), ('Opportunity.Days_in_Feasibility_RPDemo__c',
                 {'breakPoint1': '14.0', 'breakPoint2': '30.0', 'breakPointOrder': '0', 'highRangeColor': RED, 'lowRangeColor': GREEN, 'midRangeColor': AMBER})]),
    widget(8, 4, 4, 9, 'Donut', 'MFG_Quote_Outcomes_RPDemo', 'Quote Outcomes YTD', 'Count of quotes', qt('Status'), 'RowCount'),
    widget(8, 8, 4, 9, 'Bar', 'MFG_Leads_by_Source_RPDemo', 'Leads by Source', '', 'LEAD_SOURCE', 'RowCount', None, 'RowValueDescending'),
    widget(17, 0, 4, 9, 'FlexTable', 'MFG_Upcoming_Follow_ups_RPDemo', 'Upcoming Follow-ups', flex=[('SUBJECT', {}), ('DUE_DATE', {})]),
    widget(17, 4, 4, 9, 'FlexTable', 'MFG_Recent_Customer_Visits_RPDemo', 'Recent Customer Visits', flex=[('ACCOUNT', {}), ('DUE_DATE', {})]),
    widget(17, 8, 4, 9, 'FlexTable', 'MFG_No_Recent_Activity_RPDemo', 'Opportunities with No Recent Activity', flex=[('OPPORTUNITY_NAME', {}), ('LAST_ACTIVITY', {})])])
write(f'{P}/dashboards/{DFOLDER}.dashboardFolder-meta.xml', wrap('DashboardFolder', '    <folderShares>\n        <accessLevel>View</accessLevel>\n        <sharedTo>AllInternalUsers</sharedTo>\n        <sharedToType>Organization</sharedToType>\n    </folderShares>\n    <name>MFG Chemical Dashboards</name>'))
add('Dashboard', DFOLDER)

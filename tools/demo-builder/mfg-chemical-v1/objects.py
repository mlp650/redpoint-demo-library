from lib import *
CP = 'Customer_Product_RPDemo__c'; PH = 'Purchase_History_RPDemo__c'

# ---------- global value sets ----------
def gvs(name, label, values):
    vals = '\n'.join(f'    <customValue><fullName>{esc(v)}</fullName><default>false</default><label>{esc(v)}</label></customValue>' for v in values)
    write(f'{P}/globalValueSets/{name}.globalValueSet-meta.xml', wrap('GlobalValueSet', f'{vals}\n    <masterLabel>{esc(label)}</masterLabel>\n    <sorted>false</sorted>'))
    add('GlobalValueSet', name)
gvs('Division_RPDemo__gvs', 'Division (RPDemo)', ['MFG', 'HPP', 'NetSuite Integration'])
gvs('ERP_Source_RPDemo__gvs', 'ERP Source (RPDemo)', ['Chempax', 'Sage', 'NetSuite'])

# ---------- foundation keys for the objects MFG loads that Construction didn't ----------
for o in ['Lead', 'Product2', 'Pricebook2', 'PricebookEntry', 'Quote', 'QuoteLineItem']:
    field(o, 'RPDemo_Key__c', 'RPDemo Key', 'Text', base=F, length=100, external=True)
for o in ['Account', 'Contact', 'Opportunity']:
    add('CustomField', f'{o}.RPDemo_Key__c'); FIELDS.append((o, 'RPDemo_Key__c', True))
add('CustomField', 'Activity.RPDemo_Key__c'); FIELDS += [('Task', 'RPDemo_Key__c', True), ('Event', 'RPDemo_Key__c', True)]

# ---------- custom objects ----------
def cobj(api, label, plural, namelabel, desc):
    body = f'''    <allowInChatterGroups>false</allowInChatterGroups>
    <compactLayoutAssignment>SYSTEM</compactLayoutAssignment>
    <deploymentStatus>Deployed</deploymentStatus>
    <description>{esc(desc)}</description>
    <enableActivities>false</enableActivities>
    <enableBulkApi>true</enableBulkApi>
    <enableFeeds>false</enableFeeds>
    <enableHistory>false</enableHistory>
    <enableLicensing>false</enableLicensing>
    <enableReports>true</enableReports>
    <enableSearch>true</enableSearch>
    <enableSharing>true</enableSharing>
    <enableStreamingApi>true</enableStreamingApi>
    <label>{esc(label)}</label>
    <nameField>
        <label>{esc(namelabel)}</label>
        <type>Text</type>
    </nameField>
    <pluralLabel>{esc(plural)}</pluralLabel>
    <searchLayouts/>
    <sharingModel>ControlledByParent</sharingModel>
    <visibility>Public</visibility>'''
    write(f'{P}/objects/{api}/{api}.object-meta.xml', wrap('CustomObject', body))
    add('CustomObject', api)
cobj(CP, 'Customer Product', 'Customer Products', 'Customer Product',
     'One row per customer and product: purchase totals, the 12-month trend and product notes (RPDemo).')
cobj(PH, 'Purchase History', 'Purchase History', 'Order Line',
     'ERP order lines from Chempax, Sage and NetSuite, one per product per order (RPDemo).')
write(f'{P}/tabs/{CP}.tab-meta.xml', wrap('CustomTab', '    <customObject>true</customObject>\n    <motif>Custom13: Box</motif>'))
add('CustomTab', CP)

# Purchase History
field(PH, 'RPDemo_Key__c', 'RPDemo Key', 'Text', length=100, external=True)
field(PH, 'Customer_Product_RPDemo__c', 'Customer Product', 'MasterDetail', to=CP, rlabel='Purchase History', rname='Purchase_History_RPDemo')
field(PH, 'Account_RPDemo__c', 'Account', 'Lookup', to='Account', rlabel='Purchase History', rname='Purchase_History_RPDemo')
field(PH, 'Product_RPDemo__c', 'Product', 'Lookup', to='Product2', rlabel='Purchase History', rname='Purchase_History_RPDemo')
field(PH, 'ERP_Order_Number_RPDemo__c', 'ERP Order Number', 'Text', length=40)
field(PH, 'Order_Date_RPDemo__c', 'Order Date', 'Date')
field(PH, 'Division_RPDemo__c', 'Division', 'Picklist', **{'global': 'Division_RPDemo__gvs'})
field(PH, 'ERP_Source_RPDemo__c', 'ERP Source', 'Picklist', **{'global': 'ERP_Source_RPDemo__gvs'})
field(PH, 'Lbs_RPDemo__c', 'Lbs', 'Number', precision=12, scale=0)
field(PH, 'Price_per_Lb_RPDemo__c', 'Price per Lb', 'Currency', precision=10, scale=2)
field(PH, 'Cost_per_Lb_RPDemo__c', 'Cost per Lb', 'Currency', precision=10, scale=2)
field(PH, 'Revenue_RPDemo__c', 'Revenue', 'Formula', returns='Currency', formula='Lbs_RPDemo__c * Price_per_Lb_RPDemo__c')
field(PH, 'Margin_RPDemo__c', 'Margin', 'Formula', returns='Currency', formula='Lbs_RPDemo__c * (Price_per_Lb_RPDemo__c - Cost_per_Lb_RPDemo__c)')
field(PH, 'Margin_per_Lb_RPDemo__c', 'Margin per Lb', 'Formula', returns='Currency', formula='Price_per_Lb_RPDemo__c - Cost_per_Lb_RPDemo__c')

# Customer Product
L12, PR12 = 'Lbs_Last_12_Months_RPDemo__c', 'Lbs_Prior_12_Months_RPDemo__c'
field(CP, 'RPDemo_Key__c', 'RPDemo Key', 'Text', length=100, external=True)
field(CP, 'Account_RPDemo__c', 'Account', 'MasterDetail', to='Account', rlabel='Customer Products', rname='Customer_Products_RPDemo')
field(CP, 'Product_RPDemo__c', 'Product', 'Lookup', to='Product2', rlabel='Customer Products', rname='Customer_Products_RPDemo')
field(CP, 'Division_RPDemo__c', 'Division', 'Picklist', **{'global': 'Division_RPDemo__gvs'})
field(CP, 'ERP_Source_RPDemo__c', 'ERP Source', 'Picklist', **{'global': 'ERP_Source_RPDemo__gvs'})
field(CP, 'First_Order_Date_RPDemo__c', 'First Order', 'Date')
field(CP, 'Last_Order_Date_RPDemo__c', 'Last Order', 'Date')
field(CP, 'Last_Price_per_Lb_RPDemo__c', 'Last Price per Lb', 'Currency', precision=10, scale=2)
field(CP, 'Target_Margin_per_Lb_RPDemo__c', 'Target Margin per Lb', 'Currency', precision=10, scale=2)
field(CP, L12, 'Lbs, 12 Mo', 'Number', precision=12, scale=0)
field(CP, PR12, 'Lbs, Prior 12 Mo', 'Number', precision=12, scale=0)
field(CP, 'Revenue_Last_12_Months_RPDemo__c', 'Revenue, 12 Mo', 'Currency', precision=14, scale=2)
field(CP, 'Margin_Last_12_Months_RPDemo__c', 'Margin, 12 Mo', 'Currency', precision=14, scale=2)
field(CP, 'Product_Notes_RPDemo__c', 'Product Notes', 'LongTextArea', lines=5)
fk = f'{PH}.Customer_Product_RPDemo__c'
field(CP, 'Total_Lbs_RPDemo__c', 'Total Lbs', 'Summary', op='sum', summarized=f'{PH}.Lbs_RPDemo__c', fk=fk)
field(CP, 'Total_Revenue_RPDemo__c', 'Total Revenue', 'Summary', op='sum', summarized=f'{PH}.Revenue_RPDemo__c', fk=fk)
field(CP, 'Total_Margin_RPDemo__c', 'Total Margin', 'Summary', op='sum', summarized=f'{PH}.Margin_RPDemo__c', fk=fk)
field(CP, 'Avg_Price_per_Lb_RPDemo__c', 'Avg Price per Lb', 'Formula', returns='Currency',
      formula='IF(Total_Lbs_RPDemo__c > 0, Total_Revenue_RPDemo__c / Total_Lbs_RPDemo__c, NULL)')
field(CP, 'Avg_Margin_per_Lb_RPDemo__c', 'Avg Margin per Lb', 'Formula', returns='Currency',
      formula='IF(Total_Lbs_RPDemo__c > 0, Total_Margin_RPDemo__c / Total_Lbs_RPDemo__c, NULL)')
field(CP, 'Volume_Trend_RPDemo__c', 'Volume Trend', 'Formula', returns='Percent', scale=1,
      formula=f'IF({PR12} > 0, ({L12} - {PR12}) / {PR12}, NULL)')
field(CP, 'Trend_RPDemo__c', 'Trend', 'Formula', returns='Text', blanks='BlankAsBlank',
      formula=f'IF(OR(ISBLANK({PR12}), {PR12} = 0), "New", IF({L12} >= {PR12}, "▲ ", "▼ ") & TEXT(ROUND(ABS({L12} - {PR12}) / {PR12} * 100, 0)) & "%")')
field(CP, 'Margin_per_Lb_12_Months_RPDemo__c', 'Margin per Lb, 12 Mo', 'Formula', returns='Currency',
      formula=f'IF({L12} > 0, Margin_Last_12_Months_RPDemo__c / {L12}, NULL)')
field(CP, 'Below_Target_RPDemo__c', 'Below Target', 'Formula', returns='Checkbox',
      formula=f'AND({L12} > 0, Margin_Last_12_Months_RPDemo__c / {L12} < Target_Margin_per_Lb_RPDemo__c)')
field(CP, 'Below_Target_Flag_RPDemo__c', 'Below Target Flag', 'Formula', returns='Number',
      formula=f'IF(AND({L12} > 0, Margin_Last_12_Months_RPDemo__c / {L12} < Target_Margin_per_Lb_RPDemo__c), 1, 0)')
vol = (f'IF({PR12} = 0, 40, IF(({L12} - {PR12}) / {PR12} >= 0.10, 55, IF({L12} >= {PR12}, 45, '
       f'IF(({L12} - {PR12}) / {PR12} >= -0.10, 30, IF(({L12} - {PR12}) / {PR12} >= -0.25, 15, 0)))))')
m, t = f'(Margin_Last_12_Months_RPDemo__c / {L12})', 'Target_Margin_per_Lb_RPDemo__c'
mar = (f'IF(OR({L12} = 0, {t} = 0), 20, IF({m} >= {t} * 1.1, 45, IF({m} >= {t}, 38, '
       f'IF({m} >= {t} * 0.85, 25, IF({m} >= {t} * 0.7, 12, 0)))))')
field(CP, 'Product_Score_RPDemo__c', 'Product Score', 'Formula', returns='Number', formula=f'{vol} + {mar}')
field(CP, 'Weight_Lbs_RPDemo__c', 'Weight Lbs', 'Formula', returns='Number', formula=f'{L12} + {PR12}')
field(CP, 'Weighted_Score_RPDemo__c', 'Weighted Score', 'Formula', returns='Number',
      formula=f'({vol} + {mar}) * ({L12} + {PR12})')

# ---------- Account ----------
A = 'Account'; afk = f'{CP}.Account_RPDemo__c'
field(A, 'Relationship_Summary_RPDemo__c', 'Relationship Summary', 'LongTextArea', lines=6)
for sysname in ['Chempax', 'Sage', 'NetSuite']:
    f = lambda x: f'{CP}.{x}'
    flt = [(f'{CP}.ERP_Source_RPDemo__c', 'equals', sysname)]
    field(A, f'{sysname}_Customer_ID_RPDemo__c', f'{sysname} Customer ID', 'Text', length=40)
    field(A, f'{sysname}_Lbs_12_Mo_RPDemo__c', f'{sysname} Lbs, 12 Mo', 'Summary', op='sum', summarized=f(L12), fk=afk, filters=flt)
    field(A, f'{sysname}_Lbs_Prior_12_Mo_RPDemo__c', f'{sysname} Lbs, Prior 12 Mo', 'Summary', op='sum', summarized=f(PR12), fk=afk, filters=flt)
    field(A, f'{sysname}_Revenue_12_Mo_RPDemo__c', f'{sysname} Revenue, 12 Mo', 'Summary', op='sum', summarized=f('Revenue_Last_12_Months_RPDemo__c'), fk=afk, filters=flt)
    field(A, f'{sysname}_Margin_12_Mo_RPDemo__c', f'{sysname} Margin, 12 Mo', 'Summary', op='sum', summarized=f('Margin_Last_12_Months_RPDemo__c'), fk=afk, filters=flt)
    field(A, f'{sysname}_Last_Order_RPDemo__c', f'{sysname} Last Order', 'Summary', op='max', summarized=f('Last_Order_Date_RPDemo__c'), fk=afk, filters=flt)
    l, p = f'{sysname}_Lbs_12_Mo_RPDemo__c', f'{sysname}_Lbs_Prior_12_Mo_RPDemo__c'
    field(A, f'{sysname}_Price_per_Lb_RPDemo__c', f'{sysname} Price per Lb', 'Formula', returns='Currency',
          formula=f'IF({l} > 0, {sysname}_Revenue_12_Mo_RPDemo__c / {l}, NULL)')
    field(A, f'{sysname}_Margin_per_Lb_RPDemo__c', f'{sysname} Margin per Lb', 'Formula', returns='Currency',
          formula=f'IF({l} > 0, {sysname}_Margin_12_Mo_RPDemo__c / {l}, NULL)')
    field(A, f'{sysname}_Trend_RPDemo__c', f'{sysname} vs Prior 12 Mo', 'Formula', returns='Text', blanks='BlankAsBlank',
          formula=f'IF(OR(ISBLANK({p}), {p} = 0), "", IF({l} >= {p}, "▲ ", "▼ ") & TEXT(ROUND(ABS({l} - {p}) / {p} * 100, 0)) & "%")')
S = ['Chempax', 'Sage', 'NetSuite']
sumf = lambda x: ' + '.join(f'{s}_{x}_RPDemo__c' for s in S)
field(A, 'Last_Order_Date_RPDemo__c', 'Last Order', 'Summary', op='max', summarized=f'{CP}.Last_Order_Date_RPDemo__c', fk=afk)
field(A, 'Lbs_Last_12_Months_RPDemo__c', 'Lbs, 12 Mo', 'Formula', returns='Number', formula=sumf('Lbs_12_Mo'))
field(A, 'Lbs_Prior_12_Months_RPDemo__c', 'Lbs, Prior 12 Mo', 'Formula', returns='Number', formula=sumf('Lbs_Prior_12_Mo'))
field(A, 'Revenue_Last_12_Months_RPDemo__c', 'Revenue, 12 Mo', 'Formula', returns='Currency', formula=sumf('Revenue_12_Mo'))
field(A, 'Margin_Last_12_Months_RPDemo__c', 'Margin, 12 Mo', 'Formula', returns='Currency', formula=sumf('Margin_12_Mo'))
AL, AP = 'Lbs_Last_12_Months_RPDemo__c', 'Lbs_Prior_12_Months_RPDemo__c'
field(A, 'Volume_Trend_RPDemo__c', 'Volume Trend', 'Formula', returns='Percent', scale=1, formula=f'IF({AP} > 0, ({AL} - {AP}) / {AP}, NULL)')
field(A, 'Trend_RPDemo__c', 'vs Prior 12 Mo', 'Formula', returns='Text', blanks='BlankAsBlank',
      formula=f'IF(OR(ISBLANK({AP}), {AP} = 0), "", IF({AL} >= {AP}, "▲ ", "▼ ") & TEXT(ROUND(ABS({AL} - {AP}) / {AP} * 100, 0)) & "%")')
field(A, 'Avg_Price_per_Lb_RPDemo__c', 'Price per Lb', 'Formula', returns='Currency', formula=f'IF({AL} > 0, Revenue_Last_12_Months_RPDemo__c / {AL}, NULL)')
field(A, 'Avg_Margin_per_Lb_RPDemo__c', 'Margin per Lb', 'Formula', returns='Currency', formula=f'IF({AL} > 0, Margin_Last_12_Months_RPDemo__c / {AL}, NULL)')
field(A, 'Days_Since_Last_Order_RPDemo__c', 'Days Since Last Order', 'Formula', returns='Number', blanks='BlankAsBlank',
      formula='TODAY() - Last_Order_Date_RPDemo__c')
field(A, 'Divisions_RPDemo__c', 'Divisions', 'Formula', returns='Text', blanks='BlankAsBlank',
      formula='SUBSTITUTE(TRIM(IF(ISBLANK(Chempax_Last_Order_RPDemo__c), "", "MFG ") & IF(ISBLANK(Sage_Last_Order_RPDemo__c), "", "HPP ") & IF(ISBLANK(NetSuite_Last_Order_RPDemo__c), "", "NetSuite")), " ", ", ")')
field(A, 'Weighted_Score_Sum_RPDemo__c', 'Weighted Score Sum', 'Summary', op='sum', summarized=f'{CP}.Weighted_Score_RPDemo__c', fk=afk)
field(A, 'Weight_Lbs_Sum_RPDemo__c', 'Weight Lbs Sum', 'Summary', op='sum', summarized=f'{CP}.Weight_Lbs_RPDemo__c', fk=afk)
field(A, 'Products_Below_Target_RPDemo__c', 'Products Below Target', 'Summary', op='sum', summarized=f'{CP}.Below_Target_Flag_RPDemo__c', fk=afk)
field(A, 'Product_Performance_Points_RPDemo__c', 'Product Performance', 'Formula', returns='Number',
      formula='IF(Weight_Lbs_Sum_RPDemo__c > 0, ROUND(Weighted_Score_Sum_RPDemo__c / Weight_Lbs_Sum_RPDemo__c * 0.65, 0), 0)')
D = 'Days_Since_Last_Order_RPDemo__c'
field(A, 'Recency_Points_RPDemo__c', 'Recency', 'Formula', returns='Number', blanks='BlankAsBlank',
      formula=f'IF(ISBLANK(Last_Order_Date_RPDemo__c), 0, IF({D} <= 30, 20, IF({D} <= 60, 15, IF({D} <= 90, 10, IF({D} <= 180, 5, 0)))))')
field(A, 'Volume_Points_RPDemo__c', 'Volume', 'Formula', returns='Number',
      formula=f'IF({AL} >= 500000, 15, IF({AL} >= 200000, 10, IF({AL} >= 50000, 5, 0)))')
field(A, 'Customer_Score_RPDemo__c', 'Customer Score', 'Formula', returns='Number',
      formula='Product_Performance_Points_RPDemo__c + Recency_Points_RPDemo__c + Volume_Points_RPDemo__c')
field(A, 'Customer_Grade_RPDemo__c', 'Customer Grade', 'Formula', returns='Text',
      formula='IF(Customer_Score_RPDemo__c >= 80, "A", IF(Customer_Score_RPDemo__c >= 60, "B", IF(Customer_Score_RPDemo__c >= 40, "C", "D")))')
field(A, 'Grade_Reason_RPDemo__c', 'Grade Reason', 'Formula', returns='Text', blanks='BlankAsBlank',
      formula=(f'IF({AP} > 0, "Volume " & IF({AL} >= {AP}, "up ", "down ") & TEXT(ROUND(ABS({AL} - {AP}) / {AP} * 100, 0)) & "%. ", "") & '
               'IF(Products_Below_Target_RPDemo__c > 0, TEXT(Products_Below_Target_RPDemo__c) & IF(Products_Below_Target_RPDemo__c = 1, " product", " products") & " below target margin. ", "") & '
               f'IF({D} > 180, "No orders in " & TEXT({D}) & " days.", "")'))

# ---------- Contact ----------
field('Contact', 'Customer_Role_RPDemo__c', 'Customer Role', 'Picklist', values=['Purchasing', 'Plant Manager', 'Quality and Lab', 'Accounts Payable', 'Executive'])
field('Contact', 'Contact_Notes_RPDemo__c', 'Contact Notes', 'LongTextArea', lines=4)

# ---------- Lead ----------
field('Lead', 'Division_of_Interest_RPDemo__c', 'Division of Interest', 'Picklist', **{'global': 'Division_RPDemo__gvs'})
field('Lead', 'Product_Interest_RPDemo__c', 'Product Interest', 'Text', length=255)

# ---------- Opportunity ----------
O = 'Opportunity'
field(O, 'Requested_Product_RPDemo__c', 'Requested Product', 'Text', length=255)
field(O, 'Estimated_Annual_Volume_Lbs_RPDemo__c', 'Estimated Annual Volume (lbs)', 'Number', precision=12, scale=0)
field(O, 'Feasibility_Status_RPDemo__c', 'Feasibility Status', 'Picklist', values=['Not Submitted', 'In Review', 'Approved', 'Declined'])
field(O, 'Feasibility_Submitted_Date_RPDemo__c', 'Feasibility Submitted', 'Date')
field(O, 'Feasibility_Decision_Date_RPDemo__c', 'Feasibility Decision Date', 'Date')
field(O, 'Days_in_Feasibility_RPDemo__c', 'Days in Feasibility', 'Formula', returns='Number', blanks='BlankAsBlank',
      formula='IF(ISBLANK(Feasibility_Submitted_Date_RPDemo__c), NULL, IF(ISBLANK(Feasibility_Decision_Date_RPDemo__c), TODAY(), Feasibility_Decision_Date_RPDemo__c) - Feasibility_Submitted_Date_RPDemo__c)')
field(O, 'Lab_Review_Notes_RPDemo__c', 'Lab Review Notes', 'LongTextArea', lines=4)
field(O, 'Customer_Product_RPDemo__c', 'Customer Product', 'Lookup', to=CP, rlabel='Opportunities', rname='Opportunities_RPDemo')
field(O, 'Outcome_Reason_RPDemo__c', 'Loss Reason', 'Picklist', values=['Price', 'Feasibility Declined', 'Competitor', 'No Decision'])

# ---------- Product ----------
field('Product2', 'Division_RPDemo__c', 'Division', 'Picklist', **{'global': 'Division_RPDemo__gvs'})
field('Product2', 'Product_Category_RPDemo__c', 'Product Category', 'Picklist',
      values=['Textile Auxiliaries', 'Surfactants', 'Dispersants', 'Coatings and Finishes', 'Specialty Additives'])
field('Product2', 'Unit_of_Measure_RPDemo__c', 'Unit of Measure', 'Picklist', values=['lb'], default='lb')
field('Product2', 'Cost_per_Lb_RPDemo__c', 'Cost per Lb', 'Currency', precision=10, scale=2)
field('Product2', 'Target_Margin_per_Lb_RPDemo__c', 'Target Margin per Lb', 'Currency', precision=10, scale=2)
field('Product2', 'Quote_Only_RPDemo__c', 'Quote Only', 'Checkbox')

# ---------- Quote and lines ----------
field('Quote', 'Decline_Reason_RPDemo__c', 'Decline Reason', 'Picklist', values=['Price', 'Competitor', 'No Response'])
field('Quote', 'Total_Lbs_RPDemo__c', 'Total Lbs', 'Summary', op='sum', summarized='QuoteLineItem.Quantity', fk='QuoteLineItem.QuoteId')
Q = 'QuoteLineItem'
field(Q, 'Cost_per_Lb_RPDemo__c', 'Cost per Lb', 'Formula', returns='Currency', formula='Product2.Cost_per_Lb_RPDemo__c')
field(Q, 'Target_Margin_per_Lb_RPDemo__c', 'Target Margin per Lb', 'Formula', returns='Currency', formula='Product2.Target_Margin_per_Lb_RPDemo__c')
field(Q, 'Margin_per_Lb_RPDemo__c', 'Margin per Lb', 'Formula', returns='Currency', formula='UnitPrice - Product2.Cost_per_Lb_RPDemo__c')
field(Q, 'Below_Target_RPDemo__c', 'Below Target', 'Formula', returns='Checkbox',
      formula='UnitPrice - Product2.Cost_per_Lb_RPDemo__c < Product2.Target_Margin_per_Lb_RPDemo__c')

from lib import *
from objects import CP, PH
import ui
from ui import OUR_RTS, SDO_RTS

# ---------- page layouts ----------
LAYOUTS = {}
RO = {'Readonly'}
def layout(obj, name, sections, related, rtkey=None, actions=('Edit',)):
    secs = ''
    for label, style, cols in sections:
        cc = ''
        for col in cols:
            items = ''.join(f'\n                <layoutItems>\n                    <behavior>{b}</behavior>\n                    <field>{f}</field>\n                </layoutItems>' for f, b in col)
            cc += f'\n            <layoutColumns>{items}\n            </layoutColumns>'
        secs += f'''
    <layoutSections>
        <customLabel>true</customLabel>
        <detailHeading>true</detailHeading>
        <editHeading>true</editHeading>
        <label>{esc(label)}</label>{cc}
        <style>{style}</style>
    </layoutSections>'''
    pa = ''.join(f'\n        <platformActionListItems>\n            <actionName>{a}</actionName>\n            <actionType>{"StandardButton" if a == "Edit" else "QuickAction"}</actionType>\n            <sortOrder>{i}</sortOrder>\n        </platformActionListItems>' for i, a in enumerate(actions))
    pal = f'\n    <platformActionList>\n        <actionListContext>Record</actionListContext>{pa}\n    </platformActionList>'
    rl = pal + ''.join(f'\n    <relatedLists>\n        <relatedList>{r}</relatedList>\n    </relatedLists>' for r in related)
    body = (secs.lstrip('\n') + rl +
            '\n    <showEmailCheckbox>false</showEmailCheckbox>\n    <showHighlightsPanel>true</showHighlightsPanel>'
            '\n    <showInteractionLogPanel>false</showInteractionLogPanel>\n    <showRunAssignmentRulesCheckbox>false</showRunAssignmentRulesCheckbox>'
            '\n    <showSubmitAndAttachButton>false</showSubmitAndAttachButton>')
    full = f'{obj}-{name}'
    write(f'{P}/layouts/{full}.layout-meta.xml', wrap('Layout', body))
    add('Layout', full)
    LAYOUTS[rtkey or obj] = full
E, R, Q = 'Edit', 'Required', 'Readonly'
two = 'TwoColumnsTopToBottom'; one = 'OneColumn'
layout('Account', 'MFG Customer (RPDemo)', [
    ('Account Information', two, [[('Name', R), ('OwnerId', E), ('Industry', E), ('Divisions_RPDemo__c', Q)], [('Phone', E), ('Website', E), ('ParentId', E)]]),
    ('Relationship Summary', one, [[('Relationship_Summary_RPDemo__c', E)]]),
    ('Customer Grade', two, [[('Customer_Grade_RPDemo__c', Q), ('Customer_Score_Display_RPDemo__c', Q), ('Buying_Trend_Display_RPDemo__c', Q), ('Margin_vs_Target_Display_RPDemo__c', Q),
                              ('Last_Ordered_Display_RPDemo__c', Q), ('Account_Size_Display_RPDemo__c', Q)],
                             [('Relationship_Strength_RPDemo__c', E), ('Growth_Potential_RPDemo__c', E), ('Competitive_Pressure_RPDemo__c', E)]]),
    ('ERP Accounts', two, [[('Chempax_Customer_ID_RPDemo__c', E), ('Sage_Customer_ID_RPDemo__c', E)], [('NetSuite_Customer_ID_RPDemo__c', E)]]),
    ('Address', two, [[('BillingAddress', E)], [('ShippingAddress', E)]])],
    ['RelatedContactList', f'{CP}.Account_RPDemo__c', 'RelatedOpportunityList', 'RelatedNoteList', 'RelatedActivityList', 'RelatedHistoryList'],
    'Account.MFG_Customer_RPDemo', actions=('Edit', 'LogACall', 'NewTask', 'NewEvent'))
layout('Contact', 'MFG Contact (RPDemo)', [
    ('Contact Information', two, [[('Name', R), ('AccountId', E), ('Title', E), ('Customer_Role_RPDemo__c', E)],
                                  [('Email', E), ('Phone', E), ('MobilePhone', E), ('OwnerId', E)]]),
    ('Relationship Notes', one, [[('Contact_Notes_RPDemo__c', E)]])],
    ['RelatedOpportunityList', 'RelatedNoteList', 'RelatedActivityList', 'RelatedHistoryList'], 'Contact.MFG_Contact_RPDemo', actions=('Edit', 'LogACall', 'NewTask', 'NewEvent'))
layout('Lead', 'MFG Lead (RPDemo)', [
    ('Lead Information', two, [[('Name', R), ('Title', E), ('Email', E), ('Phone', E)],
                               [('Company', R), ('Status', R), ('LeadSource', E), ('OwnerId', E)]]),
    ('Company Profile', two, [[('Industry', E), ('AnnualRevenue', E)], [('NumberOfEmployees', E), ('Address', E)]]),
    ('Interest', two, [[('Division_of_Interest_RPDemo__c', E)], [('Product_Interest_RPDemo__c', E)]])],
    ['RelatedActivityList', 'RelatedHistoryList'], 'Lead.MFG_Lead_RPDemo', actions=('Edit', 'LogACall', 'NewTask', 'NewEvent'))
opp_info = ('Opportunity Information', two, [[('Name', R), ('AccountId', E), ('OwnerId', E)], [('StageName', R), ('CloseDate', R), ('Amount', E), ('Probability', E)]])
opp_out = ('Outcome', one, [[('Outcome_Reason_RPDemo__c', E)]])
opp_rel = ['RelatedQuoteList', 'RelatedFileList', 'RelatedNoteList', 'RelatedActivityList', 'RelatedHistoryList']
layout('Opportunity', 'MFG New Product (RPDemo)', [opp_info,
    ('Product Request', two, [[('Requested_Product_RPDemo__c', E)], [('Estimated_Annual_Volume_Lbs_RPDemo__c', E)]]),
    ('Lab Feasibility', two, [[('Feasibility_Status_RPDemo__c', E), ('Feasibility_Submitted_Date_RPDemo__c', E)],
                              [('Feasibility_Decision_Date_RPDemo__c', E), ('Days_in_Feasibility_RPDemo__c', Q)]]),
    ('Lab Review Notes', one, [[('Lab_Review_Notes_RPDemo__c', E)]]), opp_out], opp_rel, 'Opportunity.New_Product_RPDemo', actions=('Edit', 'LogACall', 'NewTask', 'NewEvent'))
layout('Opportunity', 'MFG Existing Product (RPDemo)', [opp_info,
    ('Product and Volume', two, [[('Customer_Product_RPDemo__c', E)], [('Estimated_Annual_Volume_Lbs_RPDemo__c', E)]]), opp_out],
    opp_rel, 'Opportunity.Existing_Product_RPDemo', actions=('Edit', 'LogACall', 'NewTask', 'NewEvent'))
layout('Quote', 'MFG Quote (RPDemo)', [
    ('Quote Information', two, [[('Name', R), ('OpportunityId', E), ('AccountId', Q)], [('Status', E), ('ExpirationDate', E), ('ContactId', E)]]),
    ('Totals', two, [[('Subtotal', Q)], [('Total_Lbs_RPDemo__c', Q)]]),
    ('Outcome', one, [[('Decline_Reason_RPDemo__c', E)]])],
    ['RelatedQuoteLineItemList', 'RelatedQuoteDocumentList', 'RelatedActivityList', 'RelatedHistoryList'], 'Quote.MFG_Quote_RPDemo')
layout('Product2', 'MFG Product (RPDemo)', [
    ('Product Information', two, [[('Name', R), ('ProductCode', E), ('Product_Category_RPDemo__c', E)],
                                  [('Division_RPDemo__c', E), ('Unit_of_Measure_RPDemo__c', E), ('IsActive', E), ('Quote_Only_RPDemo__c', E)]]),
    ('Cost and Margin', two, [[('Cost_per_Lb_RPDemo__c', E)], [('Target_Margin_per_Lb_RPDemo__c', E)]])],
    [f'{CP}.Product_RPDemo__c', 'RelatedStandardPriceList', 'RelatedPricebookEntryList'], 'Product2.MFG_Product_RPDemo')
layout(CP, 'Customer Product Layout', [
    ('Customer Product', two, [[('Name', R), ('Account_RPDemo__c', R), ('Product_RPDemo__c', E)], [('Division_RPDemo__c', E), ('ERP_Source_RPDemo__c', E)]]),
    ('Purchasing', two, [[('First_Order_Date_RPDemo__c', E), ('Last_Order_Date_RPDemo__c', E), ('Total_Lbs_RPDemo__c', Q), ('Total_Revenue_RPDemo__c', Q)],
                         [('Avg_Price_per_Lb_RPDemo__c', Q), ('Last_Price_per_Lb_RPDemo__c', E), ('Avg_Margin_per_Lb_RPDemo__c', Q), ('Total_Margin_RPDemo__c', Q)]]),
    ('Trend', two, [[('Lbs_Last_12_Months_RPDemo__c', E), ('Lbs_Prior_12_Months_RPDemo__c', E), ('Trend_RPDemo__c', Q)],
                    [('Margin_per_Lb_12_Months_RPDemo__c', Q), ('Target_Margin_per_Lb_RPDemo__c', E), ('Below_Target_RPDemo__c', Q)]]),
    ('Product Notes', one, [[('Product_Notes_RPDemo__c', E)]])],
    [f'{PH}.Customer_Product_RPDemo__c', 'Opportunity.Customer_Product_RPDemo__c'])
layout(PH, 'Purchase History Layout', [
    ('Order', two, [[('Name', R), ('ERP_Order_Number_RPDemo__c', E), ('Order_Date_RPDemo__c', E), ('Customer_Product_RPDemo__c', R)],
                    [('Account_RPDemo__c', E), ('Product_RPDemo__c', E), ('Division_RPDemo__c', E), ('ERP_Source_RPDemo__c', E)]]),
    ('Amounts', two, [[('Lbs_RPDemo__c', E), ('Price_per_Lb_RPDemo__c', E), ('Cost_per_Lb_RPDemo__c', E)],
                      [('Revenue_RPDemo__c', Q), ('Margin_RPDemo__c', Q), ('Margin_per_Lb_RPDemo__c', Q)]])], [])

# ---------- list views ----------
def lv(obj, name, label, columns, filters, scope='Everything', booleanFilter=None):
    c = ''.join(f'\n    <columns>{x}</columns>' for x in columns)
    bf = f'\n    <booleanFilter>{booleanFilter}</booleanFilter>' if booleanFilter else ''
    f = ''.join(f'\n    <filters>\n        <field>{a}</field>\n        <operation>{o}</operation>\n        <value>{esc(v)}</value>\n    </filters>' for a, o, v in filters)
    assert len(label) <= 40, label
    write(f'{P}/objects/{obj}/listViews/{name}.listView-meta.xml',
          wrap('ListView', f'    <fullName>{name}</fullName>{bf}{c}\n    <filterScope>{scope}</filterScope>{f}\n    <label>{esc(label)}</label>'))
    add('ListView', f'{obj}.{name}')
X = 'MFG Chemical – '
acc_cols = ['ACCOUNT.NAME', 'Customer_Grade_RPDemo__c', 'Divisions_RPDemo__c', 'Last_Order_Date_RPDemo__c', 'Lbs_Last_12_Months_RPDemo__c', 'Trend_RPDemo__c', 'CORE.USERS.ALIAS']
art = ('ACCOUNT.RECORDTYPE', 'equals', 'Account.MFG_Customer_RPDemo')
lv('Account', 'MFG_All_Customers_RPDemo', X + 'All Customers', acc_cols, [art])
lv('Account', 'MFG_My_Customers_RPDemo', X + 'My Customers', acc_cols, [art], scope='Mine')
lv('Account', 'MFG_Grade_A_and_B_RPDemo', X + 'Grade A and B', acc_cols, [art, ('Customer_Grade_RPDemo__c', 'equals', 'A,B')])
lv('Account', 'MFG_Needs_Attention_RPDemo', X + 'Needs Attention', acc_cols, [art, ('Customer_Grade_RPDemo__c', 'equals', 'C,D')])
lv('Account', 'MFG_No_Orders_6_Months_RPDemo', X + 'No Orders 6+ Months', acc_cols, [art, ('Days_Since_Last_Order_RPDemo__c', 'greaterThan', '180')])
lv('Account', 'MFG_Buys_MFG_and_HPP_RPDemo', X + 'Buys from MFG and HPP', acc_cols, [art, ('Divisions_RPDemo__c', 'contains', 'MFG'), ('Divisions_RPDemo__c', 'contains', 'HPP')])
lv('Account', 'MFG_NetSuite_Only_RPDemo', X + 'NetSuite Integration Only', acc_cols, [art, ('Divisions_RPDemo__c', 'equals', 'NetSuite')])
lead_cols = ['FULL_NAME', 'LEAD.COMPANY', 'LEAD.STATUS', 'LEAD.LEAD_SOURCE', 'Division_of_Interest_RPDemo__c', 'Product_Interest_RPDemo__c', 'CORE.USERS.ALIAS']
lrt = ('LEAD.RECORDTYPE', 'equals', 'Lead.MFG_Lead_RPDemo')
lv('Lead', 'MFG_All_Leads_RPDemo', X + 'All Leads', lead_cols, [lrt])
lv('Lead', 'MFG_My_Open_Leads_RPDemo', X + 'My Open Leads', lead_cols, [lrt, ('LEAD.STATUS', 'notEqual', 'Unqualified')], scope='Mine')
lv('Lead', 'MFG_ZoomInfo_Leads_RPDemo', X + 'ZoomInfo Leads', lead_cols, [lrt, ('LEAD.LEAD_SOURCE', 'equals', 'ZoomInfo')])
lv('Lead', 'MFG_Not_Yet_Contacted_RPDemo', X + 'Not Yet Contacted', lead_cols, [lrt, ('LEAD.STATUS', 'equals', 'New')])
con_cols = ['FULL_NAME', 'ACCOUNT.NAME', 'CONTACT.TITLE', 'Customer_Role_RPDemo__c', 'CONTACT.PHONE1', 'CONTACT.EMAIL']
crt = ('CONTACT.RECORDTYPE', 'equals', 'Contact.MFG_Contact_RPDemo')
lv('Contact', 'MFG_All_Contacts_RPDemo', X + 'All Contacts', con_cols, [crt])
lv('Contact', 'MFG_Purchasing_Contacts_RPDemo', X + 'Buyers and Purchasing', con_cols, [crt, ('Customer_Role_RPDemo__c', 'equals', 'Purchasing')])
lv('Contact', 'MFG_Quality_Lab_Contacts_RPDemo', X + 'Quality and Lab Contacts', con_cols, [crt, ('Customer_Role_RPDemo__c', 'equals', 'Quality and Lab')])
opp_cols = ['OPPORTUNITY.NAME', 'ACCOUNT.NAME', 'OPPORTUNITY.RECORDTYPE', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT', 'Estimated_Annual_Volume_Lbs_RPDemo__c', 'OPPORTUNITY.CLOSE_DATE', 'CORE.USERS.ALIAS']
both = ('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.New_Product_RPDemo,Opportunity.Existing_Product_RPDemo')
opn = ('OPPORTUNITY.CLOSED', 'equals', '0')
lv('Opportunity', 'MFG_All_Open_RPDemo', X + 'All Open', opp_cols, [both, opn])
lv('Opportunity', 'MFG_New_Product_RPDemo', X + 'New Product', opp_cols, [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.New_Product_RPDemo'), opn])
lv('Opportunity', 'MFG_Existing_Product_RPDemo', X + 'Existing Product', opp_cols, [('OPPORTUNITY.RECORDTYPE', 'equals', 'Opportunity.Existing_Product_RPDemo'), opn])
lv('Opportunity', 'MFG_In_Feasibility_RPDemo', X + 'In Feasibility Review', opp_cols + ['Days_in_Feasibility_RPDemo__c'], [both, ('OPPORTUNITY.STAGE_NAME', 'equals', 'Feasibility Review')])
lv('Opportunity', 'MFG_Closing_This_Quarter_RPDemo', X + 'Closing This Quarter', opp_cols, [both, opn, ('OPPORTUNITY.CLOSE_DATE', 'equals', 'THIS_QUARTER')])
lv('Opportunity', 'MFG_Closed_This_Year_RPDemo', X + 'Closed This Year', opp_cols, [both, ('OPPORTUNITY.CLOSED', 'equals', '1'), ('OPPORTUNITY.CLOSE_DATE', 'equals', 'THIS_YEAR')])
q_cols = ['QUOTE.NAME', 'QUOTE.QUOTENUMBER', 'QUOTE.STATUS', 'QUOTE.SUBTOTAL', 'Total_Lbs_RPDemo__c', 'QUOTE.EXPIRATIONDATE']
qrt = ('QUOTE.RECORDTYPE', 'equals', 'Quote.MFG_Quote_RPDemo')
lv('Quote', 'MFG_All_Quotes_RPDemo', X + 'All Quotes', q_cols, [qrt])
lv('Quote', 'MFG_Open_Quotes_RPDemo', X + 'Open Quotes', q_cols, [qrt, ('QUOTE.STATUS', 'equals', 'Draft,Presented')])
lv('Quote', 'MFG_Accepted_Quotes_RPDemo', X + 'Accepted', q_cols, [qrt, ('QUOTE.STATUS', 'equals', 'Accepted')])
lv('Quote', 'MFG_Denied_Quotes_RPDemo', X + 'Denied', q_cols + ['Decline_Reason_RPDemo__c'], [qrt, ('QUOTE.STATUS', 'equals', 'Denied')])
p_cols = ['PRODUCT2.NAME', 'PRODUCT2.CUSTOMER_PRODUCT_ID', 'Product_Category_RPDemo__c', 'Division_RPDemo__c', 'Cost_per_Lb_RPDemo__c', 'Target_Margin_per_Lb_RPDemo__c', 'Quote_Only_RPDemo__c']
prt = ('Division_RPDemo__c', 'notEqual', '')
lv('Product2', 'MFG_All_Products_RPDemo', X + 'All Products', p_cols, [prt])
lv('Product2', 'MFG_MFG_Division_RPDemo', X + 'MFG Division', p_cols, [prt, ('Division_RPDemo__c', 'equals', 'MFG')])
lv('Product2', 'MFG_HPP_Division_RPDemo', X + 'HPP Division', p_cols, [prt, ('Division_RPDemo__c', 'equals', 'HPP')])
lv('Product2', 'MFG_NetSuite_Products_RPDemo', X + 'NetSuite Integration', p_cols, [prt, ('Division_RPDemo__c', 'equals', 'NetSuite Integration')])
lv('Product2', 'MFG_Quote_Only_RPDemo', X + 'Quote Only', p_cols, [prt, ('Quote_Only_RPDemo__c', 'equals', '1')])
lv('Product2', 'MFG_Price_List_RPDemo', X + 'Price List', ['PRODUCT2.NAME', 'Division_RPDemo__c', 'Product_Category_RPDemo__c', 'Published_Price_RPDemo__c'], [prt])
cp_cols = ['NAME', 'Account_RPDemo__c', 'Product_RPDemo__c', 'ERP_Source_RPDemo__c', 'Last_Order_Date_RPDemo__c', 'Lbs_Last_12_Months_RPDemo__c', 'Trend_RPDemo__c', 'Margin_per_Lb_12_Months_RPDemo__c']
lv(CP, 'MFG_All_Customer_Products_RPDemo', X + 'All', cp_cols, [])
lv(CP, 'MFG_Declining_Volume_RPDemo', X + 'Declining Volume', cp_cols, [('Volume_Trend_RPDemo__c', 'lessThan', '0')])
lv(CP, 'MFG_Below_Target_Margin_RPDemo', X + 'Below Target Margin', cp_cols + ['Target_Margin_per_Lb_RPDemo__c'], [('Below_Target_RPDemo__c', 'equals', '1')])
for s in ['Chempax', 'Sage', 'NetSuite']:
    lv(CP, f'MFG_{s}_RPDemo', X + s, cp_cols, [('ERP_Source_RPDemo__c', 'equals', s)])

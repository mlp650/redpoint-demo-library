from lib import *
import re
from objects import CP, PH
V = '/home/claude/w/vanilla'
def enc(v): return v.replace('.', '%2E').replace(',', '%2C').replace("'", '%27').replace('/', '%2F').replace('&', '%26').replace('(', '%28').replace(')', '%29')
def readvals(path):
    import html as _h; t = open(path).read(); return [_h.unescape(x) for x in re.findall(r'<fullName>(.*?)</fullName>', t)]

# ---------- standard value sets: the SDO's full list plus ours ----------
t = open(f'{V}/standardValueSets/OpportunityStage.standardValueSet-meta.xml').read()
new = [('Qualified', 10, 'Pipeline'), ('Feasibility Review', 25, 'Pipeline'), ('Sample / Evaluation', 45, 'BestCase'), ('Pricing Review', 50, 'BestCase'),
       ('Commercial Review', 70, 'BestCase'), ('Price Negotiation', 75, 'BestCase')]
ins = ''.join(f'''    <standardValue>
        <fullName>{esc(n)}</fullName>
        <default>false</default>
        <label>{esc(n)}</label>
        <closed>false</closed>
        <forecastCategory>{fc}</forecastCategory>
        <probability>{p}</probability>
        <won>false</won>
    </standardValue>
''' for n, p, fc in new)
i = t.find('    <standardValue>\n        <fullName>Closed Won')
write(f'{P}/standardValueSets/OpportunityStage.standardValueSet-meta.xml', t[:i] + ins + t[i:])
add('StandardValueSet', 'OpportunityStage')
t = open(f'{V}/standardValueSets/LeadSource.standardValueSet-meta.xml').read()
ins = ''.join(f'    <standardValue>\n        <fullName>{n}</fullName>\n        <default>false</default>\n        <label>{n}</label>\n    </standardValue>\n' for n in ['LinkedIn', 'ZoomInfo'])
i = t.rfind('</StandardValueSet>')
write(f'{P}/standardValueSets/LeadSource.standardValueSet-meta.xml', t[:i] + ins + t[i:])
add('StandardValueSet', 'LeadSource')
INDUSTRY = readvals(f'{V}/standardValueSets/Industry.standardValueSet-meta.xml')
LEADSOURCE = readvals(f'{V}/standardValueSets/LeadSource.standardValueSet-meta.xml') + ['LinkedIn', 'ZoomInfo']

# ---------- business processes ----------
def bp(obj, name, values, default=None, desc=''):
    vals = ''.join(f'\n    <values>\n        <fullName>{esc(enc(v))}</fullName>\n        <default>{"true" if v == default else "false"}</default>\n    </values>' for v in values)
    write(f'{P}/objects/{obj}/businessProcesses/{name}.businessProcess-meta.xml',
          wrap('BusinessProcess', f'    <fullName>{name}</fullName>\n    <description>{esc(desc)}</description>\n    <isActive>true</isActive>{vals}'))
    add('BusinessProcess', f'{obj}.{name}')
NEWP = ['Qualified', 'Feasibility Review', 'Sample / Evaluation', 'Commercial Review', 'Closed Won', 'Closed Lost']
EXP = ['Qualified', 'Pricing Review', 'Price Negotiation', 'Closed Won', 'Closed Lost']
bp('Opportunity', 'New_Product_RPDemo', NEWP, desc='New chemical requests: lab feasibility before any quote.')
bp('Opportunity', 'Existing_Product_RPDemo', EXP, desc='Pricing and volume on products the customer already buys.')
bp('Lead', 'MFG_Lead_RPDemo', ['New', 'Working', 'Qualified', 'Unqualified', 'Converted'], default='New', desc='MFG lead process.')

# ---------- record types ----------
DIV = ['MFG', 'HPP', 'NetSuite Integration']; ERP = ['Chempax', 'Sage', 'NetSuite']
def rt(obj, name, label, desc, compact=None, process=None, picks=None):
    b = [f'    <fullName>{name}</fullName>', '    <active>true</active>']
    if process: b.append(f'    <businessProcess>{process}</businessProcess>')
    if compact: b.append(f'    <compactLayoutAssignment>{compact}</compactLayoutAssignment>')
    b += [f'    <description>{esc(desc)}</description>', f'    <label>{esc(label)}</label>']
    for pk, vals in (picks or {}).items():
        v = ''.join(f'\n        <values>\n            <fullName>{esc(enc(x))}</fullName>\n            <default>false</default>\n        </values>' for x in vals)
        b.append(f'    <picklistValues>\n        <picklist>{pk}</picklist>{v}\n    </picklistValues>')
    write(f'{P}/objects/{obj}/recordTypes/{name}.recordType-meta.xml', wrap('RecordType', '\n'.join(b)))
    add('RecordType', f'{obj}.{name}')
rt('Account', 'MFG_Customer_RPDemo', 'MFG Customer', 'MFG Chemical customer accounts.', 'MFG_Customer_RPDemo', picks={'Industry': INDUSTRY, 'Relationship_Strength_RPDemo__c': ['Strong', 'Steady', 'At Risk'], 'Growth_Potential_RPDemo__c': ['High', 'Medium', 'Low'], 'Competitive_Pressure_RPDemo__c': ['Low', 'Moderate', 'High']})
rt('Contact', 'MFG_Contact_RPDemo', 'MFG Contact', 'People at MFG customers.', 'MFG_Contact_RPDemo',
   picks={'Customer_Role_RPDemo__c': ['Purchasing', 'Plant Manager', 'Quality and Lab', 'Accounts Payable', 'Executive']})
rt('Lead', 'MFG_Lead_RPDemo', 'MFG Lead', 'Prospects for MFG Chemical.', 'MFG_Lead_RPDemo', process='MFG_Lead_RPDemo',
   picks={'Division_of_Interest_RPDemo__c': DIV, 'Industry': INDUSTRY, 'LeadSource': LEADSOURCE})
OPP_PICKS = {'Feasibility_Status_RPDemo__c': ['Not Submitted', 'In Review', 'Approved', 'Declined'],
             'LeadSource': LEADSOURCE, 'Outcome_Reason_RPDemo__c': ['Price', 'Feasibility Declined', 'Competitor', 'No Decision']}
rt('Opportunity', 'New_Product_RPDemo', 'New Product', 'A new chemical the customer wants. Goes through lab feasibility.',
   'MFG_Opportunity_RPDemo', process='New_Product_RPDemo', picks=OPP_PICKS)
rt('Opportunity', 'Existing_Product_RPDemo', 'Existing Product', 'Pricing, volume and win-backs on products the customer already buys.',
   'MFG_Opportunity_RPDemo', process='Existing_Product_RPDemo', picks=OPP_PICKS)
rt('Quote', 'MFG_Quote_RPDemo', 'MFG Quote', 'Quotes priced per lb.', 'MFG_Quote_RPDemo',
   picks={'Decline_Reason_RPDemo__c': ['Price', 'Competitor', 'No Response']})
rt('Product2', 'MFG_Product_RPDemo', 'MFG Product', 'MFG Chemical products sold by the lb.', 'MFG_Product_RPDemo',
   picks={'Division_RPDemo__c': DIV, 'Product_Category_RPDemo__c': ['Surfactants', 'Coatings Additives', 'Polymers', 'Esters', 'Mining and Energy', 'Water Treatment', 'Solid Water Treatment'],
          'Unit_of_Measure_RPDemo__c': ['lb']})
OUR_RTS = ['Account.MFG_Customer_RPDemo', 'Contact.MFG_Contact_RPDemo', 'Lead.MFG_Lead_RPDemo', 'Opportunity.New_Product_RPDemo',
           'Opportunity.Existing_Product_RPDemo', 'Quote.MFG_Quote_RPDemo', 'Product2.MFG_Product_RPDemo']
import os
SDO_RTS = [f'{o}.{f.replace(".recordType-meta.xml", "")}' for o in ['Account', 'Contact', 'Lead', 'Opportunity', 'Quote']
           if os.path.isdir(f'{V}/objects/{o}/recordTypes') for f in sorted(os.listdir(f'{V}/objects/{o}/recordTypes'))]

# ---------- compact layouts ----------
def compact(obj, name, fields):
    f = ''.join(f'\n    <fields>{x}</fields>' for x in fields)
    write(f'{P}/objects/{obj}/compactLayouts/{name}.compactLayout-meta.xml',
          wrap('CompactLayout', f'    <fullName>{name}</fullName>{f}\n    <label>MFG (RPDemo)</label>'))
    add('CompactLayout', f'{obj}.{name}')
compact('Account', 'MFG_Customer_RPDemo', ['Name', 'OwnerId', 'Customer_Grade_RPDemo__c', 'Last_Order_Date_RPDemo__c', 'Divisions_RPDemo__c', 'Phone'])
compact('Contact', 'MFG_Contact_RPDemo', ['Name', 'AccountId', 'Title', 'Customer_Role_RPDemo__c', 'Phone', 'Email'])
compact('Lead', 'MFG_Lead_RPDemo', ['Name', 'Company', 'LeadSource', 'Status', 'Division_of_Interest_RPDemo__c', 'OwnerId'])
compact('Opportunity', 'MFG_Opportunity_RPDemo', ['Name', 'AccountId', 'Amount', 'Estimated_Annual_Volume_Lbs_RPDemo__c', 'CloseDate', 'OwnerId'])
compact('Quote', 'MFG_Quote_RPDemo', ['Name', 'Status', 'Subtotal', 'Total_Lbs_RPDemo__c', 'ExpirationDate'])
compact('Product2', 'MFG_Product_RPDemo', ['Name', 'ProductCode', 'Division_RPDemo__c', 'Quote_Only_RPDemo__c'])
compact(CP, 'MFG_Customer_Product_RPDemo', ['Name', 'ERP_Source_RPDemo__c', 'Trend_RPDemo__c', 'Last_Order_Date_RPDemo__c'])
p = f'{OUT}/{P}/objects/{CP}/{CP}.object-meta.xml'
s = open(p).read().replace('<compactLayoutAssignment>SYSTEM</compactLayoutAssignment>', '<compactLayoutAssignment>MFG_Customer_Product_RPDemo</compactLayoutAssignment>')
open(p, 'w').write(s)

# ---------- paths ----------
def path(name, label, entity, fieldname, rtname, steps):
    st = ''
    for value, fields, info in steps:
        fl = ''.join(f'\n        <fieldNames>{f}</fieldNames>' for f in fields)
        st += f'\n    <pathAssistantSteps>{fl}\n        <info>{esc("<p>" + info + "</p>")}</info>\n        <picklistValueName>{esc(value)}</picklistValueName>\n    </pathAssistantSteps>'
    write(f'{P}/pathAssistants/{name}.pathAssistant-meta.xml', wrap('PathAssistant',
          f'    <active>true</active>\n    <entityName>{entity}</entityName>\n    <fieldName>{fieldname}</fieldName>\n    <masterLabel>{esc(label)}</masterLabel>{st}\n    <recordTypeName>{rtname}</recordTypeName>'))
    add('PathAssistant', name)
path('MFG_New_Product_Path_RPDemo', 'MFG New Product (RPDemo)', 'Opportunity', 'StageName', 'New_Product_RPDemo', [
    ('Qualified', ['Requested_Product_RPDemo__c', 'Estimated_Annual_Volume_Lbs_RPDemo__c'], 'Capture what the customer is asking for and the volume they expect.'),
    ('Feasibility Review', ['Feasibility_Status_RPDemo__c', 'Feasibility_Submitted_Date_RPDemo__c', 'Lab_Review_Notes_RPDemo__c'], 'Send the request to the lab with a review task. The lab records its answer here.'),
    ('Sample / Evaluation', ['Feasibility_Decision_Date_RPDemo__c'], 'The lab approved it. Track the sample and the customer trial.'),
    ('Commercial Review', ['Amount'], 'Price it per lb against the target margin and send the quote.'),
    ('Closed Lost', ['Outcome_Reason_RPDemo__c'], 'Record why it was lost, including a lab decline.')])
path('MFG_Existing_Product_Path_RPDemo', 'MFG Existing Product (RPDemo)', 'Opportunity', 'StageName', 'Existing_Product_RPDemo', [
    ('Qualified', ['Customer_Product_RPDemo__c', 'Estimated_Annual_Volume_Lbs_RPDemo__c'], 'Link the customer product so its price, margin and trend are on hand.'),
    ('Pricing Review', ['Amount', 'Estimated_Annual_Volume_Lbs_RPDemo__c'], 'Price per lb against the last price paid and the target margin before anything goes out.'),
    ('Price Negotiation', ['Outcome_Reason_RPDemo__c'], 'Every revision is a new quote, so the full pricing history stays on the deal.'),
    ('Closed Lost', ['Outcome_Reason_RPDemo__c'], 'Record why. Price and competitor losses feed the margin conversation.')])
path('MFG_Lead_Path_RPDemo', 'MFG Lead (RPDemo)', 'Lead', 'Status', 'MFG_Lead_RPDemo', [
    ('New', ['LeadSource', 'Division_of_Interest_RPDemo__c'], 'New prospect. ZoomInfo fills in the company profile.'),
    ('Working', ['Product_Interest_RPDemo__c'], 'Capture what they need. It becomes the requested product on conversion.')])

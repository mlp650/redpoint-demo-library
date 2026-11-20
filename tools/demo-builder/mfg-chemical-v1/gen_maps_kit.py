"""MFG Maps mobile kit: just enough of the MFG demo to run the Maps story in a shared org (the Max Trans org).
Adds plain fields (no formulas, no profile changes, no org-wide picklist changes) and loads the MFG accounts, prospects
and open deals with their tooltip values stamped from the same generated data as mfg-sdo."""
import io, contextlib, csv, os, json, shutil
from lib import esc, HDR, NS
ROOT = '/home/claude/kit'; K = 'archive/mfg-chemical/maps-kit'; MD = f'{K}/main/default'
shutil.rmtree(ROOT, ignore_errors=True)
def write(rel, text):
    p = os.path.join(ROOT, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', newline='\n').write(text)
FIELDS, MAN = [], {}
def man(t, m): MAN.setdefault(t, set()).add(m)
def fld(obj, api, label, ftype, help_=None, **kw):
    b = [f'<fullName>{api}</fullName>']
    if help_: b.append(f'<inlineHelpText>{esc(help_)}</inlineHelpText>')
    b.append(f'<label>{esc(label)}</label>')
    if ftype == 'Text': b += [f'<length>{kw.get("length", 255)}</length>', '<required>false</required>', '<type>Text</type>', '<unique>false</unique>']
    elif ftype == 'Date': b += ['<required>false</required>', '<type>Date</type>']
    elif ftype == 'Number': b += ['<precision>12</precision>', '<required>false</required>', '<scale>0</scale>', '<type>Number</type>', '<unique>false</unique>']
    elif ftype == 'Picklist':
        vals = ''.join(f'<value><fullName>{esc(v)}</fullName><default>false</default><label>{esc(v)}</label></value>' for v in kw['values'])
        b += ['<required>false</required>', '<type>Picklist</type>', f'<valueSet><restricted>true</restricted><valueSetDefinition><sorted>false</sorted>{vals}</valueSetDefinition></valueSet>']
    write(f'{MD}/objects/{obj}/fields/{api}.field-meta.xml', f'{HDR}<CustomField {NS}>\n    ' + '\n    '.join(b) + '\n</CustomField>\n')
    man('CustomField', f'{obj}.{api}'); FIELDS.append(f'{obj}.{api}')
A, L, O = 'Account', 'Lead', 'Opportunity'
fld(A, 'MFG_Grade_RPDemo__c', 'MFG Customer Grade', 'Picklist', 'Grade from purchase history plus rep assessment.', values=['A', 'B', 'C', 'D'])
fld(A, 'MFG_Score_RPDemo__c', 'MFG Score', 'Text', length=20)
fld(A, 'MFG_Last_Order_RPDemo__c', 'MFG Last Order', 'Date')
fld(A, 'MFG_Buying_Trend_RPDemo__c', 'MFG Buying Trend', 'Text', 'Pounds bought in the last 12 months vs the 12 before.', length=60)
fld(A, 'MFG_Margin_vs_Target_RPDemo__c', 'MFG Margin vs Target', 'Text', 'Products earning their target margin per lb.', length=80)
fld(A, 'MFG_Divisions_RPDemo__c', 'MFG Divisions', 'Text', length=60)
fld(L, 'MFG_Lead_Source_RPDemo__c', 'MFG Lead Source', 'Picklist', values=['ZoomInfo', 'LinkedIn', 'Referral', 'Website'])
fld(L, 'MFG_Division_of_Interest_RPDemo__c', 'MFG Division of Interest', 'Text', length=40)
fld(L, 'MFG_Product_Interest_RPDemo__c', 'MFG Product Interest', 'Text', length=255)
fld(O, 'MFG_Deal_Type_RPDemo__c', 'MFG Deal Type', 'Picklist', values=['New Product', 'Existing Product'])
fld(O, 'MFG_Stage_RPDemo__c', 'MFG Stage', 'Text', length=40)
fld(O, 'MFG_Est_Annual_Volume_Lbs_RPDemo__c', 'MFG Est. Annual Volume (lbs)', 'Number')
fld(O, 'MFG_Days_in_Feasibility_RPDemo__c', 'MFG Days in Feasibility', 'Number')
for o in [A, L, O]: man('CustomField', f'{o}.RPDemo_Key__c'); FIELDS.append(f'{o}.RPDemo_Key__c')
fp = ''.join(f'\n    <fieldPermissions>\n        <editable>true</editable>\n        <field>{f}</field>\n        <readable>true</readable>\n    </fieldPermissions>' for f in sorted(FIELDS))
write(f'{MD}/permissionsets/MFG_Maps_Kit_Access_RPDemo.permissionset-meta.xml',
      f'{HDR}<PermissionSet {NS}>\n    <description>Fields for the MFG Chemical Maps demo (RPDemo).</description>{fp}\n    <hasActivationRequired>false</hasActivationRequired>\n    <label>MFG Maps Kit Access (RPDemo)</label>\n</PermissionSet>\n')
man('PermissionSet', 'MFG_Maps_Kit_Access_RPDemo')
t = ''.join('    <types>\n' + ''.join(f'        <members>{esc(m)}</members>\n' for m in sorted(MAN[k])) + f'        <name>{k}</name>\n    </types>\n' for k in sorted(MAN))
write(f'{K}/manifest/package.xml', f'{HDR}<Package {NS}>\n{t}    <version>68.0</version>\n</Package>\n')
write(f'{K}/demo.json', json.dumps({"name": "MFG Chemical Maps kit", "buildOrg": "demo-org", "permissionSets": ["MFG_Maps_Kit_Access_RPDemo"],
      "postInstall": ["Maps layers and the route are built by hand: see archive/mfg-chemical/maps-kit/README.md."]}, indent=2) + '\n')

# ---------- data, from the same generated MFG data ----------
src = open('/home/claude/gen/gen_data.py').read().replace("sys.exit(0 if all(c[1] for c in checks) else 1)", "")
g = {}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, 'gen', 'exec'), g)
cps, P = g['cps'], g['P']
def save(name, rows, cols):
    p = os.path.join(ROOT, K, 'data', name); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
        for r in rows: w.writerow([r.get(c, '') for c in cols])
    return len(rows)
arows = []
for a in g['accounts']:
    mine = [c for c in cps if c['a'] is a]
    l12 = sum(c['l12'] for c in mine); pr = sum(c['prior'] for c in mine)
    trend = (f'{"▲" if l12 >= pr else "▼"} {round(abs(l12 - pr) / pr * 100)}% vs prior 12 months' if pr else 'New in the last 12 months')
    active = [c for c in mine if c['l12'] > 0]
    at = sum(1 for c in active if not g['below_target'](c))
    divs = ', '.join(sorted({ {'MFG': 'MFG', 'HPP': 'HPP', 'NetSuite Integration': 'NetSuite'}[c['div']] for c in mine}, key=['MFG', 'HPP', 'NetSuite'].index))
    arows.append({'RPDemo_Key__c': a['key'], 'Name': a['Name'], 'Industry': a['Industry'], 'Phone': a['Phone'],
                  'BillingStreet': a['BillingStreet'], 'BillingCity': a['BillingCity'], 'BillingStateCode': a['BillingStateCode'],
                  'BillingPostalCode': a['BillingPostalCode'], 'BillingCountryCode': 'US', 'OwnerId@User': a['owner'],
                  'MFG_Grade_RPDemo__c': a['grade'], 'MFG_Score_RPDemo__c': f'{a["score"]} of 100',
                  'MFG_Last_Order_RPDemo__c': g['D'](max(c['last'] for c in mine)), 'MFG_Buying_Trend_RPDemo__c': trend,
                  'MFG_Margin_vs_Target_RPDemo__c': f'{at} of {len(active)} products at target margin' if active else 'No purchases in the last 12 months',
                  'MFG_Divisions_RPDemo__c': divs})
n_a = save('01_Account.csv', arows, list(arows[0].keys()))
lrows = [{'RPDemo_Key__c': l['key'], 'FirstName': l['FirstName'], 'LastName': l['LastName'], 'Company': l['Company'], 'Title': l['Title'],
          'Email': l['Email'], 'Phone': l['Phone'], 'Status': l['Status'], 'Industry': l['Industry'], 'Street': l['Street'], 'City': l['City'],
          'StateCode': l['StateCode'], 'PostalCode': l['PostalCode'], 'CountryCode': 'US', 'OwnerId@User': l['owner'],
          'MFG_Lead_Source_RPDemo__c': l['LeadSource'], 'MFG_Division_of_Interest_RPDemo__c': l['div'], 'MFG_Product_Interest_RPDemo__c': l['interest']}
         for l in g['leads'] if l['Status'] != 'Unqualified']
n_l = save('02_Lead.csv', lrows, list(lrows[0].keys()))
STAGE = {'Qualified': 'Qualification', 'Feasibility Review': 'Needs Analysis', 'Sample / Evaluation': 'Value Proposition', 'Commercial Review': 'Proposal/Quote'}
orows = [{'RPDemo_Key__c': o['key'], 'Name': o['Name'], 'AccountId@Account': o['a']['key'], 'StageName': STAGE[o['StageName']], 'CloseDate': g['D'](o['close']),
          'Amount': o['Amount'], 'OwnerId@User': o['owner'], 'MFG_Deal_Type_RPDemo__c': 'New Product' if o['rt'] == 'New_Product_RPDemo' else 'Existing Product',
          'MFG_Stage_RPDemo__c': o['StageName'], 'MFG_Est_Annual_Volume_Lbs_RPDemo__c': o['vol'],
          'MFG_Days_in_Feasibility_RPDemo__c': -o['fsub'] if o['StageName'] == 'Feasibility Review' and 'fsub' in o else ''}
         for o in g['opps'] if not o['StageName'].startswith('Closed')]
n_o = save('03_Opportunity.csv', orows, list(orows[0].keys()))
plan = {"keyPrefix": "mfg-", "users": {"rep-1": "Alan Reed", "rep-2": "Cindy Central", "rep-3": "Ely East", "rep-4": "Bill South"},
        "steps": [{"file": "01_Account.csv", "object": "Account", "mode": "upsert", "recordType": "Business_Account"},
                  {"file": "02_Lead.csv", "object": "Lead", "mode": "upsert", "recordType": "SDO_Lead_Default"},
                  {"file": "03_Opportunity.csv", "object": "Opportunity", "mode": "upsert", "recordType": "New_Opportunity"}],
        "check": [{"label": "Hero", "file": "01_Account.csv", "match": {"Name": "Ridgeway Coatings"},
                   "fields": ["MFG_Grade_RPDemo__c", "MFG_Score_RPDemo__c", "MFG_Buying_Trend_RPDemo__c", "MFG_Margin_vs_Target_RPDemo__c"]}]}
write(f'{K}/data/load-plan.json', json.dumps(plan, indent=2) + '\n')
print(n_a, 'accounts,', n_l, 'leads,', n_o, 'open deals')
for name in ['Ridgeway Coatings', 'Oak Hollow Metalworking Fluids', 'Greenway Minerals']:
    r = next(x for x in arows if x['Name'] == name); print(name, '|', r['MFG_Grade_RPDemo__c'], r['MFG_Score_RPDemo__c'], '|', r['MFG_Buying_Trend_RPDemo__c'], '|', r['MFG_Margin_vs_Target_RPDemo__c'], '|', r['MFG_Divisions_RPDemo__c'], '|', r['BillingCity'])
print([ (l['Company'], l['City']) for l in lrows if l['Company']=='Granite Water Services'])

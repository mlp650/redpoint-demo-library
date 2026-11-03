#!/usr/bin/env python3
"""Fuel Distribution demo data: 10 records per demo object, dates relative to load day."""
import os, csv, json
OUT = os.path.abspath('out/demo-types/fuel-distribution')
DATA = f'{OUT}/data'; os.makedirs(DATA, exist_ok=True)
TANK, DEL = 'Tank_Site_RPDemo__c', 'Fuel_Delivery_RPDemo__c'
def save(name, cols, rows):
    with open(f'{DATA}/{name}', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
        for r in rows: w.writerow([r.get(c, '') for c in cols])

A = [  # key, name, segment, gallons, terms, phone, street, city, zip
 ('01', 'Summit Ridge Excavating', 'Construction', 180000, 'Net 30', '(303) 555-0148', '14200 W 44th Ave', 'Golden', '80403'),
 ('02', 'Front Range Paving Co.', 'Construction', 95000, 'Net 30', '(303) 555-0172', '1850 Industrial Cir', 'Longmont', '80501'),
 ('03', 'Granite Peak Builders', 'Construction', 60000, 'Net 45', '(720) 555-0119', '410 Prairie Hawk Dr', 'Castle Rock', '80109'),
 ('04', 'Platte Valley Farms', 'Agriculture', 140000, 'Net 15', '(970) 555-0134', '27500 County Rd 49', 'Greeley', '80631'),
 ('05', 'High Plains Grain Co-op', 'Agriculture', 210000, 'Net 30', '(970) 555-0187', '600 N 3rd St', 'Sterling', '80751'),
 ('06', 'Arkansas River Orchards', 'Agriculture', 38000, 'COD', '(719) 555-0156', '22100 Hwy 50', 'Rocky Ford', '81067'),
 ('07', 'Mile High Freight Lines', 'Fleet', 320000, 'Net 15', '(303) 555-0193', '5600 Brighton Blvd', 'Commerce City', '80022'),
 ('08', 'Rocky Mountain Waste Services', 'Fleet', 150000, 'Net 30', '(720) 555-0128', '17000 E 32nd Ave', 'Aurora', '80011'),
 ('09', 'Centennial Aggregates', 'Commercial and Industrial', 125000, 'Net 30', '(303) 555-0141', '8200 S Platte Canyon Rd', 'Littleton', '80128'),
 ('10', 'Boulder Creek Data Center', 'Commercial and Industrial', 25000, 'Net 45', '(303) 555-0167', '3100 Sterling Cir', 'Boulder', '80301')]
save('01_Account.csv', ['RPDemo_Key__c', 'Name', 'Type', 'Phone', 'Segment_RPDemo__c', 'Est_Annual_Gallons_RPDemo__c', 'Payment_Terms_RPDemo__c',
     'BillingStreet', 'BillingCity', 'BillingStateCode', 'BillingPostalCode', 'BillingCountryCode'],
     [dict(RPDemo_Key__c=f'fuel-acct-{k}', Name=n, Type='Customer - Direct', Phone=ph, Segment_RPDemo__c=s, Est_Annual_Gallons_RPDemo__c=g,
           Payment_Terms_RPDemo__c=t, BillingStreet=st, BillingCity=c, BillingStateCode='CO', BillingPostalCode=z, BillingCountryCode='US')
      for k, n, s, g, t, ph, st, c, z in A])

C = [  # key, acct, first, last, title, role, phone, email domain
 ('01', '01', 'Dale', 'Whitaker', 'Fleet and Equipment Manager', 'Fleet Manager', '(303) 555-0161', 'summitridge.example'),
 ('02', '01', 'Nina', 'Patel', 'Controller', 'Accounts Payable', '(303) 555-0149', 'summitridge.example'),
 ('03', '02', 'Teresa', 'Lindgren', 'Purchasing Manager', 'Fuel Buyer', '(303) 555-0173', 'frontrangepaving.example'),
 ('04', '03', 'Marco', 'Delgado', 'Site Superintendent', 'Site Supervisor', '(720) 555-0120', 'granitepeak.example'),
 ('05', '04', 'Jenna', 'Kowalski', 'Farm Operations Manager', 'Fuel Buyer', '(970) 555-0135', 'plattevalleyfarms.example'),
 ('06', '05', 'Russ', 'Hendricks', 'General Manager', 'Fuel Buyer', '(970) 555-0188', 'highplainsgrain.example'),
 ('07', '06', 'Anita', 'Ruiz', 'Office Manager', 'Accounts Payable', '(719) 555-0157', 'arkansasriverorchards.example'),
 ('08', '07', 'Kevin', 'Okafor', 'Fleet Director', 'Fleet Manager', '(303) 555-0194', 'milehighfreight.example'),
 ('09', '08', 'Lisa', 'Brandt', 'Maintenance Supervisor', 'Site Supervisor', '(720) 555-0129', 'rmwaste.example'),
 ('10', '09', 'Paul', 'Severson', 'Plant Manager', 'Fuel Buyer', '(303) 555-0142', 'centennialaggregates.example')]
save('02_Contact.csv', ['RPDemo_Key__c', 'AccountId@Account', 'FirstName', 'LastName', 'Title', 'Fuel_Role_RPDemo__c', 'Phone', 'MobilePhone', 'Email'],
     [{'RPDemo_Key__c': f'fuel-con-{k}', 'AccountId@Account': f'fuel-acct-{a}', 'FirstName': f, 'LastName': l, 'Title': t, 'Fuel_Role_RPDemo__c': r,
       'Phone': ph, 'MobilePhone': ph, 'Email': f'{f.lower()}@{d}'} for k, a, f, l, t, r, ph, d in C])

O = [  # key, acct, contact, name, stage, amount, close, lines, gallons, term, incumbent
 ('01', '01', '01', 'Summit Ridge – DEF and Lubricants Add-On', 'Proposal/Quote', 96000, 'D+40', 'DEF;Lubricants', 24000, 24, 'Front Range Petroleum'),
 ('02', '01', '01', 'Summit Ridge – Diesel Supply Agreement', 'Closed Won', 690000, 'D-60', 'Diesel', 180000, 24, 'Western States Petroleum'),
 ('03', '02', '03', 'Front Range Paving – Diesel Supply Renewal', 'Negotiation', 310000, 'D+20', 'Diesel', 95000, 12, ''),
 ('04', '03', '04', 'Granite Peak – Job Site Diesel Program', 'Qualification', 180000, 'D+60', 'Diesel;DEF', 55000, 24, 'Peak Energy Supply'),
 ('05', '04', '05', 'Platte Valley – Spring Planting Diesel', 'Proposal/Quote', 150000, 'D+30', 'Diesel', 45000, 12, 'Plains Co-op Fuels'),
 ('06', '05', '06', 'High Plains Grain – Harvest Season Supply', 'Closed Won', 640000, 'D-25', 'Diesel;Gasoline', 170000, 12, 'Plains Co-op Fuels'),
 ('07', '07', '08', 'Mile High Freight – Fleet Fueling Agreement', 'Negotiation', 1150000, 'D+15', 'Diesel;DEF', 320000, 36, 'Western States Petroleum'),
 ('08', '08', '09', 'Rocky Mountain Waste – DEF Bulk Supply', 'Discovery', 72000, 'D+45', 'DEF', 30000, 24, 'Western States Petroleum'),
 ('09', '09', '10', 'Centennial Aggregates – Off-Road Diesel Contract', 'Closed Lost', 380000, 'D-40', 'Diesel', 125000, 24, 'Peak Energy Supply'),
 ('10', '10', '', 'Boulder Creek Data Center – Generator Fuel Contract', 'Qualification', 85000, 'D+50', 'Diesel', 25000, 36, '')]
save('03_Opportunity.csv', ['RPDemo_Key__c', 'AccountId@Account', 'Name', 'StageName', 'Amount', 'CloseDate', 'Product_Lines_RPDemo__c',
     'Est_Annual_Gallons_RPDemo__c', 'Contract_Term_Months_RPDemo__c', 'Incumbent_Supplier_RPDemo__c'],
     [{'RPDemo_Key__c': f'fuel-opp-{k}', 'AccountId@Account': f'fuel-acct-{a}', 'Name': n, 'StageName': s, 'Amount': amt, 'CloseDate': cd,
       'Product_Lines_RPDemo__c': pl, 'Est_Annual_Gallons_RPDemo__c': g, 'Contract_Term_Months_RPDemo__c': t, 'Incumbent_Supplier_RPDemo__c': inc}
      for k, a, c, n, s, amt, cd, pl, g, t, inc in O])
save('04_OpportunityContactRole.csv', ['OpportunityId@Opportunity', 'ContactId@Contact', 'Role', 'IsPrimary'],
     [{'OpportunityId@Opportunity': f'fuel-opp-{k}', 'ContactId@Contact': f'fuel-con-{c}', 'Role': 'Decision Maker', 'IsPrimary': 'true'}
      for k, a, c, *_ in O if c])

Tk = [  # key, acct, name, product, capacity, level, reorder, street, city
 ('01', '01', 'SRE – Highway 93 Job Site', 'Diesel', 2000, 18, 25, 'Hwy 93 and W 64th Pkwy', 'Golden'),
 ('02', '01', 'SRE – Golden Equipment Yard', 'Diesel', 5000, 62, 25, '14200 W 44th Ave', 'Golden'),
 ('03', '01', 'SRE – DEF Tote, Highway 93', 'DEF', 330, 40, 30, 'Hwy 93 and W 64th Pkwy', 'Golden'),
 ('04', '02', 'FRP – Longmont Asphalt Plant', 'Diesel', 8000, 22, 30, '1850 Industrial Cir', 'Longmont'),
 ('05', '03', 'GPB – Castle Rock Site', 'Diesel', 1000, 55, 25, '410 Prairie Hawk Dr', 'Castle Rock'),
 ('06', '04', 'PVF – North Field Tank', 'Diesel', 1000, 35, 25, '27500 County Rd 49', 'Greeley'),
 ('07', '05', 'HPG – Elevator Fuel Island', 'Gasoline', 6000, 70, 20, '600 N 3rd St', 'Sterling'),
 ('08', '07', 'MHF – Commerce City Terminal', 'Diesel', 20000, 12, 20, '5600 Brighton Blvd', 'Commerce City'),
 ('09', '08', 'RMW – Aurora Fleet Yard', 'DEF', 2500, 48, 25, '17000 E 32nd Ave', 'Aurora'),
 ('10', '10', 'BCDC – Generator Day Tank', 'Diesel', 4000, 85, 50, '3100 Sterling Cir', 'Boulder')]
save('05_Tank_Site.csv', ['RPDemo_Key__c', 'Name', 'Account_RPDemo__c@Account', 'Product_RPDemo__c', 'Capacity_Gal_RPDemo__c', 'Current_Level_RPDemo__c',
     'Reorder_Point_RPDemo__c', 'Site_Street_RPDemo__c', 'Site_City_RPDemo__c', 'Site_State_RPDemo__c'],
     [{'RPDemo_Key__c': f'fuel-tank-{k}', 'Name': n, 'Account_RPDemo__c@Account': f'fuel-acct-{a}', 'Product_RPDemo__c': p, 'Capacity_Gal_RPDemo__c': cap,
       'Current_Level_RPDemo__c': lv, 'Reorder_Point_RPDemo__c': ro, 'Site_Street_RPDemo__c': st, 'Site_City_RPDemo__c': c, 'Site_State_RPDemo__c': 'CO'}
      for k, a, n, p, cap, lv, ro, st, c in Tk])
TACCT = {k: a for k, a, *_ in Tk}

Dv = [  # key, tank, status, date, gallons, price
 ('01', '01', 'Delivered', 'D-21', 1500, 3.79),
 ('02', '01', 'Scheduled', 'D+2', 1640, 3.85),
 ('03', '02', 'Delivered', 'D-14', 3800, 3.79),
 ('04', '03', 'Delivered', 'D-28', 250, 2.95),
 ('05', '04', 'Missed', 'D-3', 5000, 3.82),
 ('06', '04', 'Scheduled', 'D+1', 5600, 3.82),
 ('07', '06', 'Delivered', 'D-10', 600, 3.71),
 ('08', '07', 'Delivered', 'D-7', 1800, 3.49),
 ('09', '08', 'Scheduled', 'D+3', 16000, 3.68),
 ('10', '09', 'Delivered', 'D-12', 1200, 2.95)]
save('06_Fuel_Delivery.csv', ['RPDemo_Key__c', 'Tank_Site_RPDemo__c@Tank_Site_RPDemo__c', 'Account_RPDemo__c@Account', 'Status_RPDemo__c',
     'Delivery_Date_RPDemo__c', 'Gallons_RPDemo__c', 'Price_per_Gallon_RPDemo__c'],
     [{'RPDemo_Key__c': f'fuel-del-{k}', 'Tank_Site_RPDemo__c@Tank_Site_RPDemo__c': f'fuel-tank-{t}', 'Account_RPDemo__c@Account': f'fuel-acct-{TACCT[t]}',
       'Status_RPDemo__c': s, 'Delivery_Date_RPDemo__c': d, 'Gallons_RPDemo__c': g, 'Price_per_Gallon_RPDemo__c': f'{p:.2f}'} for k, t, s, d, g, p in Dv])

Ts = [  # key, what, who, subject, status, date, priority, subtype
 ('01', 'Account:fuel-acct-01', '01', 'Call: confirm Highway 93 delivery window', 'Completed', 'D+0', 'Normal', 'Call'),
 ('02', f'{TANK}:fuel-tank-01', '01', 'Call: tank at 18%, delivery booked', 'Completed', 'D+0', 'Normal', 'Call'),
 ('03', f'{TANK}:fuel-tank-01', '', 'Driver call: gate code confirmed', 'Completed', 'D+0', 'Normal', 'Call'),
 ('04', f'{TANK}:fuel-tank-01', '', 'Book delivery for Highway 93 tank', 'Completed', 'D-1', 'High', 'Task'),
 ('05', f'{DEL}:fuel-del-02', '01', 'Delivery confirmation sent', 'Completed', 'D+0', 'Normal', 'Task'),
 ('06', 'Opportunity:fuel-opp-01', '01', 'Follow up on DEF and lubricants pricing', 'Not Started', 'D+7', 'High', 'Task'),
 ('07', 'Account:fuel-acct-02', '03', 'Reschedule Longmont delivery after missed drop', 'Not Started', 'D+1', 'High', 'Task'),
 ('08', 'Opportunity:fuel-opp-07', '08', 'Send fleet agreement redlines to Kevin', 'Not Started', 'D+3', 'Normal', 'Task'),
 ('09', f'{TANK}:fuel-tank-08', '08', 'Confirm Commerce City terminal refill', 'Completed', 'D-1', 'Normal', 'Call'),
 ('10', 'Opportunity:fuel-opp-05', '05', 'Quote spring planting volumes', 'Not Started', 'D+5', 'Normal', 'Task')]
save('07_Task.csv', ['RPDemo_Key__c', 'WhatId@', 'WhoId@Contact', 'Subject', 'Status', 'ActivityDate', 'Priority', 'TaskSubtype'],
     [{'RPDemo_Key__c': f'fuel-task-{k}', 'WhatId@': w, 'WhoId@Contact': f'fuel-con-{c}' if c else '', 'Subject': s, 'Status': st,
       'ActivityDate': d, 'Priority': p, 'TaskSubtype': sub} for k, w, c, s, st, d, p, sub in Ts])

Ev = [  # key, what, who, subject, day, hour(UTC), location
 ('01', 'Account:fuel-acct-01', '01', 'Site walk, Golden yard', 'D-6', '15', 'Golden equipment yard'),
 ('02', 'Opportunity:fuel-opp-01', '01', 'Proposal review: DEF and lubricants', 'D-1', '16', 'Summit Ridge office'),
 ('03', 'Opportunity:fuel-opp-06', '06', 'Harvest supply kickoff', 'D-20', '15', 'Sterling elevator'),
 ('04', 'Opportunity:fuel-opp-07', '08', 'Fleet fueling walkthrough, Commerce City', 'D+4', '17', 'Commerce City terminal')]
save('08_Event.csv', ['RPDemo_Key__c', 'WhatId@', 'WhoId@Contact', 'Subject', 'StartDateTime', 'EndDateTime', 'Location'],
     [{'RPDemo_Key__c': f'fuel-event-{k}', 'WhatId@': w, 'WhoId@Contact': f'fuel-con-{c}', 'Subject': s,
       'StartDateTime': f'{d}T{h}:00:00Z', 'EndDateTime': f'{d}T{int(h)+1:02d}:00:00Z', 'Location': loc} for k, w, c, s, d, h, loc in Ev])

RTN = 'Fuel_Distribution_RPDemo'
plan = {'keyPrefix': 'fuel-', 'steps': [
    {'file': '01_Account.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': RTN, 'blankUnknownPicklists': ['Type']},
    {'file': '02_Contact.csv', 'object': 'Contact', 'mode': 'upsert', 'recordType': RTN},
    {'file': '03_Opportunity.csv', 'object': 'Opportunity', 'mode': 'upsert', 'recordType': RTN},
    {'file': '04_OpportunityContactRole.csv', 'object': 'OpportunityContactRole', 'mode': 'replace',
     'replaceWhere': "Opportunity.RPDemo_Key__c LIKE '{prefix}%'", 'blankUnknownPicklists': ['Role']},
    {'file': '05_Tank_Site.csv', 'object': TANK, 'mode': 'upsert'},
    {'file': '06_Fuel_Delivery.csv', 'object': DEL, 'mode': 'upsert'},
    {'file': '07_Task.csv', 'object': 'Task', 'mode': 'replace'},
    {'file': '08_Event.csv', 'object': 'Event', 'mode': 'replace'}],
  'check': [
    {'label': 'Hero tank', 'file': '05_Tank_Site.csv', 'match': {'Name': 'Highway 93 Job Site'}, 'fields': ['Current_Level_RPDemo__c', 'Reorder_Point_RPDemo__c']},
    {'label': 'Hero delivery', 'file': '06_Fuel_Delivery.csv', 'match': {'RPDemo_Key__c': 'fuel-del-02'}, 'fields': ['Status_RPDemo__c', 'Delivery_Date_RPDemo__c', 'Gallons_RPDemo__c']},
    {'label': 'Hero opportunity', 'file': '03_Opportunity.csv', 'match': {'Name': 'DEF and Lubricants'}, 'fields': ['StageName', 'CloseDate', 'Amount']}]}
open(f'{DATA}/load-plan.json', 'w').write(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
print('data written')

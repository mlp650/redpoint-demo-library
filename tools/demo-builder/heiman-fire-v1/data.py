#!/usr/bin/env python3
"""Heiman Fire Maps demo (RPDemo): data generator.

Writes archive/heiman-fire/restorable/data: CSVs and load-plan.json for scripts/load.js.
Run from the repo root:  python3 tools/demo-builder/heiman-fire-v1/data.py

The story the data tells (see archive/heiman-fire/README.md):
  - A Sioux Falls metro rep's route for demo day: five stations, each showing something different on arrival.
  - Around them, 40 more departments across Heiman's territories, so the map, the layers and Nicholas's
    reports have something real to show.
Department names and people are invented. Street addresses are public facility addresses in the right towns
(city halls and fire stations, from public listings) so the pins land where a Heiman rep would expect; the
names on them are not those departments. Dates are relative to load day ("D-14"), so the demo never goes stale.
Sales summary fields on each account are computed from its orders, so the numbers always agree.
"""
import csv, json, os, random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = f'{ROOT}/archive/heiman-fire/restorable/data'
PFX = 'heiman-'
rnd = random.Random(1947)   # Heiman Fire Equipment's founding year

# ---------------------------------------------------------------- territories and reps
OWNER = {'Sioux Falls Metro': 'presenter', 'East River SD': 'rep-1', 'West River SD': 'rep-2',
         'North Dakota': 'rep-3', 'Minnesota and Iowa': 'rep-4'}
USERS = {'rep-1': 'Alan Reed', 'rep-2': 'Cindy Central', 'rep-3': 'Ely East', 'rep-4': 'Bill South'}

# ---------------------------------------------------------------- fire departments
# key, name, street, city, state, zip, territory, department type, status
R1, R2, R3, R4, R5 = (f'{PFX}acct-000{i}' for i in range(1, 6))
DEPTS = [
    # The demo-day route (Sioux Falls metro, the presenter's own territory)
    (R1, 'Big Sioux Valley Fire & Rescue', '401 N Sioux Blvd', 'Brandon', 'SD', '57005', 'Sioux Falls Metro', 'Combination', 'Active'),
    (R2, 'Prairie Ridge Fire District', '47591 273rd St', 'Harrisburg', 'SD', '57032', 'Sioux Falls Metro', 'Volunteer', 'Active'),
    (R3, 'Tea Area Fire & Rescue', '600 E 1st St', 'Tea', 'SD', '57064', 'Sioux Falls Metro', 'Volunteer', 'Prospect'),
    (R4, 'Split Rock Fire & Rescue', '125 N Main Ave', 'Hartford', 'SD', '57033', 'Sioux Falls Metro', 'Volunteer', 'Lapsed'),
    (R5, 'East Falls Fire Protection District', '2010 E Nye St', 'Sioux Falls', 'SD', '57103', 'Sioux Falls Metro', 'Career', 'Active'),
    # Rest of the metro
    (None, 'Quarry Hills Fire Department', '401 W 4th St', 'Dell Rapids', 'SD', '57022', 'Sioux Falls Metro', 'Volunteer', 'Active'),
    (None, 'Beaver Creek Fire & Rescue', '308 Broadway Ave', 'Valley Springs', 'SD', '57068', 'Sioux Falls Metro', 'Volunteer', 'Active'),
    (None, 'Westridge Fire District', '5200 W 41st St', 'Sioux Falls', 'SD', '57106', 'Sioux Falls Metro', 'Career', 'Active'),
    (None, 'Falls Park Fire Rescue', '100 S Minnesota Ave', 'Sioux Falls', 'SD', '57104', 'Sioux Falls Metro', 'Career', 'Active'),
    (None, 'Northeast Metro Fire District', '320 S Whitewood Cir', 'Sioux Falls', 'SD', '57107', 'Sioux Falls Metro', 'Combination', 'Prospect'),
    (None, 'Brule Creek Fire & Rescue', '301 N 10th St', 'Beresford', 'SD', '57004', 'Sioux Falls Metro', 'Volunteer', 'Lapsed'),
    (None, 'Prairie Lakes Fire District', '103 S Main St', 'Lennox', 'SD', '57039', 'Sioux Falls Metro', 'Volunteer', 'Active'),
    (None, 'Sioux River Valley Fire', '210 N Broadway St', 'Canton', 'SD', '57013', 'Sioux Falls Metro', 'Volunteer', 'Active'),
    (None, 'Palisades Fire & Rescue', '506 Main Ave', 'Garretson', 'SD', '57030', 'Sioux Falls Metro', 'Volunteer', 'Prospect'),
    (None, 'Northern Plains Ethanol Fire Brigade', '200 S Main St', 'Worthing', 'SD', '57077', 'Sioux Falls Metro', 'Industrial Brigade', 'Active'),
    # East River SD
    (None, 'Lake Herman Fire & Rescue', '200 SE 3rd St', 'Madison', 'SD', '57042', 'East River SD', 'Combination', 'Active'),
    (None, 'Oakwood Lakes Fire Department', '226 Kasan Ave', 'Volga', 'SD', '57071', 'East River SD', 'Volunteer', 'Active'),
    (None, 'James River Fire Rescue', '310 21st St SW', 'Huron', 'SD', '57350', 'East River SD', 'Combination', 'Active'),
    (None, 'Dakota Plains Fire District', '1357 Dakota Ave N', 'Huron', 'SD', '57350', 'East River SD', 'Volunteer', 'Lapsed'),
    (None, 'Sioux Prairie Fire Department', '520 3rd St', 'Brookings', 'SD', '57006', 'East River SD', 'Combination', 'Active'),
    (None, 'Lake Kampeska Fire Rescue', '23 2nd St NE', 'Watertown', 'SD', '57201', 'East River SD', 'Career', 'Active'),
    (None, 'Firesteel Creek Fire Department', '612 N Main St', 'Mitchell', 'SD', '57301', 'East River SD', 'Combination', 'Lapsed'),
    (None, 'Missouri Bluffs Fire & Rescue', '416 Walnut St', 'Yankton', 'SD', '57078', 'East River SD', 'Combination', 'Active'),
    (None, 'Clay Creek Fire Department', '25 Center St', 'Vermillion', 'SD', '57069', 'East River SD', 'Volunteer', 'Prospect'),
    # West River SD
    (None, 'Capital Bluffs Fire Rescue', '215 W Dakota Ave', 'Pierre', 'SD', '57501', 'West River SD', 'Combination', 'Active'),
    (None, 'Farm Island Fire Department', '1415 E Erskine St', 'Pierre', 'SD', '57501', 'West River SD', 'Volunteer', 'Prospect'),
    (None, 'Black Hills Metro Fire', '102 Federal Ave', 'Rapid City', 'SD', '57702', 'West River SD', 'Career', 'Active'),
    (None, 'Elk Vale Fire District', '120 Box Elder Rd', 'Box Elder', 'SD', '57719', 'West River SD', 'Volunteer', 'Active'),
    (None, 'Bear Butte Fire & Rescue', '1901 Ballpark Rd', 'Sturgis', 'SD', '57785', 'West River SD', 'Volunteer', 'Active'),
    (None, 'French Creek Fire Department', '616 Crook St', 'Custer', 'SD', '57730', 'West River SD', 'Volunteer', 'Lapsed'),
    (None, 'Whitewood Gulch Fire', '737 Main St', 'Deadwood', 'SD', '57732', 'West River SD', 'Volunteer', 'Active'),
    (None, 'Grand River Fire Department', '100 1st Ave', 'Mobridge', 'SD', '57601', 'West River SD', 'Volunteer', 'Lapsed'),
    # North Dakota
    (None, 'Red River Valley Fire District', '225 4th St N', 'Fargo', 'ND', '58102', 'North Dakota', 'Career', 'Active'),
    (None, 'Missouri Slope Fire Rescue', '221 N 5th St', 'Bismarck', 'ND', '58501', 'North Dakota', 'Career', 'Active'),
    (None, 'Souris River Fire Department', '515 2nd Ave SW', 'Minot', 'ND', '58701', 'North Dakota', 'Combination', 'Active'),
    (None, 'Pipestem Creek Fire Department', '102 3rd Ave SE', 'Jamestown', 'ND', '58401', 'North Dakota', 'Volunteer', 'Prospect'),
    (None, 'Heart River Fire District', '99 2nd St E', 'Dickinson', 'ND', '58601', 'North Dakota', 'Combination', 'Lapsed'),
    (None, 'Bakken Prairie Fire District', '22 E Broadway', 'Williston', 'ND', '58801', 'North Dakota', 'Combination', 'Active'),
    (None, 'Sheyenne Valley Fire Department', '254 2nd Ave NE', 'Valley City', 'ND', '58072', 'North Dakota', 'Volunteer', 'Active'),
    # Minnesota and Iowa
    (None, 'Blue Mounds Fire Department', '203 E Main St', 'Luverne', 'MN', '56156', 'Minnesota and Iowa', 'Volunteer', 'Active'),
    (None, 'Pipestone Prairie Fire', '119 2nd Ave SW', 'Pipestone', 'MN', '56164', 'Minnesota and Iowa', 'Volunteer', 'Lapsed'),
    (None, 'Okabena Lake Fire Rescue', '1030 4th Ave', 'Worthington', 'MN', '56187', 'Minnesota and Iowa', 'Combination', 'Active'),
    (None, 'Big Rock Valley Fire', '103 S Main St', 'Inwood', 'IA', '51240', 'Minnesota and Iowa', 'Volunteer', 'Active'),
    (None, 'Rock River Fire & Rescue', '310 S 2nd Ave', 'Rock Rapids', 'IA', '51246', 'Minnesota and Iowa', 'Volunteer', 'Prospect'),
    (None, 'Sandy Hollow Fire District', '335 1st Ave NW', 'Sioux Center', 'IA', '51250', 'Minnesota and Iowa', 'Volunteer', 'Active'),
]
AREA = {'SD': '605', 'ND': '701', 'MN': '507', 'IA': '712'}
accounts = []
for i, (key, name, street, city, st, zp, terr, dtype, status) in enumerate(DEPTS, 1):
    accounts.append(dict(key=key or f'{PFX}acct-{i:04d}', name=name, street=street, city=city, state=st, zip=zp, terr=terr,
                         dtype=dtype, status=status, owner=OWNER[terr], phone=f'({AREA[st]}) 555-{100 + i:04d}'))
ACC = {a['key']: a for a in accounts}

def slug(name):
    return ''.join(ch for ch in name.lower().replace('&', 'and') if ch.isalnum())[:22]

# ---------------------------------------------------------------- products (the Sage catalog)
PRODUCTS = [  # internal code, name (Heiman's naming style), product line, price
    # Gear cleaning, inspection and repair (Heiman's own 4519 service codes)
    ('HF-GC-CAC', 'Coat, Advanced Cleaning', 'Gear Cleaning and Inspection', 75),
    ('HF-GC-PAC', 'Pant, Advanced Cleaning', 'Gear Cleaning and Inspection', 60),
    ('HF-GC-CAI', 'Coat, Advanced Inspection', 'Gear Cleaning and Inspection', 45),
    ('HF-GC-PAI', 'Pant, Advanced Inspection', 'Gear Cleaning and Inspection', 40),
    ('HF-GC-REPAIR', 'Repairs, Inspections, & Cleaning', 'Gear Cleaning and Inspection', 150),
    # Apparatus fabrication and installs (per spec)
    ('HF-FB-HBC', 'Hosebed Cover per Spec', 'Apparatus Fabrication', 1850),
    ('HF-FB-HBCR', 'Hose Bed Cover Repair', 'Apparatus Fabrication', 350),
    ('HF-FB-WC', 'Webbing Cover', 'Apparatus Fabrication', 220),
    ('HF-FB-PANEL', 'Letter Panel, Per Spec', 'Apparatus Fabrication', 480),
    ('HF-FB-PLATE', 'Custom Name Plate', 'Apparatus Fabrication', 95),
    ('HF-FB-PUMP', 'Seko Pump Install', 'Apparatus Fabrication', 1200),
    # Equipment, vendor part numbers
    ('HF-SC-4500', 'SCBA, 4500 PSI 45-Min Pack', 'SCBA and Respiratory', 8950),
    ('HF-SC-CYL45', 'SCBA Cylinder, 45-Min Carbon', 'SCBA and Respiratory', 1450),
    ('HF-SC-MASK', 'SCBA Facepiece w/ Voice Amp', 'SCBA and Respiratory', 640),
    ('HF-TG-COAT', 'Coat, Structural Turnout', 'Turnout Gear and PPE', 2150),
    ('HF-TG-PANT', 'Pant, Structural Turnout', 'Turnout Gear and PPE', 1480),
    ('HF-TG-HELM', 'Helmet, Structural Traditional', 'Turnout Gear and PPE', 425),
    ('HF-TG-BOOT', 'Boot, Leather Structural', 'Turnout Gear and PPE', 395),
    ('HF-TG-GLOVE', 'Glove, Structural', 'Turnout Gear and PPE', 95),
    ('HF-TG-HOOD', 'Hood, Particulate Blocking', 'Turnout Gear and PPE', 68),
    ('HF-TG-WILD', 'Wildland Shirt & Pant Set', 'Turnout Gear and PPE', 310),
    ('HF-HN-175', 'Attack Hose 1.75 x 50', 'Hose and Nozzles', 315),
    ('HF-HN-250', 'Attack Hose 2.5 x 50', 'Hose and Nozzles', 425),
    ('HF-HN-LDH5', 'Supply Hose 5 x 100', 'Hose and Nozzles', 1150),
    ('HF-HN-COMBO', 'Nozzle, Combination 1.5', 'Hose and Nozzles', 1050),
    ('HF-HN-SMOOTH', 'Nozzle, Smooth Bore w/ Shutoff', 'Hose and Nozzles', 780),
    ('HF-RT-SPREAD', 'Spreader, Battery Rescue', 'Rescue Tools', 11800),
    ('HF-RT-CUTTER', 'Cutter, Battery Rescue', 'Rescue Tools', 10600),
    ('HF-RT-STRUT', 'Kodiak VSS Deluxe Kit', 'Rescue Tools', 3620),
    ('HF-RT-TRI', 'Kodiak VSS Tri Strut Deluxe Kit', 'Rescue Tools', 4975),
    ('HF-DT-TIC', 'Thermal Imaging Camera', 'Detection and Thermal Imaging', 6900),
    ('HF-DT-GAS4', 'Gas Detector, 4-Gas', 'Detection and Thermal Imaging', 1650),
    ('HF-SV-FLOW', 'SCBA Annual Flow Test', 'Service and Testing', 95),
    ('HF-SV-HOSE', 'Hose Testing, Per Length', 'Service and Testing', 6),
    ('HF-SV-PUMP', 'Apparatus Pump Test', 'Service and Testing', 650),
]
PROD = {code: (f'{PFX}prod-{i:04d}', name, line, price) for i, (code, name, line, price) in enumerate(PRODUCTS, 1)}

# Typical orders: a summary line and the lines on it (code, quantity range)
BASKETS = [
    ('Turnout gear replacement', [('HF-TG-COAT', 2, 8), ('HF-TG-PANT', 2, 8), ('HF-TG-HOOD', 4, 12)]),
    ('Gloves, hoods and boots restock', [('HF-TG-GLOVE', 6, 20), ('HF-TG-HOOD', 6, 20), ('HF-TG-BOOT', 2, 6)]),
    ('Attack hose and nozzles', [('HF-HN-175', 4, 12), ('HF-HN-COMBO', 1, 3)]),
    ('Supply hose replacement', [('HF-HN-LDH5', 2, 8), ('HF-HN-250', 2, 6)]),
    ('SCBA cylinders', [('HF-SC-CYL45', 4, 12)]),
    ('SCBA packs and facepieces', [('HF-SC-4500', 2, 6), ('HF-SC-MASK', 2, 6)]),
    ('Annual SCBA flow testing', [('HF-SV-FLOW', 8, 30)]),
    ('Annual hose testing', [('HF-SV-HOSE', 20, 80)]),
    ('Apparatus pump test', [('HF-SV-PUMP', 1, 2)]),
    ('Thermal imaging camera', [('HF-DT-TIC', 1, 2)]),
    ('Gas detectors', [('HF-DT-GAS4', 2, 4)]),
    ('Battery extrication tools', [('HF-RT-SPREAD', 1, 1), ('HF-RT-CUTTER', 1, 1)]),
    ('Wildland gear', [('HF-TG-WILD', 4, 12)]),
    ('Helmets', [('HF-TG-HELM', 4, 10)]),
    ('Annual gear advanced cleaning and inspection', [('HF-GC-CAC', 10, 30), ('HF-GC-PAC', 10, 30), ('HF-GC-CAI', 10, 30), ('HF-GC-PAI', 10, 30)]),
    ('Gear repairs', [('HF-GC-REPAIR', 2, 8)]),
    ('Hosebed cover per spec', [('HF-FB-HBC', 1, 1), ('HF-FB-WC', 0, 2)]),
    ('Hose bed cover repair', [('HF-FB-HBCR', 1, 2)]),
    ('Letter panels and name plates', [('HF-FB-PANEL', 2, 4), ('HF-FB-PLATE', 1, 3)]),
    ('Pump install', [('HF-FB-PUMP', 1, 1)]),
    ('Vehicle stabilization kits', [('HF-RT-STRUT', 1, 1), ('HF-RT-TRI', 1, 1)]),
]
SIZE = {'Career': 1.8, 'Combination': 1.2, 'Volunteer': 0.7, 'Industrial Brigade': 1.0}

orders, lines = [], []
def add_order(acct, days_ago, summary, items, po=None, entered=None):
    """items = [(code, qty)]; prices are list price less a small department discount."""
    n = len(orders) + 1
    a = ACC[acct]
    key = f'{PFX}so-{n:04d}'
    status = 'Draft' if days_ago <= 3 else 'Activated'   # Heiman's real order statuses
    inv_date = days_ago - rnd.randint(5, 14) if days_ago > 24 else None   # invoiced a week or two after it ships
    disc = {'Career': 0.92, 'Combination': 0.95, 'Volunteer': 0.97, 'Industrial Brigade': 0.94}[a['dtype']]
    total = 0
    for code, qty in items:
        if qty <= 0: continue
        pkey, _, _, price = PROD[code]
        unit = round(price * disc, 2)
        lines.append({'RPDemo_Key__c': f'{PFX}ol-{len(lines) + 1:05d}', 'Sales_Order_RPDemo__c@Heiman_Sales_Order_RPDemo__c': key,
                      'Product_RPDemo__c@Product2': pkey, 'Quantity_RPDemo__c': qty, 'Unit_Price_RPDemo__c': f'{unit:.2f}',
                      'Line_Total_RPDemo__c': f'{unit * qty:.2f}'})
        total += unit * qty
    if entered is None:   # the sales support coordinator started about six weeks ago
        entered = 'Sales Support' if days_ago <= 45 and rnd.random() < 0.85 else 'Sales Rep'
    orders.append({'RPDemo_Key__c': key, 'Name': f'0{781000 + n * 37}', 'Account_RPDemo__c@Account': acct,
                   'Order_Date_RPDemo__c': f'D-{days_ago}', 'Sage_Status_RPDemo__c': status,
                   'PO_Number_RPDemo__c': po if po is not None else (f'{rnd.randint(1000, 9999)}' if rnd.random() < 0.6 else ''),
                   'Invoice_Number_RPDemo__c': f'{180000 + n * 11}' if inv_date is not None else '',
                   'Invoice_Date_RPDemo__c': f'D-{max(inv_date, 0)}' if inv_date is not None else '',
                   'Entered_By_RPDemo__c': entered, 'Order_Summary_RPDemo__c': summary, 'OwnerId@User': a['owner'], '_days': days_ago, '_acct': acct, '_total': total})

def basket_order(acct, days_ago):
    summary, spec = rnd.choice(BASKETS)
    f = SIZE[ACC[acct]['dtype']]
    items = [(c, max(lo, round(rnd.randint(lo, hi) * f)) if hi else 0) for c, lo, hi in spec]
    add_order(acct, days_ago, summary, items)

# The route's own history, written out so the story is exact
add_order(R1, 16, 'Turnout gear replacement, 6 sets', [('HF-TG-COAT', 6), ('HF-TG-PANT', 6), ('HF-TG-HOOD', 12)], po='PO-24117', entered='Sales Support')
add_order(R1, 118, 'Attack hose and nozzles', [('HF-HN-175', 10), ('HF-HN-COMBO', 2)], po='PO-23904', entered='Sales Rep')
add_order(R1, 302, 'Annual SCBA flow testing', [('HF-SV-FLOW', 22)], po='', entered='Sales Rep')
add_order(R1, 505, 'Thermal imaging camera', [('HF-DT-TIC', 1)], po='PO-22650', entered='Sales Rep')
add_order(R2, 71, 'Gloves, hoods and boots restock', [('HF-TG-GLOVE', 12), ('HF-TG-HOOD', 12)], po='', entered='Sales Rep')
add_order(R2, 214, 'SCBA cylinders', [('HF-SC-CYL45', 6)], po='PO-1187', entered='Sales Rep')
add_order(R2, 420, 'Hosebed cover per spec', [('HF-FB-HBC', 1), ('HF-FB-WC', 2)], po='PO-1121', entered='Sales Rep')
add_order(R4, 458, 'SCBA packs and facepieces', [('HF-SC-4500', 4), ('HF-SC-MASK', 4)], po='PO-3302', entered='Sales Rep')
add_order(R4, 612, 'Supply hose replacement', [('HF-HN-LDH5', 4), ('HF-HN-250', 4)], po='PO-3210', entered='Sales Rep')
add_order(R5, 33, 'Annual hose testing', [('HF-SV-HOSE', 140)], po='SF-PO-88412', entered='Sales Support')
add_order(R5, 151, 'Attack hose and nozzles', [('HF-HN-175', 20), ('HF-HN-SMOOTH', 4)], po='SF-PO-87790', entered='Sales Rep')
add_order(R5, 262, 'Annual gear advanced cleaning and inspection', [('HF-GC-CAC', 36), ('HF-GC-PAC', 36), ('HF-GC-CAI', 36), ('HF-GC-PAI', 36)], po='SF-PO-87211', entered='Sales Rep')
add_order(R5, 389, 'SCBA cylinders', [('HF-SC-CYL45', 24)], po='SF-PO-86530', entered='Sales Rep')

for a in accounts:
    if a['key'] in (R1, R2, R3, R4, R5): continue
    if a['status'] == 'Active':
        days = sorted(rnd.sample(range(3, 360), rnd.randint(2, 4)) + rnd.sample(range(366, 720), rnd.randint(1, 3)))
        for d in days: basket_order(a['key'], d)
    elif a['status'] == 'Lapsed':
        for d in sorted(rnd.sample(range(380, 760), rnd.randint(1, 3))): basket_order(a['key'], d)

# Account summaries from the orders (what Sage would show)
for a in accounts:
    mine = [o for o in orders if o['_acct'] == a['key']]
    a['last12'] = round(sum(o['_total'] for o in mine if o['_days'] <= 365))
    a['prior12'] = round(sum(o['_total'] for o in mine if 365 < o['_days'] <= 730))
    a['last_purchase'] = f"D-{min(o['_days'] for o in mine)}" if mine else ''
    a['sage_no'] = f"00{28000 + DEPTS.index(next(d for d in DEPTS if d[1] == a['name'])) * 37:05d}" if mine else ''   # like 0028138
    expect = 'Active' if a['last12'] else 'Lapsed' if mine else 'Prospect'
    assert expect == a['status'], (a['name'], expect, a['status'])

# ---------------------------------------------------------------- contacts
FIRST = ['Dan', 'Laura', 'Cody', 'Ron', 'Gary', 'Megan', 'Tyler', 'Wade', 'Janice', 'Andre', 'Kelsey', 'Pat', 'Brent', 'Jill', 'Troy',
         'Amy', 'Kurt', 'Shawn', 'Nate', 'Dawn', 'Erik', 'Holly', 'Jared', 'Lisa', 'Mitch', 'Paula', 'Randy', 'Sara', 'Todd', 'Wendy',
         'Cole', 'Jenna', 'Luke', 'Tara', 'Ross', 'Beth', 'Dale', 'Kari', 'Lance', 'Marla', 'Neil', 'Renee', 'Seth', 'Vicki', 'Grant']
LAST = ['Kessler', 'Brandt', 'Vanderwal', 'Lund', 'Olander', 'Ruiz', 'Haug', 'Thorson', 'Ekberg', 'Mitchell', 'Moen', 'Herrboldt',
        'Aamodt', 'Bjornson', 'Christensen', 'DeBoer', 'Engebretson', 'Fjeld', 'Gunderson', 'Hagen', 'Iverson', 'Jorgenson', 'Knutson',
        'Lindgren', 'Mahlum', 'Nesheim', 'Oien', 'Pederson', 'Quam', 'Rasmussen', 'Solberg', 'Tollefson', 'Ulring', 'Voss', 'Wiese',
        'Ysteboe', 'Zwart', 'Boe', 'Dykstra', 'Hofer', 'Kroll', 'Schaefer', 'Vande Kamp', 'Wipf', 'Brekke']
contacts = []
used = set()
def person():
    while True:
        f, l = rnd.choice(FIRST), rnd.choice(LAST)
        if (f, l) not in used and l not in ('Kessler', 'Olander', 'Thorson', 'Ruiz', 'Brandt', 'Vanderwal', 'Lund', 'Mitchell', 'Moen'):
            used.add((f, l)); return f, l
def add_contact(acct, first, last, role, rel, title=None):
    a = ACC[acct]
    key = f'{PFX}con-{len(contacts) + 1:04d}'
    dom = slug(a['name']) + '.example.org'
    contacts.append({'RPDemo_Key__c': key, 'FirstName': first, 'LastName': last, 'Title': title or role,
                     'Email': f'{first.lower()}.{last.lower().replace(" ", "")}@{dom}', 'Phone': a['phone'],
                     'MobilePhone': f"({AREA[a['state']]}) 555-{rnd.randint(2000, 9899)}", 'AccountId@Account': acct,
                     'OwnerId@User': a['owner'], 'Heiman_Department_Role_RPDemo__c': role, 'Heiman_Relationship_RPDemo__c': rel})
    used.add((first, last))
    return key

HERO = {}
# Stop 1: everybody we know, plus the new training officer we haven't met yet
HERO['kessler'] = add_contact(R1, 'Dan', 'Kessler', 'Fire Chief', 'Known')
HERO['brandt'] = add_contact(R1, 'Laura', 'Brandt', 'Assistant Chief', 'Known')
HERO['vanderwal'] = add_contact(R1, 'Cody', 'Vanderwal', 'Training Officer', 'Not Yet Met', title='Training Officer (new this fall)')
HERO['lund'] = add_contact(R1, 'Ron', 'Lund', 'Fire Board', 'Known', title='Fire Board Treasurer (signs off on purchases)')
# Stop 2: the chief on file is about to retire; the rep finds out on this visit
HERO['olander'] = add_contact(R2, 'Gary', 'Olander', 'Fire Chief', 'Known')
HERO['ruiz'] = add_contact(R2, 'Megan', 'Ruiz', 'Assistant Chief', 'Known')
HERO['haug'] = add_contact(R2, 'Tyler', 'Haug', 'Captain', 'Known')
# Stop 3 (Tea): nobody on file. That is the point.
# Stop 4: the old relationship, gone quiet
HERO['thorson'] = add_contact(R4, 'Wade', 'Thorson', 'Fire Chief', 'Known')
HERO['ekberg'] = add_contact(R4, 'Janice', 'Ekberg', 'Fire Board', 'Known', title='Fire Board Secretary')
# Stop 5: a career department, several people
HERO['mitchell'] = add_contact(R5, 'Andre', 'Mitchell', 'Battalion Chief', 'Known', title='Battalion Chief, Logistics')
HERO['moen'] = add_contact(R5, 'Kelsey', 'Moen', 'Captain', 'Known', title='Captain, Station 5')
add_contact(R5, 'Pat', 'Herrboldt', 'Purchasing', 'Known', title='Purchasing Coordinator')

left_or_new = []   # (account, departed contact key, new contact key) for the contact-change visit history
for a in accounts:
    if a['key'] in (R1, R2, R3, R4, R5): continue
    if a['status'] == 'Active':
        roles = ['Fire Chief', 'Assistant Chief', rnd.choice(['Training Officer', 'Captain']), rnd.choice(['Fire Board', 'Purchasing'])]
        if a['dtype'] == 'Industrial Brigade': roles = ['Safety Manager', 'Captain', 'Purchasing']
        keys = []
        for i, role in enumerate(roles[:rnd.randint(3, len(roles))]):
            f, l = person()
            rel = 'Known' if i < 2 or rnd.random() < 0.6 else 'Not Yet Met'
            keys.append(add_contact(a['key'], f, l, role, rel))
        if rnd.random() < 0.25:   # a chief who retired this year, and the one who replaced them
            f, l = person(); old = add_contact(a['key'], f, l, 'Fire Chief', 'No Longer There', title='Fire Chief (retired)')
            left_or_new.append((a['key'], old, keys[0]))
    elif a['status'] == 'Lapsed':
        for role in ('Fire Chief', 'Fire Board'):
            f, l = person(); add_contact(a['key'], f, l, role, 'Known')
    elif a['status'] == 'Prospect' and a['key'] != R3 and rnd.random() < 0.6:
        f, l = person(); add_contact(a['key'], f, l, 'Fire Chief', 'Not Yet Met')
CON = {c['RPDemo_Key__c']: c for c in contacts}
def cname(k): c = CON[k]; return f"{c['Title'].split(' (')[0]} {c['FirstName']} {c['LastName']}"

# ---------------------------------------------------------------- visit history (what Maps check-outs leave behind)
visits = []
def add_visit(acct, days_ago, who, result, notes, quote=None, support=None, change='No Change', change_details=''):
    a = ACC[acct]
    visits.append({'RPDemo_Key__c': f'{PFX}visit-{len(visits) + 1:04d}', 'Subject': 'Station visit', 'Status': 'Completed',
                   'Priority': 'Normal', 'ActivityDate': f'D-{days_ago}', 'TaskSubtype': 'Task',
                   'WhatId@': f'Account:{acct}', 'WhoId@': f'Contact:{who}' if who else '', 'OwnerId@User': a['owner'],
                   'Description': notes, 'Heiman_Visit_Result_RPDemo__c': result,
                   'Heiman_Spoke_With_RPDemo__c': cname(who) if who else '',
                   'Heiman_Send_to_Sales_Support_RPDemo__c': 'true' if quote else 'false',
                   'Heiman_Quote_Request_RPDemo__c': quote or '',
                   'Heiman_Sales_Support_Status_RPDemo__c': support or ('' if not quote else
                        'New' if days_ago <= 5 else 'In Progress' if days_ago <= 12 else 'Quote Sent'),
                   'Heiman_Contact_Change_RPDemo__c': change, 'Heiman_New_Contact_Details_RPDemo__c': change_details})

# Route stops, written out
add_visit(R1, 38, HERO['kessler'], 'Quote Requested', 'Walked the turnout gear rack with Chief Kessler. Six sets are past ten years. Board meets the second Tuesday.',
          quote='6 sets turnout coats and pants with hoods, sizes on the sizing sheet Laura sent.', support='Quote Sent')
add_visit(R1, 131, HERO['brandt'], 'Follow-Up Needed', 'Laura asked about 1.75 in hose and two combination nozzles before the spring burn season.')
add_visit(R1, 240, HERO['kessler'], 'Relationship Visit', 'Dropped off the flow test results. SCBA packs are 2012s; Chief knows the 15-year limit is coming in 2027.')
add_visit(R2, 62, HERO['olander'], 'Relationship Visit', 'Chief Olander mentioned he is thinking about stepping back after 22 years. Megan runs most of the day to day now.')
add_visit(R2, 190, HERO['ruiz'], 'Quote Requested', 'Megan wants a glove and hood restock before winter.',
          quote='12 pair structural gloves and 12 hoods.', support='Quote Sent')
add_visit(R4, 210, HERO['thorson'], 'No One Available', 'Station locked up; left a card and the new hose catalog in the door.')
add_visit(R4, 395, HERO['thorson'], 'Follow-Up Needed', 'Chief Thorson said the board froze equipment spending for a year after the new tanker.')
add_visit(R5, 21, HERO['mitchell'], 'Follow-Up Needed', 'Hose testing done. 14 lengths failed. BC Mitchell wants replacement pricing before the budget meeting.')
add_visit(R5, 95, HERO['moen'], 'Relationship Visit', 'Captain Moen showed the new engine. Asked about TIC mounts for it.')
add_visit(R5, 170, HERO['mitchell'], 'Quote Requested', 'Station 5 needs more 1.75 in and two smooth bores.',
          quote='20 lengths 1.75 in attack hose, 4 smooth bore nozzles.', support='Quote Sent')

NOTES = {
    'Quote Requested': ['Chief wants pricing on {p} before the next board meeting.', 'Asked for a quote on {p}; budget year starts in January.',
                        'Training officer asked for {p} pricing for the grant application.'],
    'Follow-Up Needed': ['Wants to see {p} in person. Bring a demo unit next time.', 'Asked about lead times on {p}.',
                         'Comparing us with another vendor on {p}. Follow up in two weeks.'],
    'Relationship Visit': ['Quick stop. Everything they bought this year is working well.', 'Dropped off the new catalog and test results.',
                           'Met the crew on shift; chief out on a call.'],
    'No One Available': ['Station empty, crew on a call. Left a card.', 'Nobody around; volunteer department, try an evening drill night.'],
}
PITCH = ['turnout gear', 'SCBA cylinders', 'a thermal imaging camera', 'battery extrication tools', 'supply hose', 'gas detectors', 'wildland gear']
open_requests = 0
for a in accounts:
    if a['key'] in (R1, R2, R3, R4, R5): continue
    people = [c['RPDemo_Key__c'] for c in contacts if c['AccountId@Account'] == a['key'] and c['Heiman_Relationship_RPDemo__c'] == 'Known']
    if a['status'] == 'Active':
        last = rnd.choice([rnd.randint(4, 60), rnd.randint(4, 60), rnd.randint(95, 160)])   # about a third are overdue
        days = sorted({last} | {rnd.randint(last + 20, 360) for _ in range(rnd.randint(1, 4))})
    elif a['status'] == 'Lapsed':
        days = sorted({rnd.randint(120, 300)} | ({rnd.randint(301, 500)} if rnd.random() < 0.5 else set()))
    else:
        days = [rnd.randint(30, 220)] if rnd.random() < 0.5 else []
    for d in days:
        result = rnd.choices(list(NOTES), weights=[3, 3, 4, 1] if a['status'] == 'Active' else [0, 2, 3, 3])[0]
        p = rnd.choice(PITCH)
        quote = f'Quote {p} for the {a["city"]} station.' if result == 'Quote Requested' else None
        support = None
        if quote and d <= 12: open_requests += 1
        add_visit(a['key'], d, rnd.choice(people) if people else None, result, rnd.choice(NOTES[result]).format(p=p), quote=quote, support=support)
# Two fresh requests waiting on sales support, so the coordinator's report has a queue on demo day
for acct, d, p in ((accounts[15]['key'], 2, 'supply hose'), (accounts[33]['key'], 4, 'SCBA cylinders')):
    who = next(c['RPDemo_Key__c'] for c in contacts if c['AccountId@Account'] == acct and c['Heiman_Relationship_RPDemo__c'] == 'Known')
    add_visit(acct, d, who, 'Quote Requested', f'Chief asked for {p} pricing this week.', quote=f'Quote {p}; chief wants it before Friday.')
# Contact changes picked up on visits (and already reflected on the contact records)
for acct, old, new in left_or_new:
    d = rnd.randint(40, 200)
    add_visit(acct, d, new, 'Relationship Visit', f'Met the new chief, {CON[new]["FirstName"]} {CON[new]["LastName"]}.',
              change='Contact Left or Retired',
              change_details=f'Chief {CON[old]["FirstName"]} {CON[old]["LastName"]} retired. New chief is {CON[new]["FirstName"]} {CON[new]["LastName"]}, {CON[new]["Email"]}.')

# ---------------------------------------------------------------- open follow-ups ("what you should do")
tasks = []
def add_task(acct, due, subject, who=None, priority='Normal', notes=''):
    a = ACC[acct]
    tasks.append({'RPDemo_Key__c': f'{PFX}task-{len(tasks) + 1:04d}', 'Subject': subject, 'Status': 'Not Started', 'Priority': priority,
                  'ActivityDate': f'D+{due}', 'TaskSubtype': 'Task', 'WhatId@': f'Account:{acct}', 'WhoId@': f'Contact:{who}' if who else '',
                  'OwnerId@User': a['owner'], 'Description': notes})
add_task(R1, 0, 'Confirm turnout gear fit; meet the new training officer', HERO['kessler'], 'High',
         'Gear shipped two weeks ago. Cody Vanderwal started as training officer this fall and we have not met him.')
add_task(R1, 0, 'Ask about the 2027 SCBA replacement budget', HERO['lund'], 'Normal', 'Packs are 2012s. Board treasurer signs off.')
add_task(R2, 0, 'Check in with Chief Olander on succession', HERO['olander'], 'Normal', 'He hinted at retiring on the last visit.')
add_task(R3, 0, 'Introduce Heiman at the Tea station and find who buys', None, 'High', 'Never sold here. No contacts on file.')
add_task(R4, 0, 'Re-engage Split Rock: what are they buying, and from whom?', HERO['thorson'], 'High', 'No orders in 15 months; spending freeze should be over.')
add_task(R5, 0, 'Bring replacement pricing for the 14 failed hose lengths', HERO['mitchell'], 'High', 'Budget meeting is next week.')
for a in rnd.sample([a for a in accounts if a['status'] == 'Active' and a['owner'] != 'presenter'], 6):
    add_task(a['key'], rnd.randint(1, 10), rnd.choice(['Follow up on quote', 'Schedule annual SCBA flow testing', 'Drop off hose test results',
                                                     'Ask about grant timeline']))

# ---------------------------------------------------------------- next-visit focus (the tooltip line)
FOCUS = {R1: 'Gear shipped 2 weeks ago: confirm fit. Meet Cody, the new training officer. SCBA packs hit 15 years in 2027.',
         R2: 'Chief Olander may be retiring. Find out who takes over purchasing.',
         R3: 'Never sold here. Introduce Heiman and find out who runs purchasing.',
         R4: 'No orders in 15 months. Find out who they are buying from now.',
         R5: '14 hose lengths failed testing. Bring replacement pricing.'}
GENERIC = {'Active': ['Annual SCBA flow testing is due next month.', 'Ask about next year\'s turnout gear budget.',
                      'Follow up on the last quote.', 'Check interest in a thermal imaging camera upgrade.', 'Grant season: offer quote support.'],
           'Lapsed': ['No orders in over a year. Find out who they buy from now.'],
           'Prospect': ['Never purchased. Introduce Heiman and find the purchasing contact.']}

# ---------------------------------------------------------------- write
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT): os.remove(os.path.join(OUT, f))
def save(name, rows, cols=None):
    cols = cols or [c for c in rows[0] if not c.startswith('_')]
    with open(f'{OUT}/{name}', 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
        for r in rows: w.writerow([r.get(c, '') for c in cols])

CODES = {'HF-GC-CAC': '4519-CAC', 'HF-GC-PAC': '4519-PAC', 'HF-GC-CAI': '4519-CAI', 'HF-GC-PAI': '4519-PAI', 'HF-GC-REPAIR': '4519-REPAIR',
         'HF-FB-HBC': '4519-HBC-S', 'HF-FB-HBCR': '4519-HBC-REPAIR-S', 'HF-FB-WC': '4519-WC', 'HF-FB-PANEL': '4519-PANEL-S',
         'HF-FB-PLATE': '4519-NAMEPLATE', 'HF-FB-PUMP': '4519-INSTALL-S',
         'HF-SC-4500': '1610-SCB.450.045.1', 'HF-SC-CYL45': '1610-CYL.450.045.2', 'HF-SC-MASK': '1610-MSK.200.010.1',
         'HF-TG-COAT': '1420-TOG.100.201.4', 'HF-TG-PANT': '1420-TOG.100.202.4', 'HF-TG-HELM': '1420-HLM.110.001.2', 'HF-TG-BOOT': '1420-BT.120.300.1',
         'HF-TG-GLOVE': '1420-GLV.130.010.3', 'HF-TG-HOOD': '1420-HD.140.020.1', 'HF-TG-WILD': '1420-WLD.150.050.2',
         'HF-HN-175': '1210-HSE.175.050.1', 'HF-HN-250': '1210-HSE.250.050.1', 'HF-HN-LDH5': '1210-LDH.500.100.1',
         'HF-HN-COMBO': '1220-NOZ.150.100.2', 'HF-HN-SMOOTH': '1220-NOZ.150.200.1', 'HF-RT-SPREAD': '1810-ART.300.101.1',
         'HF-RT-CUTTER': '1810-ART.300.102.1', 'HF-RT-STRUT': '1810-ART.500.102.2', 'HF-RT-TRI': '1984-ART5001033',
         'HF-DT-TIC': '1710-TIC.100.001.3', 'HF-DT-GAS4': '1710-GAS.400.001.1', 'HF-SV-FLOW': '9010-SVC-SCB-FLOW',
         'HF-SV-HOSE': '9010-SVC-HSE-TEST', 'HF-SV-PUMP': '9010-SVC-PMP-TEST'}
save('01_Product2.csv', [{'RPDemo_Key__c': k, 'Name': n, 'ProductCode': CODES[code], 'Description': n, 'IsActive': 'true', 'Heiman_Product_Line_RPDemo__c': line}
                         for code, (k, n, line, _) in PROD.items()])
save('02_Account.csv', [{'RPDemo_Key__c': a['key'], 'Name': a['name'], 'Phone': a['phone'],
                         'BillingStreet': a['street'], 'BillingCity': a['city'], 'BillingStateCode': a['state'], 'BillingPostalCode': a['zip'], 'BillingCountryCode': 'US',
                         'ShippingStreet': a['street'], 'ShippingCity': a['city'], 'ShippingStateCode': a['state'], 'ShippingPostalCode': a['zip'], 'ShippingCountryCode': 'US',
                         'OwnerId@User': a['owner'], 'Heiman_Sage_Customer_No_RPDemo__c': a['sage_no'], 'Heiman_Customer_Status_RPDemo__c': a['status'],
                         'Heiman_Department_Type_RPDemo__c': a['dtype'], 'Heiman_Territory_RPDemo__c': a['terr'],
                         'Heiman_Last_Purchase_RPDemo__c': a['last_purchase'], 'Heiman_Sales_12_Months_RPDemo__c': a['last12'],
                         'Heiman_Sales_Prior_12_Months_RPDemo__c': a['prior12'],
                         'Heiman_Next_Visit_Focus_RPDemo__c': FOCUS.get(a['key']) or rnd.choice(GENERIC[a['status']])} for a in accounts])
save('03_Contact.csv', contacts)
save('04_Sales_Order.csv', orders)
save('05_Order_Line.csv', lines)
save('06_Task_Visit.csv', visits)
save('07_Task_Follow_Up.csv', tasks)

plan = {
    'keyPrefix': PFX,
    'users': USERS,
    'steps': [
        {'file': '01_Product2.csv', 'object': 'Product2', 'mode': 'upsert', 'recordType': 'Heiman_Product_RPDemo'},
        {'file': '02_Account.csv', 'object': 'Account', 'mode': 'upsert', 'recordType': 'Heiman_Fire_Department_RPDemo'},
        {'file': '03_Contact.csv', 'object': 'Contact', 'mode': 'upsert', 'recordType': 'Heiman_Contact_RPDemo'},
        {'file': '04_Sales_Order.csv', 'object': 'Heiman_Sales_Order_RPDemo__c', 'mode': 'upsert'},
        {'file': '05_Order_Line.csv', 'object': 'Heiman_Order_Line_RPDemo__c', 'mode': 'replace', 'replaceWhere': "RPDemo_Key__c LIKE 'heiman-ol-%'"},   # replace: a regenerated file never leaves old lines behind
        {'file': '06_Task_Visit.csv', 'object': 'Task', 'mode': 'replace', 'replaceWhere': "RPDemo_Key__c LIKE 'heiman-visit-%'"},
        {'file': '07_Task_Follow_Up.csv', 'object': 'Task', 'mode': 'replace', 'replaceWhere': "RPDemo_Key__c LIKE 'heiman-task-%'"},
    ],
    'check': [
        {'label': 'Stop 1, Brandon (hero)', 'file': '02_Account.csv', 'match': {'Name': 'Big Sioux Valley'},
         'fields': ['Heiman_Customer_Status_RPDemo__c', 'Heiman_Last_Purchase_RPDemo__c', 'Heiman_Sales_12_Months_RPDemo__c']},
        {'label': 'Stop 3, Tea (never purchased)', 'file': '02_Account.csv', 'match': {'Name': 'Tea Area'},
         'fields': ['Heiman_Customer_Status_RPDemo__c', 'Heiman_Sales_12_Months_RPDemo__c']},
        {'label': 'Stop 4, Hartford (lapsed)', 'file': '02_Account.csv', 'match': {'Name': 'Split Rock'},
         'fields': ['Heiman_Customer_Status_RPDemo__c', 'Heiman_Last_Purchase_RPDemo__c', 'Heiman_Sales_Prior_12_Months_RPDemo__c']},
    ],
}
json.dump(plan, open(f'{OUT}/load-plan.json', 'w'), indent=2, ensure_ascii=False)

# ---------------------------------------------------------------- summary for the README
print(f'{len(accounts)} departments ({sum(a["status"] == "Active" for a in accounts)} active, {sum(a["status"] == "Lapsed" for a in accounts)} lapsed, '
      f'{sum(a["status"] == "Prospect" for a in accounts)} never purchased), {len(contacts)} contacts, {len(PROD)} products, '
      f'{len(orders)} orders, {len(lines)} order lines, {len(visits)} visits, {len(tasks)} open follow-ups')
for k in (R1, R2, R3, R4, R5):
    a = ACC[k]
    lv = [int(v['ActivityDate'][2:]) for v in visits if v['WhatId@'] == f'Account:{k}']
    print(f"  {a['name']:<38} {a['status']:<9} last purchase {a['last_purchase'] or '-':<6} 12 mo ${a['last12']:>7,} prior ${a['prior12']:>7,} last visit {('D-' + str(min(lv))) if lv else 'never'}")
due = [a for a in accounts if not any(v['WhatId@'] == f"Account:{a['key']}" and int(v['ActivityDate'][2:]) <= 90 for v in visits)]
print(f'  visit due (no activity in 90 days): {len(due)}; quote requests waiting on sales support: '
      f"{sum(1 for v in visits if v['Heiman_Send_to_Sales_Support_RPDemo__c'] == 'true' and v['Heiman_Sales_Support_Status_RPDemo__c'] != 'Quote Sent')}")

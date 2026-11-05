"""MFG Chemical dummy data generator.
Builds the load files for prospects/mfg-chemical/data from a recipe, then checks the output against the recipe.
Dates are written relative to the load day (D-30, D+14, D-2T15:00:00Z); relationships as RPDemo keys."""
import csv, os, random, math, json, sys
from collections import defaultdict, Counter
random.seed(20261030)
OUT = '/home/claude/out/prospects/mfg-chemical/data'
os.makedirs(OUT, exist_ok=True)
R = random

def key(t, n): return f'mfg-{t}-{n:04d}'
def D(days): return f'D{"+" if days >= 0 else "-"}{abs(int(days))}'
def DT(days, hour): return f'{D(days)}T{hour:02d}:00:00Z'
FILES = {}
def save(name, rows, cols):
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerow(cols)
        for r in rows: w.writerow([r.get(c, '') for c in cols])
    FILES[name] = len(rows)

# ======================= RECIPE =======================
OWNERS = ['presenter', 'rep-1', 'rep-2', 'rep-3', 'rep-4']
# products: code, name, division, category, list price/lb, cost/lb, target margin/lb, quote only
PRODUCTS = [
 # MFG (Chempax): polymers, surfactants and esters for coatings, energy, mining, agriculture and personal care
 ('SC-3', 'Surfactant Concentrate SC-3', 'MFG', 'Surfactants', 1.62, 1.30, 0.30, False),
 ('WA-45', 'Wetting Agent WA-45', 'MFG', 'Coatings Additives', 1.84, 1.42, 0.32, False),
 ('DF-210', 'Defoamer DF-210', 'MFG', 'Coatings Additives', 1.70, 1.36, 0.30, False),
 ('FS-80', 'Flow and Leveling Agent FS-80', 'MFG', 'Coatings Additives', 1.75, 1.40, 0.32, False),
 ('LA-12', 'Agricultural Emulsifier LA-12', 'MFG', 'Surfactants', 2.05, 1.58, 0.38, False),
 ('AS-40', 'Pipeline Corrosion Inhibitor AS-40', 'MFG', 'Mining and Energy', 2.40, 1.86, 0.45, False),
 ('DX-5', 'Flotation Collector DX-5', 'MFG', 'Mining and Energy', 2.18, 1.70, 0.40, False),
 ('NS-90', 'Nonionic Surfactant NS-90', 'MFG', 'Surfactants', 1.48, 1.20, 0.24, False),
 ('SQ-7', 'Metalworking Ester SQ-7', 'MFG', 'Esters', 1.35, 1.08, 0.22, False),
 ('PB-2', 'Pigment Dispersant PB-2', 'MFG', 'Polymers', 1.12, 0.90, 0.18, False),
 ('LB-60', 'Emollient Ester LB-60', 'MFG', 'Esters', 1.95, 1.52, 0.36, False),
 ('AM-9', 'Custom Antimicrobial AM-9', 'MFG', 'Coatings Additives', 0, 2.65, 0.45, True),
 # HPP (Sage): water treatment polymers
 ('HD-60', 'Scale Inhibitor HD-60', 'HPP', 'Water Treatment', 2.20, 1.60, 0.50, False),
 ('HS-12', 'Cooling Water Dispersant HS-12', 'HPP', 'Water Treatment', 2.45, 1.85, 0.50, False),
 ('SR-30', 'Flocculant SR-30', 'HPP', 'Water Treatment', 2.60, 1.98, 0.52, False),
 ('BL-200', 'Coagulant BL-200', 'HPP', 'Water Treatment', 0.98, 0.78, 0.16, False),
 ('TK-15', 'Thickener TK-15', 'HPP', 'Polymers', 1.90, 1.45, 0.38, False),
 ('FR-8', 'Friction Reducer FR-8', 'HPP', 'Mining and Energy', 2.85, 2.15, 0.60, False),
 ('HD-75', 'Polyacrylate Dispersant HD-75', 'HPP', 'Polymers', 2.35, 1.74, 0.52, False),
 ('RX-1', 'Custom Copolymer RX-1', 'HPP', 'Polymers', 0, 3.10, 0.55, True),
 # NetSuite Integration: solid water treatment chemistry
 ('CC-10', 'Solid Cooling Tower Treatment CC-10', 'NetSuite Integration', 'Solid Water Treatment', 1.38, 1.05, 0.28, False),
 ('DG-4', 'Solid Boiler Treatment DG-4', 'NetSuite Integration', 'Solid Water Treatment', 1.55, 1.18, 0.31, False),
 ('FF-22', 'Solid Biocide Tablet FF-22', 'NetSuite Integration', 'Solid Water Treatment', 2.10, 1.60, 0.42, False),
 ('NT-3', 'Solid Corrosion Inhibitor NT-3', 'NetSuite Integration', 'Solid Water Treatment', 1.25, 0.96, 0.24, False),
]
P = {p[0]: dict(code=p[0], name=p[1], div=p[2], cat=p[3], price=p[4], cost=p[5], target=p[6], qonly=p[7], key=key('prod', i + 1)) for i, p in enumerate(PRODUCTS)}
ERP = {'MFG': 'Chempax', 'HPP': 'Sage', 'NetSuite Integration': 'NetSuite'}
DIVPRODS = {d: [c for c in P if P[c]['div'] == d and not P[c]['qonly']] for d in ERP}

CITIES = [('Dalton', 'GA', '30720', ['S Thornton Ave', 'Abutment Rd', 'Carbondale Rd', 'Callahan Rd', 'E Walnut Ave', 'Industrial Blvd'], '706'),
          ('Dalton', 'GA', '30721', ['Cleveland Hwy', 'Chattanooga Rd', 'Riverbend Rd'], '706'),
          ('Chatsworth', 'GA', '30705', ['GI Maddox Pkwy', 'N 3rd Ave', 'Industrial Blvd'], '706'),
          ('Calhoun', 'GA', '30701', ['S Wall St', 'Industrial Park Rd', 'Red Bud Rd'], '706'),
          ('Ringgold', 'GA', '30736', ['Battlefield Pkwy', 'Alabama Hwy'], '706'),
          ('Rocky Face', 'GA', '30740', ['Rocky Face Rd', 'Tunnel Hill Rd'], '706'),
          ('LaFayette', 'GA', '30728', ['N Main St', 'Industrial Park Dr'], '706'),
          ('Rome', 'GA', '30161', ['Shorter Ave', 'Redmond Rd'], '706'),
          ('Cartersville', 'GA', '30120', ['Main St', 'Industrial Park Rd'], '770'),
          ('Chattanooga', 'TN', '37421', ['Lee Hwy', 'Shallowford Rd', 'Jersey Pike'], '423'),
          ('Chattanooga', 'TN', '37406', ['Amnicola Hwy', 'Wilcox Blvd'], '423'),
          ('Cleveland', 'TN', '37311', ['Paul Huff Pkwy', 'Industrial Way'], '423'),
          ('Fort Payne', 'AL', '35967', ['Gault Ave N', 'Airport Rd'], '256'),
          ('Scottsboro', 'AL', '35768', ['Veterans Dr', 'County Park Rd'], '256'),
          ('Huntsville', 'AL', '35811', ['Pulaski Pike', 'Jordan Ln'], '256'),
          ('Gainesville', 'GA', '30501', ['Atlanta Hwy', 'Industrial Blvd'], '770'),
          ('Greenville', 'SC', '29605', ['Mauldin Rd', 'Old Hundred Rd'], '864'),
          ('Spartanburg', 'SC', '29303', ['Fairforest Rd', 'Asheville Hwy'], '864'),
          ('Knoxville', 'TN', '37921', ['Middlebrook Pike', 'Western Ave'], '865')]
PLACES = ['Crestline', 'Apex', 'Lookout Valley', 'Summit', 'Coosa', 'Pinecrest', 'Ironwood', 'Oak Hollow', 'Stonebridge', 'Red Clay', 'Mill Creek',
          'Cedar Bluff', 'Highpoint', 'Laurel', 'Chestnut Ridge', 'Fox Run', 'Brookline', 'Silver Creek', 'Hawthorne', 'Sequoyah', 'Etowah',
          'Conasauga', 'Oostanaula', 'Tallapoosa', 'Varnell', 'Hamilton Mill', 'Whitfield', 'Murray', 'Signal Mountain', 'Pigeon Mountain',
          'Taylor Ridge', 'Rock Spring', 'Prater', 'Holly Creek', 'Mountain Creek', 'Coahulla', 'Swamp Creek', 'Mill Valley', 'Northgate',
          'Southern Loom', 'Keystone', 'Tri-State', 'Valley Forge', 'Greenway', 'Westfield', 'Eastgate', 'Harbor Line', 'Copper Hill',
          'Bluff City', 'Tanglewood', 'Willow Bend', 'Springdale', 'Thornbury', 'Briarwood', 'Kingsley', 'Ashford', 'Bramble', 'Dover Ridge',
          'Elm Grove', 'Fairmont', 'Glenwood', 'Harrow', 'Ivy Ridge', 'Juniper', 'Kestrel', 'Larkspur', 'Meadowbrook', 'Norcross Fiber',
          'Overlook', 'Piedmont', 'Quarry Run', 'Rosewood', 'Sawmill', 'Timberline', 'Union Point', 'Vantage', 'Wexford', 'Yellow Creek',
          'Zephyr', 'Alder', 'Birchwood', 'Calloway', 'Driftwood', 'Emberly', 'Falcon', 'Granite', 'Heron', 'Indigo', 'Jasper', 'Kinsey',
          'Lantern', 'Marlowe', 'Nettle', 'Orchard', 'Pembrook', 'Quill', 'Rowan', 'Sable', 'Tidewater', 'Upland', 'Verity', 'Winslow']
TYPES_TEX = ['Coatings', 'Paint Co.', 'Industrial Finishes', 'Crop Solutions', 'Energy Services', 'Minerals', 'Personal Care Labs', 'Metalworking Fluids', 'Resins', 'Specialty Products']
TYPES_IND = ['Water Services', 'Water Treatment', 'Paper Mill', 'Utility Services']
TYPES_CLEAN = ['Water Solutions', 'Water Management', 'Cooling Systems', 'Boiler Services']
FIRST = ['Dale', 'Teresa', 'Raj', 'Brenda', 'Greg', 'Angela', 'Marcus', 'Tonya', 'Kevin', 'Lisa', 'Darrell', 'Heather', 'Chris', 'Amy', 'Jason',
         'Melissa', 'Travis', 'Rhonda', 'Brian', 'Kelly', 'Scott', 'Dana', 'Wesley', 'Carmen', 'Luis', 'Priya', 'Hector', 'Monica', 'Derek',
         'Paula', 'Victor', 'Sheila', 'Andre', 'Tamara', 'Rick', 'Denise', 'Jamal', 'Kristin', 'Owen', 'Leah', 'Ray', 'Cheryl', 'Nate', 'Gina',
         'Troy', 'Wanda', 'Eric', 'Jill', 'Felix', 'Rosa', 'Martin', 'Erin', 'Calvin', 'Yolanda', 'Grant', 'Holly', 'Isaac', 'Joyce', 'Keith', 'Lori']
LAST = ['Whitmore', 'Nunn', 'Patel', 'Cole', 'Hensley', 'Pruitt', 'Dalton', 'Ledford', 'Cantrell', 'Barnett', 'Gilreath', 'Brock', 'Sizemore',
        'Holloway', 'McCurdy', 'Ownby', 'Tate', 'Varner', 'Witt', 'Yates', 'Ramirez', 'Nguyen', 'Shah', 'Morales', 'Kim', 'Reyes', 'Carver',
        'Duckett', 'Elrod', 'Frady', 'Goforth', 'Harrell', 'Ingle', 'Jolley', 'Keener', 'Langston', 'Mathis', 'Nix', 'Oliver', 'Painter',
        'Quarles', 'Rakestraw', 'Silvers', 'Tillery', 'Underwood', 'Vance', 'Waldrop', 'Lowery', 'Treadway', 'Stamey']
ROLE_TITLES = {'Purchasing': ['Purchasing Manager', 'Senior Buyer', 'Procurement Manager', 'Buyer'],
               'Plant Manager': ['Plant Manager', 'Production Manager', 'Operations Manager'],
               'Quality and Lab': ['Quality Manager', 'Lab Manager', 'Process Chemist'],
               'Accounts Payable': ['AP Specialist', 'Accounts Payable Manager'],
               'Executive': ['VP of Operations', 'President', 'General Manager', 'COO']}

# ======================= ACCOUNTS =======================
used_names = set(); accounts = []
def make_name(kind):
    while True:
        place = R.choice(PLACES)
        t = R.choice(TYPES_CLEAN if kind == 'clean' else (TYPES_IND if kind == 'ind' else TYPES_TEX))
        n = f'{place} {t}'
        if n not in used_names and 'Ridgeway' not in n and not ('Paper Mill' in n and 'Mill' in place): used_names.add(n); return n
def addr():
    c = R.choice(CITIES)
    return dict(BillingStreet=f'{R.randint(100, 4800)} {R.choice(c[3])}', BillingCity=c[0], BillingStateCode=c[1], BillingPostalCode=c[2],
                BillingCountryCode='US', Phone=f'({c[4]}) 555-{R.randint(100, 999):04d}')
def acct(name, size, divs, owner, industry='Manufacturing', special=None, **kw):
    a = dict(key=key('acct', len(accounts) + 1), Name=name, size=size, divs=divs, owner=owner, Industry=industry, special=special, **addr())
    a.update(kw); used_names.add(name); accounts.append(a); return a

HERO = acct('Ridgeway Coatings', 'large', ['MFG', 'HPP'], 'presenter', industry='Manufacturing', special='hero',
            BillingStreet='2200 S Thornton Ave', BillingCity='Dalton', BillingStateCode='GA', BillingPostalCode='30720', Phone='(706) 555-0190')
CREST = acct('Crestline Polymers', 'xl', ['MFG', 'HPP'], 'rep-1', industry='Chemicals', special='outlier')
LAPSED = [acct('Cohutta Industrial Finishes', 'mid', ['MFG'], 'rep-2', special='lapsed', lapse=214),
          acct('Tunnel Hill Water Services', 'mid', ['MFG', 'HPP'], 'rep-3', special='lapsed', lapse=196),
          acct(make_name('tex'), 'small', ['MFG'], 'rep-4', special='lapsed', lapse=232),
          acct(make_name('tex'), 'small', ['HPP'], 'rep-1', special='lapsed', lapse=188),
          acct(make_name('tex'), 'mid', ['MFG'], 'presenter', special='lapsed', lapse=261)]
NSONLY = [acct(make_name('clean'), 'mid', ['NetSuite Integration'], o, industry='Environmental', special='netsuite_only') for o in ['rep-2', 'rep-3', 'presenter']]
# owner weights: a clear leader and a laggard
owner_cycle = ['rep-1'] * 23 + ['rep-2'] * 18 + ['presenter'] * 13 + ['rep-3'] * 18 + ['rep-4'] * 18
R.shuffle(owner_cycle)
cross = 0
while len(accounts) < 100:
    i = len(accounts)
    size = R.choices(['large', 'mid', 'small'], [12, 40, 48])[0]
    r = R.random()
    if cross < 30 and r < 0.45: divs = ['MFG', 'HPP']; cross += 1
    elif r < 0.45: divs = ['MFG', 'NetSuite Integration']
    elif r < 0.72: divs = ['MFG']
    else: divs = ['HPP']
    kind = 'ind' if (R.random() < 0.2 or divs == ['HPP']) else 'tex'
    nm = make_name(kind)
    ind = ('Environmental' if 'Water' in nm else 'Utilities' if 'Utility' in nm else 'Manufacturing') if kind == 'ind' else \
          ('Agriculture' if 'Crop' in nm else 'Energy' if 'Energy' in nm else 'Chemicals' if nm.endswith(('Resins', 'Specialty Products')) else 'Manufacturing')
    acct(nm, size, divs, owner_cycle.pop(), industry=ind)

# ======================= CUSTOMER PRODUCTS AND ORDERS =======================
ANNUAL = {'xl': (330000, 420000), 'large': (90000, 260000), 'mid': (25000, 90000), 'small': (6000, 26000)}
DISC = {'xl': 0.88, 'large': 0.97, 'mid': 1.0, 'small': 1.04}
cps, orders = [], []
order_seq = {'Chempax': 118000, 'Sage': 52000, 'NetSuite': 30000}
import datetime as _dt
GEN_DAY = _dt.date(2026, 11, 2)
MONTH_FACTOR = {1: 0.85, 2: 0.95, 3: 1.12, 4: 1.18, 5: 1.15, 6: 1.08, 7: 0.90, 8: 1.02, 9: 1.06, 10: 1.0, 11: 0.88, 12: 0.72}
def season(day):  # coatings season: spring-summer build, July shutdown week, holiday slowdown
    return MONTH_FACTOR[(GEN_DAY + _dt.timedelta(days=day)).month]
def make_cp(a, code, annual, growth, disc, stop_after=None, price_drift=0.0, first_back=730):
    p = P[code]; erp = ERP[p['div']]
    cp = dict(key=key('cp', len(cps) + 1), a=a, code=code, erp=erp, div=p['div'], target=p['target'], notes='')
    cps.append(cp)
    interval = R.randint(28, 56); day = -first_back + R.randint(0, interval)
    per_order = annual * interval / 365
    lines = []
    while day < -1:
        if stop_after is not None and day > -stop_after: break
        t = (day + 730) / 365  # years since start
        lbs = per_order * (1 + growth) ** (t - 1.5) * season(day) * R.uniform(0.9, 1.1)
        lbs = max(50, round(lbs / 50) * 50)
        list_price = p['price'] if p['price'] else p['cost'] + p['target'] + 0.15
        price = round(list_price * disc * (1 + price_drift * (t - 1)) * (1.05 if day > -305 else 1.0), 2)  # Jan 2026 price letter
        cost = round(p['cost'] * (1 + 0.012 * t + (0.07 if day > -490 else 0)), 2)  # mid-2025 raw material spike, then creep
        lines.append(dict(day=day, lbs=lbs, price=price, cost=cost))
        day += interval + R.randint(-6, 6)
    cp['lines'] = lines
    return cp
TIERS = ['A'] * 18 + ['B'] * 33 + ['C'] * 32 + ['D'] * 10
R.shuffle(TIERS)
TIER = {'A': ((0.08, 0.25), 1.05), 'B': ((-0.04, 0.10), 1.02), 'C': ((-0.22, -0.06), 1.0), 'D': ((-0.45, -0.22), 0.97)}
def growth_draw(a):
    lo, hi = TIER[a['tier']][0]
    return R.uniform(lo, hi) if R.random() < 0.8 else R.uniform(-0.1, 0.1)

# Hero: six products, FS-80 down about 31%, its last order four months ago, its price slipping
# Overall slightly down (FS-80 drags it) and just under 500K lbs, so the grade sits right above the B line.
for code, annual, g, drift, stop in [('SC-3', 150000, -0.04, 0, None), ('WA-45', 75000, -0.03, 0, None), ('DF-210', 95000, -0.14, 0, None),
                                     ('FS-80', 90000, 0.03, -0.03, 120), ('HD-60', 56000, 0.05, 0, None), ('HS-12', 38000, 0.0, 0, None)]:
    make_cp(HERO, code, annual, g, 1.06 if code != 'FS-80' else 0.92, stop_after=stop, price_drift=drift)  # only FS-80 under target
# Crestline: biggest volume, thinnest margin, still growing
for code in ['SC-3', 'WA-45', 'NS-90', 'BL-200', 'HD-75']:
    make_cp(CREST, code, R.randint(*ANNUAL['xl']), R.uniform(0.30, 0.45), DISC['xl'] - 0.01)
for a in accounts:
    a['tier'] = 'D' if a['special'] == 'lapsed' else ('B' if a['special'] in ('hero', 'outlier') else TIERS.pop())
for a in accounts:
    if a['special'] in ('hero', 'outlier'): continue
    pool = [c for d in a['divs'] for c in DIVPRODS[d]]
    n = {'large': (5, 7), 'mid': (3, 5), 'small': (2, 4)}[a['size']]
    codes = R.sample(pool, min(len(pool), R.randint(*n)))
    for c in codes:
        lo, hi = ANNUAL[a['size']]
        stop = a.get('lapse')
        make_cp(a, c, R.randint(lo, hi), growth_draw(a), DISC[a['size']] * TIER[a['tier']][1] * R.uniform(0.98, 1.02), stop_after=stop)

def scale_window(cp, lo, hi, target):
    ls = [x for x in cp['lines'] if lo <= x['day'] < hi]; tot = sum(x['lbs'] for x in ls)
    for x in ls: x['lbs'] = max(50, round(x['lbs'] * target / tot / 50) * 50)
fs80cp = next(c for c in cps if c['a'] is HERO and c['code'] == 'FS-80')
scale_window(fs80cp, -365, 0, 62000); scale_window(fs80cp, -730, -365, 90000)
# stamp 12-month windows and write orders
for cp in cps:
    l12 = [x for x in cp['lines'] if x['day'] >= -365]; pr = [x for x in cp['lines'] if -730 <= x['day'] < -365]
    cp['l12'] = sum(x['lbs'] for x in l12); cp['prior'] = sum(x['lbs'] for x in pr)
    cp['rev12'] = round(sum(x['lbs'] * x['price'] for x in l12), 2); cp['mar12'] = round(sum(x['lbs'] * (x['price'] - x['cost']) for x in l12), 2)
    cp['first'] = min(x['day'] for x in cp['lines']); cp['last'] = max(x['day'] for x in cp['lines'])
    cp['last_price'] = max(cp['lines'], key=lambda x: x['day'])['price']
    for n, x in enumerate(cp['lines']):
        order_seq[cp['erp']] += R.randint(3, 40)
        num = {'Chempax': f'CPX-SO-{order_seq["Chempax"]}', 'Sage': f'SG-{order_seq["Sage"]}', 'NetSuite': f'NS-SO{order_seq["NetSuite"]}'}[cp['erp']]
        orders.append(dict(key=key('ph', len(orders) + 1), cp=cp, num=num, **x))
HERO_NOTES = {'FS-80': 'Used in the architectural paint lines (1 and 2). Ships in 275-gal totes, CoA with every shipment. Dale reorders about every six weeks; gaps longer than that usually mean they are trialing someone else.',
              'SC-3': 'Base surfactant for all three paint lines. Bulk tanker deliveries, Tuesday dock appointments only.',
              'HD-60': 'Cooling tower scale inhibitor. Raj approves any formulation change in writing.'}
for cp in cps:
    if cp['a'] is HERO and cp['code'] in HERO_NOTES: cp['notes'] = HERO_NOTES[cp['code']]
    elif R.random() < 0.25:
        cp['notes'] = R.choice(['Ships in 275-gal totes. CoA required with every shipment.', 'Drums only; their dock cannot take totes.',
                                'Price reviewed every January. Watch for competitor quotes in Q4.', 'Used on the finishing line; spec sheet on file.',
                                'Seasonal: volume peaks in spring production.', 'Consolidate with other products on the same truck to hit freight minimums.'])

# ======================= GRADE CHECK (mirrors the Salesforce formulas) =======================
def cp_score(cp):
    l, p = cp['l12'], cp['prior']
    if p == 0: vol = 40
    else:
        g = (l - p) / p
        vol = 55 if g >= 0.10 else 45 if l >= p else 30 if g >= -0.10 else 15 if g >= -0.25 else 0
    t = cp['target']
    if l == 0 or t == 0: mar = 20
    else:
        m = cp['mar12'] / l
        mar = 45 if m >= t * 1.1 else 38 if m >= t else 25 if m >= t * 0.85 else 12 if m >= t * 0.7 else 0
    return vol + mar
ASSESS = {'Strong': 10, 'Steady': 6, 'At Risk': 0, 'High': 10, 'Medium': 5, 'Low': 0}
PRESSURE = {'Low': 10, 'Moderate': 5, 'High': 0}
def below_target(c): return c['l12'] > 0 and c['mar12'] / c['l12'] < c['target']
def data_points(a):  # mirrors the Account formulas: buying trend, margin vs target, last order, account size
    mine = [c for c in cps if c['a'] is a]
    l12 = sum(c['l12'] for c in mine); pr = sum(c['prior'] for c in mine)
    if pr > 0:
        g = (l12 - pr) / pr
        bt = 20 if g >= 0.10 else 15 if l12 >= pr else 8 if g >= -0.10 else 3 if g >= -0.25 else 0
    else: bt = 10 if l12 > 0 else 0
    active = [c for c in mine if c['l12'] > 0]
    share = (len(active) - sum(1 for c in active if below_target(c))) / len(active) if active else 0
    mp = (20 if share >= 1 else 15 if share >= 0.75 else 10 if share >= 0.5 else 5 if share >= 0.25 else 0) if active else 0
    days = -max(c['last'] for c in mine)
    rec = 15 if days <= 30 else 11 if days <= 60 else 8 if days <= 90 else 4 if days <= 180 else 0
    vol = 15 if l12 >= 500000 else 10 if l12 >= 200000 else 5 if l12 >= 50000 else 0
    return bt + mp + rec + vol
def letter(s): return 'A' if s >= 80 else 'B' if s >= 60 else 'C' if s >= 40 else 'D'
def grade(a):
    s = data_points(a) + ASSESS[a['rel']] + ASSESS[a['growth']] + PRESSURE[a['pressure']]
    return letter(s), s
# Rep assessment picklists: set from each account's tier (separate random stream, so nothing else moves).
R4 = random.Random(23)
LEAN = {'A': (['Strong'] * 3 + ['Steady'], ['High'] * 2 + ['Medium'] * 2, ['Low'] * 2 + ['Moderate'] * 2),
        'B': (['Strong', 'Steady', 'Steady'], ['Medium'] * 2 + ['High', 'Low'], ['Moderate'] * 2 + ['Low', 'High']),
        'C': (['Steady'] * 2 + ['At Risk'], ['Medium', 'Low', 'Low'], ['Moderate', 'High', 'High']),
        'D': (['At Risk'] * 2 + ['Steady'], ['Low'] * 3 + ['Medium'], ['High'] * 2 + ['Moderate'])}
for a in accounts:
    rels, grows, press = LEAN[a['tier']]
    a['rel'], a['growth'], a['pressure'] = R4.choice(rels), R4.choice(grows), R4.choice(press)
for a in [CREST]: a['rel'], a['growth'], a['pressure'] = 'Steady', 'High', 'Moderate'
for a in NSONLY: a['growth'] = 'High'
# Hero sits just above the B line with Moderate pressure, so switching it to High drops the grade to C live.
hd = data_points(HERO)
choices = [(r, g) for r in ['Strong', 'Steady', 'At Risk'] for g in ['Low', 'Medium', 'High']
           if 60 <= hd + ASSESS[r] + ASSESS[g] + 5 < 65]
HERO['rel'], HERO['growth'] = choices[0] if choices else ('Strong', 'Low')
HERO['pressure'] = 'Moderate'
for a in accounts: a['grade'], a['score'] = grade(a)

# ======================= CONTACTS =======================
contacts = []
def contact(a, first, last, role, notes=''):
    c = dict(key=key('con', len(contacts) + 1), a=a, FirstName=first, LastName=last, role=role, Title=R.choice(ROLE_TITLES[role]),
             notes=notes)
    dom = ''.join(ch for ch in a['Name'].lower() if ch.isalnum())[:18]
    c['Email'] = f'{first[0].lower()}{last.lower()}@{dom}.example.com'
    c['Phone'] = a['Phone'][:9] + '-' + f'{R.randint(100, 999):04d}'; c['MobilePhone'] = a['Phone'][:6] + f'555-{R.randint(1000, 9999)}'
    contacts.append(c); return c
HC = [contact(HERO, 'Dale', 'Whitmore', 'Purchasing', 'Prefers calls before 9 am. Reorders FS-80 roughly every six weeks. Budgets reset in October. Will push back on any price increase without 60 days notice. Loops in Teresa for anything that changes the line.'),
      contact(HERO, 'Teresa', 'Nunn', 'Plant Manager', 'Decides on anything that touches the lines. Line 3 retrofit planned for Q1.'),
      contact(HERO, 'Raj', 'Patel', 'Quality and Lab', 'Approves formulation changes in writing. Wants SDS and CoA before any trial.'),
      contact(HERO, 'Brenda', 'Cole', 'Accounts Payable', 'Net 45. Send invoices to the AP inbox, not to Dale.')]
HC[0]['Title'], HC[1]['Title'], HC[2]['Title'], HC[3]['Title'] = 'Purchasing Manager', 'Plant Manager', 'Quality Manager', 'Accounts Payable Manager'
CONTACT_NOTES = ['Best reached by email; on the floor most mornings.', 'Wants samples before any change.', 'Long relationship with our previous rep.',
                 'Approves anything over $25K.', 'Prefers quarterly in-person reviews.', 'Sensitive to freight costs.', 'New in role this year.']
n_target = 350
for a in accounts:
    if a is HERO: continue
    k = {'xl': 5, 'large': 4, 'mid': 4, 'small': 3}[a['size']]
    roles = ['Purchasing', 'Plant Manager', 'Quality and Lab', 'Accounts Payable', 'Executive'][:k]
    for role in roles:
        if len(contacts) >= n_target: break
        contact(a, R.choice(FIRST), R.choice(LAST), role, R.choice(CONTACT_NOTES) if R.random() < 0.35 else '')
by_acct_contacts = defaultdict(list)
for c in contacts: by_acct_contacts[c['a']['key']].append(c)

# ======================= LEADS =======================
leads = []
LEAD_INTERESTS = {'MFG': ['Wetting and leveling package for a new paint line', 'Defoamer for waterborne coatings', 'Emulsifier for an herbicide formulation',
                          'Corrosion inhibitor for gathering lines', 'Flotation reagents for a copper mine'],
                  'HPP': ['Scale inhibitor for cooling towers', 'Flocculant for wastewater treatment', 'Friction reducer for completions', 'Dispersant for boiler water'],
                  'NetSuite Integration': ['Solid chemistry program for a new service territory', 'Solid biocide tablets', 'Boiler treatment supply']}
sources = ['ZoomInfo'] * 55 + ['LinkedIn'] * 20 + ['Referral'] * 14 + ['Website'] * 11
statuses = ['New'] * 30 + ['Working'] * 40 + ['Qualified'] * 15 + ['Unqualified'] * 15
R.shuffle(sources); R.shuffle(statuses)
leads.append(dict(key=key('lead', 1), FirstName='Carla', LastName='Mendes', Company='Chattahoochee Paint Works', Title='Procurement Director',
                  LeadSource='ZoomInfo', Status='Working', Industry='Manufacturing', AnnualRevenue=85000000, NumberOfEmployees=420,
                  City='Calhoun', StateCode='GA', PostalCode='30701', Street='450 Industrial Park Rd', div='MFG',
                  interest='Wetting and leveling package for a new paint line', owner='rep-3', Phone='(706) 555-0148', Email='cmendes@chattahoocheepaint.example.com'))
sources.pop(); statuses.remove('Working')
while len(leads) < 100:
    div = R.choices(['MFG', 'HPP', 'NetSuite Integration'], [55, 30, 15])[0]
    c = R.choice(CITIES); f, l = R.choice(FIRST), R.choice(LAST)
    comp = make_name('clean' if div == 'NetSuite Integration' else R.choice(['tex', 'tex', 'ind']))
    dom = ''.join(ch for ch in comp.lower() if ch.isalnum())[:18]
    leads.append(dict(key=key('lead', len(leads) + 1), FirstName=f, LastName=l, Company=comp, Title=R.choice(['Purchasing Manager', 'Plant Manager', 'VP of Operations', 'Quality Manager', 'Owner', 'Procurement Director']),
                      LeadSource=sources.pop(), Status=statuses.pop(), Industry='Environmental' if div == 'NetSuite Integration' else R.choice(['Manufacturing', 'Chemicals', 'Energy', 'Agriculture']),
                      AnnualRevenue=R.choice([8, 12, 20, 35, 60, 90, 140, 220]) * 1000000, NumberOfEmployees=R.choice([40, 75, 120, 200, 350, 600, 900]),
                      City=c[0], StateCode=c[1], PostalCode=c[2], Street=f'{R.randint(100, 4800)} {R.choice(c[3])}', div=div,
                      interest=R.choice(LEAD_INTERESTS[div]), owner=R.choice(OWNERS[1:]), Phone=f'({c[4]}) 555-{R.randint(1000, 9999)}',
                      Email=f'{f[0].lower()}{l.lower()}@{dom}.example.com'))

# Duplicate rules in the SDO block a contact or lead whose name or email matches another one, so every person gets a
# unique name. A separate random stream keeps the rest of the data identical between runs.
R2 = random.Random(7)
seen = set()
for person in contacts + leads:
    nm = (person['FirstName'], person['LastName'])
    while nm in seen:
        nm = (R2.choice(FIRST), R2.choice(LAST))
    if nm != (person['FirstName'], person['LastName']):
        person['FirstName'], person['LastName'] = nm
        dom = person['Email'].split('@')[1]
        person['Email'] = f'{nm[0][0].lower()}{nm[1].lower()}@{dom}'
    seen.add(nm)
emails = Counter(x['Email'] for x in contacts + leads)
for person in contacts + leads:
    if emails[person['Email']] > 1:
        u, d = person['Email'].split('@'); emails[person['Email']] -= 1; person['Email'] = f'{u}.{person["key"][-4:]}@{d}'

# ======================= OPPORTUNITIES =======================
opps = []
NP_REQUESTS = ['Low-VOC antimicrobial additive for interior paint', 'APEO-free wetting agent', 'Bio-based defoamer for waterborne coatings',
               'Phosphate-free scale inhibitor', 'Solid biocide for cooling towers', 'Friction reducer for produced water',
               'Flotation collector for copper ore', 'Sulfate-free emulsifier for personal care', 'Ester lubricant for aluminum rolling',
               'Adjuvant for crop protection', 'Corrosion inhibitor for gathering lines', 'High-temperature dispersant for boiler water',
               'Non-yellowing flow additive', 'Low-odor coalescent']
LAB_NOTES = {'In Review': ['Chemistry looks compatible with what we run now. Need the customer\'s current SDS to confirm.',
                           'Reviewing raw material availability for this formulation.', 'Bench trial scheduled; results expected next week.'],
             'Approved': ['Approved. Sample batch run on the pilot line; CoA attached to the sample.', 'Approved with our standard spec; no new raw materials needed.'],
             'Declined': ['Hard no: requires a chemical we cannot bring into the plant.', 'Declined: outside our permitted process chemistry.']}
def opp(a, rt, name, stage, close, amount, vol, owner=None, **kw):
    o = dict(key=key('opp', len(opps) + 1), a=a, rt=rt, Name=f'{a["Name"].split(" ")[0] if a is not HERO else "Ridgeway"} – {name}', StageName=stage,
             close=close, Amount=amount, vol=vol, owner=owner or a['owner'], **kw)
    opps.append(o); return o
# hero deals
HERO_NP = opp(HERO, 'New_Product_RPDemo', 'Low-VOC antimicrobial additive', 'Feasibility Review', 120, 96000, 40000, req='Low-VOC antimicrobial additive for interior paint',
              fstat='In Review', fsub=-6, lab='Chemistry looks compatible with what we run now. Need the customer\'s current SDS to confirm. If approved, a sample batch is possible in about two weeks.')
fs80 = next(c for c in cps if c['a'] is HERO and c['code'] == 'FS-80')
HERO_EP = opp(HERO, 'Existing_Product_RPDemo', 'FS-80 volume win-back', 'Commercial Review', 46, 132000, 80000, cp=fs80)
HERO_EP_OLD = opp(HERO, 'Existing_Product_RPDemo', 'FS-80 annual supply agreement', 'Closed Won', -240, 151000, 90000, cp=fs80)
def short(a): return ' '.join(a['Name'].split(' ')[:2]) if len(a['Name'].split(' ')) > 2 else a['Name'].split(' ')[0]
plan_np = ['Qualified'] * 12 + ['Feasibility Review'] * 11 + ['Sample / Evaluation'] * 8 + ['Commercial Review'] * 8 + ['Closed Won'] * 5 + ['Closed Lost'] * 5
plan_ep = ['Qualified'] * 8 + ['Commercial Review'] * 13 + ['Closed Won'] * 9 + ['Closed Lost'] * 8
fsub_days = [-38, -27, -21, -19, -15, -12, -9, -5, -3, -2, -1]
live = [a for a in accounts if a['special'] not in ('lapsed',) and a is not HERO]
for stage in plan_np:
    a = R.choice(live); vol = R.randint(10, 80) * 1000; amt = round(vol * R.uniform(1.9, 2.8), -3)
    closed = stage.startswith('Closed')
    kw = dict(req=R.choice(NP_REQUESTS))
    if stage == 'Qualified': kw.update(fstat='Not Submitted')
    elif stage == 'Feasibility Review': kw.update(fstat='In Review', fsub=fsub_days.pop(), lab=R.choice(LAB_NOTES['In Review']))
    elif stage == 'Closed Lost' and R.random() < 0.6: kw.update(fstat='Declined', fsub=-R.randint(60, 200), lab=R.choice(LAB_NOTES['Declined']), reason='Feasibility Declined')
    else:
        s = -R.randint(30, 220); kw.update(fstat='Approved', fsub=s, fdec=s + R.randint(5, 25), lab=R.choice(LAB_NOTES['Approved']))
        if stage == 'Closed Lost': kw.update(reason=R.choice(['Price', 'Competitor', 'No Decision']))
    close = -R.randint(15, 300) if closed else R.randint(10, 160)
    opp(a, 'New_Product_RPDemo', kw['req'][:60], stage, close, amt, vol, **kw)
ep_pool = sorted([c for c in cps if c['a'] is not HERO and c['a']['special'] != 'lapsed' and c['prior']], key=lambda c: (c['l12'] - c['prior']) / c['prior'])
for i, stage in enumerate(plan_ep):
    cp = ep_pool[i * 3] if stage != 'Closed Won' else R.choice(ep_pool)
    a = cp['a']; vol = max(10000, round(max(cp['l12'], cp['prior']) * R.uniform(1.0, 1.2), -3))
    price = cp['last_price']; amt = round(vol * price, -3)
    closed = stage.startswith('Closed')
    kw = dict(cp=cp)
    if stage == 'Closed Lost': kw['reason'] = R.choice(['Price', 'Price', 'Competitor', 'No Decision'])
    close = -R.randint(20, 330) if closed else R.randint(7, 120)
    label = R.choice(['volume win-back', 'annual supply agreement', 'price renewal', 'volume increase'])
    opp(a, 'Existing_Product_RPDemo', f'{cp["code"]} {label}', stage, close, amt, vol, **kw)

# ======================= QUOTES =======================
quotes, qlines = [], []
pbe = {c: key('pbe', i + 1) for i, c in enumerate(P)}
def quote(o, status, price, lbs, code, day, extra=None, reason=''):
    q = dict(key=key('quote', len(quotes) + 1), o=o, status=status, day=day, reason=reason,
             Name=f'{o["Name"].split(" – ")[1][:60]}' if ' – ' in o['Name'] else o['Name'])
    quotes.append(q)
    for c, pr, qty in [(code, price, lbs)] + (extra or []):
        qlines.append(dict(key=key('qli', len(qlines) + 1), q=q, code=c, price=round(pr, 2), qty=qty))
    return q
def contact_for(a, role='Purchasing'):
    cs = by_acct_contacts[a['key']]
    return next((c for c in cs if c['role'] == role), cs[0] if cs else None)
# hero: accepted at 1.58 last year, denied at 1.72, current draft at 1.65 with a second line
quote(HERO_EP_OLD, 'Accepted', 1.58, 90000, 'FS-80', -250)
quote(HERO_EP, 'Denied', 1.72, 80000, 'FS-80', -40, reason='Price')
quote(HERO_EP, 'Draft', 1.65, 80000, 'FS-80', -2, extra=[('WA-45', 1.78, 20000)])
for o in opps:
    if o in (HERO_EP, HERO_EP_OLD, HERO_NP): continue
    if o['rt'] == 'Existing_Product_RPDemo':
        code = o['cp']['code']; base = o['cp']['last_price']
    else:
        if o['StageName'] not in ('Commercial Review', 'Closed Won', 'Closed Lost') or o.get('fstat') == 'Declined': continue
        pool = [c for d in o['a']['divs'] for c in P if P[c]['div'] == d and P[c]['qonly']] or [c for d in o['a']['divs'] for c in DIVPRODS[d]]
        code = R.choice(pool); base = P[code]['cost'] + P[code]['target'] + R.uniform(0.05, 0.3)
    if o['StageName'] == 'Qualified': continue
    day0 = min(o['close'], 0) - R.randint(10, 40)
    second = lambda: [(R.choice([c for c in DIVPRODS[P[code]['div']] if c != code]), 0, R.randint(5, 25) * 1000)] if R.random() < 0.45 else None
    if o['StageName'] == 'Closed Won':
        if o['rt'] == 'Existing_Product_RPDemo': quote(o, 'Accepted', base * 0.97, o['vol'], code, day0 - 360, extra=second())
        if R.random() < 0.6: quote(o, 'Denied', base * 1.06, o['vol'], code, day0 - 30, reason='Price')
        quote(o, 'Accepted', base * R.uniform(0.98, 1.02), o['vol'], code, day0, extra=second())
    elif o['StageName'] == 'Closed Lost':
        if o['rt'] == 'Existing_Product_RPDemo' and R.random() < 0.6: quote(o, 'Accepted', base * 0.97, o['vol'], code, day0 - 360, extra=second())
        quote(o, 'Denied', base * R.uniform(1.0, 1.08), o['vol'], code, day0, reason=o.get('reason') if o.get('reason') in ('Price', 'Competitor') else 'No Response')
        if R.random() < 0.4: quote(o, 'Denied', base * 1.1, o['vol'], code, day0 - 35, reason='Price')
    else:  # open, Commercial Review
        if o['rt'] == 'Existing_Product_RPDemo' and R.random() < 0.85: quote(o, 'Accepted', base * 0.98, o['vol'], code, -R.randint(300, 400), extra=second())
        if R.random() < 0.5: quote(o, 'Denied', base * 1.07, o['vol'], code, -R.randint(30, 70), reason='Price')
        quote(o, R.choice(['Draft', 'Draft', 'Presented']), base * R.uniform(0.97, 1.03), o['vol'], code, -R.randint(1, 20), extra=second())
for l in qlines:
    if l['price'] == 0:
        p = P[l['code']]; l['price'] = round((p['price'] or p['cost'] + p['target'] + 0.15) * 0.97, 2)

# Existing Product deals in Commercial Review become Pricing Review (no quote out yet) or Price Negotiation (a quote has been
# presented: the customer has it). The hero win-back is in negotiation.
for o in opps:
    if o['rt'] == 'Existing_Product_RPDemo' and o['StageName'] == 'Commercial Review':
        mine = [q for q in quotes if q['o'] is o]
        latest = max(mine, key=lambda q: q['day'])['status'] if mine else 'Draft'
        o['StageName'] = 'Price Negotiation' if (latest == 'Presented' or o is HERO_EP) else 'Pricing Review'

# ======================= ACTIVITIES AND NOTES =======================
tasks, events, notes = [], [], []
CALLS = [('Call with {c}: reorder timing', 'Confirmed next reorder window and truck consolidation.'),
         ('Call with {c}: pricing question', 'Asked about price on {p}. Following up with a quote.'),
         ('Call with {c}: sample feedback', 'Sample performed well on the pilot run. Wants a second trial.'),
         ('Call with {c}: delivery issue', 'Late tote delivery last week. Logistics confirmed a fix.'),
         ('Call with {c}: forecast for next quarter', 'Expects volume to hold; new line comes online in the spring.')]
EMAILS = [('Email: SDS and CoA for {p}', 'Sent current SDS and CoA.'), ('Email: price letter', 'Sent the annual price letter.'),
          ('Email: sample shipment', 'Confirmed sample shipped with tracking.')]
FOLLOW = ['Send quote for {p}', 'Follow up on sample results', 'Confirm Q1 forecast', 'Schedule plant walk', 'Send updated CoA for {p}',
          'Check in on reorder', 'Review pricing before renewal', 'Call: no orders in 6 months']
def task(a, subject, desc, day, status='Completed', sub='Call', what=None, who=None, owner=None, pri='Normal'):
    tasks.append(dict(key=key('task', len(tasks) + 1), Subject=subject, Status=status, Priority=pri, day=day, sub=sub,
                      what=what or f'Account:{a["key"]}', who=f'Contact:{who["key"]}' if who else '', Description=desc, owner=owner or a['owner']))
for a in accounts:
    cs = by_acct_contacts[a['key']]; mine = [c for c in cps if c['a'] is a]
    n = {'xl': 9, 'large': 8, 'mid': 5, 'small': 3}[a['size']]
    lastday = max(c['last'] for c in mine)
    for _ in range(n):
        c = R.choice(cs) if cs else None; code = R.choice(mine)['code']
        day = -R.randint(3, 360) if a['special'] != 'lapsed' else -R.randint(a['lapse'] - 20, 400)
        if R.random() < 0.7:
            s, d = R.choice(CALLS); task(a, s.format(c=c['FirstName'] if c else 'buyer', p=code), d.format(p=code), day, who=c)
        else:
            s, d = R.choice(EMAILS); task(a, s.format(p=code), d, day, sub='Email', who=c)
# hero activity from the mockups
task(HERO, 'Call with Dale: FS-80 volume', 'Competitor quoting FS-80 near $1.60/lb.', -21, who=HC[0])
task(HERO, 'Email: Q3 price letter', 'Sent the Q3 price letter.', -60, sub='Email', who=HC[0])
task(HERO, 'Send FS-80 win-back quote', 'Price against last paid ($1.58) and target margin.', 0, status='Not Started', sub='Task', what=f'Opportunity:{HERO_EP["key"]}', who=HC[0], pri='High')
# open follow-ups (about 100), some overdue
while sum(1 for t in tasks if t['Status'] != 'Completed') < 100:
    a = R.choice([x for x in accounts if x['special'] != 'netsuite_only'] + NSONLY)
    mine = [c for c in cps if c['a'] is a]; code = R.choice(mine)['code']
    subj = R.choice(FOLLOW).format(p=code) if a['special'] != 'lapsed' else 'Call: no orders in 6 months'
    task(a, subj, '', R.randint(-5, 21), status='Not Started', sub='Task', who=contact_for(a))
# lab feasibility reviews
for o in opps:
    if o['rt'] != 'New_Product_RPDemo' or 'fsub' not in o: continue
    done = o['fstat'] != 'In Review'
    task(o['a'], 'Technical feasibility review', f'Requested product: {o["req"]}.', o['fsub'] + 7 if not done else o.get('fdec', o['fsub'] + 10),
         status='Completed' if done else 'Not Started', sub='Task', what=f'Opportunity:{o["key"]}', owner='lab')
# opportunity activity
OPP_TOUCH = [('Call with {c}: {d}', 'Discussed requirements, volume and timing.', 'Call'),
             ('Email: {d} follow-up', 'Sent the follow-up with next steps.', 'Email'),
             ('Call with {c}: pricing on {d}', 'Walked through pricing per lb and freight.', 'Call')]
for o in opps:
    c = contact_for(o['a'])
    for i in range(R.randint(1, 3)):
        day = (min(o['close'], 0) - R.randint(5, 90))
        subj, desc, sub_ = OPP_TOUCH[i]
        task(o['a'], subj.format(c=c['FirstName'] if c else 'buyer', d=o['Name'].split(' – ')[1]), desc, day,
             what=f'Opportunity:{o["key"]}', who=c, sub=sub_)
# events: visits
VISITS = ['Customer visit', 'Quarterly review', 'Plant walk', 'Sample review', 'Pricing review']
def event(a, subject, day, hour=14, who=None, desc='', what=None):
    events.append(dict(key=key('evt', len(events) + 1), Subject=subject, start=DT(day, hour), end=DT(day, hour + 1),
                       Location=f'{a["BillingStreet"]}, {a["BillingCity"]}, {a["BillingStateCode"]} {a["BillingPostalCode"]}',
                       what=what or f'Account:{a["key"]}', who=f'Contact:{who["key"]}' if who else '', Description=desc, owner=a['owner']))
event(HERO, 'Check-in: site visit', -12, 15, HC[1], 'Walked Line 3 with Teresa. Retrofit Q1.')
event(HERO, 'Quarterly review', (3 - 4) % 7 + 1, 15, HC[0], 'Quarterly review with Dale and Teresa.')
recent = 0
while len(events) < 220:
    a = R.choice([x for x in accounts if x['special'] != 'lapsed'])
    if recent < 22: day = -R.randint(1, 29); recent += 1
    elif len(events) < 190: day = -R.randint(31, 360)
    else: day = R.randint(2, 30)
    event(a, R.choice(VISITS), day, R.choice([13, 14, 15, 16, 18]), contact_for(a, R.choice(['Purchasing', 'Plant Manager'])), 'Visit notes logged after the meeting.')
# lead activity (separate random stream). Past touches are Events so the timeline keeps their real dates.
R5 = random.Random(31)
CARLA = leads[0]
lead_events = [(CARLA, 'Intro call: wetting and leveling package', -3, 15, 'Interested in a sample for the new paint line. Current supplier slow on lead times; wants pricing per lb by end of month.'),
               (CARLA, 'Intro email: MFG coatings additives overview (ZoomInfo sequence)', -9, 9, 'Sent the coatings additives overview and SDS links. Opened twice.')]
lead_tasks = [(CARLA, 'Send TDS and sample request form', 2)]
for l in leads[1:]:
    if l['Status'] in ('Working', 'Qualified') and l['LeadSource'] in ('ZoomInfo', 'LinkedIn'):
        lead_events.append((l, R5.choice(['Intro call', 'Discovery call', 'First meeting']) + f': {l["interest"][:50]}', -R5.randint(5, 40), R5.choice([9, 10, 14, 15]),
                            R5.choice(['Confirmed volume range and current supplier.', 'Wants a sample before any pricing discussion.', 'Asked for SDS and TDS; follow up next week.'])))
        if R5.random() < 0.5: lead_tasks.append((l, R5.choice(['Send samples', 'Follow up on pricing', 'Schedule plant visit']), R5.randint(1, 14)))

# notes
HERO_SUMMARY = ('Customer since 2011. Buys wetting, defoaming and flow additives for three paint lines in Dalton, plus HPP water treatment polymers for the plant cooling towers. '
                'Purchasing runs through Dale; Teresa decides on anything that touches the lines. Quarterly reviews in person. '
                'Price sensitive on FS-80 since a competitor started calling in 2025.')
notes.append(dict(key=key('note', 1), Title='2026 annual review: summary and asks', Body='Reviewed volumes by product. Asks: tighter delivery windows, a lower-VOC finish for Line 3, and a better FS-80 price before renewal.', link=f'Account:{HERO["key"]}'))
notes.append(dict(key=key('note', 2), Title='FS-80 pricing history and competitor notes', Body='We dropped from $1.66 to $1.58 over 2025 to hold the business. Competitor quoting near $1.60. Our $1.72 renewal was denied on price.', link=f'Account:{HERO["key"]}'))
notes.append(dict(key=key('note', 3), Title='Line 3 retrofit: what they will need from us', Body='Retrofit in Q1. Needs the antimicrobial additive approved by the lab, sample batch before production.', link=f'Account:{HERO["key"]}'))
NOTE_T = [('Annual review summary', 'Reviewed volume by product and next year\'s forecast. No major changes expected.'),
          ('Relationship history', 'Long-time customer. Key decisions run through purchasing and the plant manager.'),
          ('Pricing discussion', 'Customer asked for a volume tier. Proposed holding price for six months.'),
          ('Plant walk notes', 'Toured the finishing line. Opportunity to consolidate two suppliers.'),
          ('Competitor activity', 'Heard a competitor is quoting their surfactants. Watch the next reorder.')]
key_accts = sorted([a for a in accounts if a is not HERO], key=lambda a: -sum(c['l12'] for c in cps if c['a'] is a))[:45]
while len(notes) < 150:
    a = R.choice(key_accts); t, b = R.choice(NOTE_T)
    notes.append(dict(key=key('note', len(notes) + 1), Title=t, Body=b, link=f'Account:{a["key"]}'))
HERO['summary'] = HERO_SUMMARY
# Every account gets a relationship summary built from its own data. A separate random stream keeps the rest of the
# data identical to the previous load.
R3 = random.Random(11)
for a in accounts:
    if a is HERO: continue
    if a['size'] in ('xl', 'large', 'mid'): R.choice([0, 1, 2, 3])  # keep the main stream where it was
    mine = sorted([c for c in cps if c['a'] is a], key=lambda c: -c['l12'])
    names = [P[c['code']]['name'].rsplit(' ', 1)[0].lower() for c in mine[:2]]
    divs = sorted({c['div'] for c in mine})
    buys = ' and '.join(names) if names else 'specialty chemistry'
    since = R3.randint(2004, 2023)
    who = R3.choice(['Purchasing runs through the buyer; the plant manager signs off on anything that touches the line.',
                     'The owner still makes the big calls; visits matter more than email.',
                     'Quality approves any formulation change in writing before a trial.',
                     'Decisions are made at the corporate office in Atlanta; the plant team drives day-to-day orders.'])
    note = R3.choice(['Prefers quarterly in-person reviews.', 'Sensitive to lead times; consolidates orders to hit freight minimums.',
                      'Contract pricing reviewed each January.', 'Watch for competitor quotes in Q4.', 'Expanding capacity next year.'])
    if a['special'] == 'lapsed': note = 'Orders stopped this year; reason not yet confirmed. Worth a visit.'
    if a['special'] == 'netsuite_only': note = 'Came over with the acquisition. Has never been offered MFG or HPP products.'
    if a['special'] == 'outlier': note = 'Biggest account by volume, priced aggressively to win it. Margin per lb is the thinnest in the book.'
    span = 'MFG and HPP' if len(divs) > 1 and 'NetSuite Integration' not in divs else ', '.join(d.replace(' Integration', '') for d in divs)
    a['summary'] = f'Customer since {since}. Buys {buys} ({span}). {who} {note}'

# ======================= WRITE FILES =======================
PB_KEY = 'mfg-pricebook-0001'
save('01_Product2.csv', [dict(RPDemo_Key__c=p['key'], Name=p['name'], ProductCode=f'{p["div"][:3].upper()}-{c}', IsActive='true', Division_RPDemo__c=p['div'],
                              Product_Category_RPDemo__c=p['cat'], Unit_of_Measure_RPDemo__c='lb', Cost_per_Lb_RPDemo__c=p['cost'],
                              Target_Margin_per_Lb_RPDemo__c=p['target'], Quote_Only_RPDemo__c='true' if p['qonly'] else 'false', List_Price_per_Lb_RPDemo__c=p['price'] or '') for c, p in P.items()],
     ['RPDemo_Key__c', 'Name', 'ProductCode', 'IsActive', 'Division_RPDemo__c', 'Product_Category_RPDemo__c', 'Unit_of_Measure_RPDemo__c', 'Cost_per_Lb_RPDemo__c', 'Target_Margin_per_Lb_RPDemo__c', 'Quote_Only_RPDemo__c', 'List_Price_per_Lb_RPDemo__c'])
save('02_Pricebook2.csv', [dict(RPDemo_Key__c=PB_KEY, Name='MFG Price Book', IsActive='true', Description='MFG Chemical list prices per lb.')],
     ['RPDemo_Key__c', 'Name', 'IsActive', 'Description'])
lp = lambda p: p['price'] if p['price'] else 0
save('03_PricebookEntry_Standard.csv', [dict(RPDemo_Key__c=f'mfg-pbestd-{i + 1:04d}', **{'Pricebook2Id@Pricebook2': 'STANDARD', 'Product2Id@Product2': p['key']}, UnitPrice=lp(p), IsActive='true')
                                        for i, p in enumerate(P.values())], ['RPDemo_Key__c', 'Pricebook2Id@Pricebook2', 'Product2Id@Product2', 'UnitPrice', 'IsActive'])
save('04_PricebookEntry.csv', [dict(RPDemo_Key__c=pbe[c], **{'Pricebook2Id@Pricebook2': PB_KEY, 'Product2Id@Product2': p['key']}, UnitPrice=lp(p), IsActive='true')
                               for c, p in P.items()], ['RPDemo_Key__c', 'Pricebook2Id@Pricebook2', 'Product2Id@Product2', 'UnitPrice', 'IsActive'])
sysid = {'Chempax': lambda: f'C{R.randint(10000, 99999)}', 'Sage': lambda: f'HPP-{R.randint(1000, 9999)}', 'NetSuite': lambda: f'NS-{R.randint(100000, 999999)}'}
for i, a in enumerate(sorted(accounts, key=lambda a: -sum(c['l12'] for c in cps if c['a'] is a))): a['rank'] = i + 1
arows = []
for a in accounts:
    r = dict(RPDemo_Key__c=a['key'], Name=a['Name'], Industry=a['Industry'], Phone=a['Phone'], Website=f'www.{"".join(ch for ch in a["Name"].lower() if ch.isalnum())[:20]}.example.com',
             BillingStreet=a['BillingStreet'], BillingCity=a['BillingCity'], BillingStateCode=a['BillingStateCode'], BillingPostalCode=a['BillingPostalCode'],
             BillingCountryCode='US', ShippingStreet=a['BillingStreet'], ShippingCity=a['BillingCity'], ShippingStateCode=a['BillingStateCode'],
             ShippingPostalCode=a['BillingPostalCode'], ShippingCountryCode='US', Relationship_Summary_RPDemo__c=a.get('summary', ''),
             Volume_Rank_RPDemo__c=a['rank'], Relationship_Strength_RPDemo__c=a['rel'], Growth_Potential_RPDemo__c=a['growth'], Competitive_Pressure_RPDemo__c=a['pressure'], **{'OwnerId@User': a['owner']})
    erps = {c['erp'] for c in cps if c['a'] is a}
    r['Chempax_Customer_ID_RPDemo__c'] = ('MFG-004812' if a is HERO else sysid['Chempax']()) if 'Chempax' in erps else ''
    r['Sage_Customer_ID_RPDemo__c'] = ('HPP-1177' if a is HERO else sysid['Sage']()) if 'Sage' in erps else ''
    r['NetSuite_Customer_ID_RPDemo__c'] = sysid['NetSuite']() if 'NetSuite' in erps else ''
    arows.append(r)
save('05_Account.csv', arows, list(arows[0].keys()))
save('06_Contact.csv', [dict(RPDemo_Key__c=c['key'], FirstName=c['FirstName'], LastName=c['LastName'], Title=c['Title'], Email=c['Email'], Phone=c['Phone'],
                              MobilePhone=c['MobilePhone'], **{'AccountId@Account': c['a']['key'], 'OwnerId@User': c['a']['owner']}, Customer_Role_RPDemo__c=c['role'],
                              Contact_Notes_RPDemo__c=c['notes']) for c in contacts],
     ['RPDemo_Key__c', 'FirstName', 'LastName', 'Title', 'Email', 'Phone', 'MobilePhone', 'AccountId@Account', 'OwnerId@User', 'Customer_Role_RPDemo__c', 'Contact_Notes_RPDemo__c'])
save('07_Lead.csv', [dict(RPDemo_Key__c=l['key'], FirstName=l['FirstName'], LastName=l['LastName'], Company=l['Company'], Title=l['Title'], Email=l['Email'], Phone=l['Phone'],
                           LeadSource=l['LeadSource'], Status=l['Status'], Industry=l['Industry'], AnnualRevenue=l['AnnualRevenue'], NumberOfEmployees=l['NumberOfEmployees'],
                           Street=l['Street'], City=l['City'], StateCode=l['StateCode'], PostalCode=l['PostalCode'], CountryCode='US',
                           Division_of_Interest_RPDemo__c=l['div'], Product_Interest_RPDemo__c=l['interest'], **{'OwnerId@User': l['owner']}) for l in leads],
     ['RPDemo_Key__c', 'FirstName', 'LastName', 'Company', 'Title', 'Email', 'Phone', 'LeadSource', 'Status', 'Industry', 'AnnualRevenue', 'NumberOfEmployees', 'Street', 'City', 'StateCode', 'PostalCode', 'CountryCode', 'Division_of_Interest_RPDemo__c', 'Product_Interest_RPDemo__c', 'OwnerId@User'])
save('08_Customer_Product.csv', [dict(RPDemo_Key__c=c['key'], Name=f'{short(c["a"]) if c["a"] is not HERO else "Ridgeway"} · {P[c["code"]]["name"]}',
                                       **{'Account_RPDemo__c@Account': c['a']['key'], 'Product_RPDemo__c@Product2': P[c['code']]['key']},
                                       Division_RPDemo__c=c['div'], ERP_Source_RPDemo__c=c['erp'], First_Order_Date_RPDemo__c=D(c['first']), Last_Order_Date_RPDemo__c=D(c['last']),
                                       Last_Price_per_Lb_RPDemo__c=c['last_price'], Target_Margin_per_Lb_RPDemo__c=c['target'], Lbs_Last_12_Months_RPDemo__c=c['l12'],
                                       Lbs_Prior_12_Months_RPDemo__c=c['prior'], Revenue_Last_12_Months_RPDemo__c=c['rev12'], Margin_Last_12_Months_RPDemo__c=c['mar12'],
                                       Product_Notes_RPDemo__c=c['notes']) for c in cps],
     ['RPDemo_Key__c', 'Name', 'Account_RPDemo__c@Account', 'Product_RPDemo__c@Product2', 'Division_RPDemo__c', 'ERP_Source_RPDemo__c', 'First_Order_Date_RPDemo__c', 'Last_Order_Date_RPDemo__c', 'Last_Price_per_Lb_RPDemo__c', 'Target_Margin_per_Lb_RPDemo__c', 'Lbs_Last_12_Months_RPDemo__c', 'Lbs_Prior_12_Months_RPDemo__c', 'Revenue_Last_12_Months_RPDemo__c', 'Margin_Last_12_Months_RPDemo__c', 'Product_Notes_RPDemo__c'])
save('09_Purchase_History.csv', [dict(RPDemo_Key__c=o['key'], Name=o['num'], **{'Customer_Product_RPDemo__c@Customer_Product_RPDemo__c': o['cp']['key'], 'Account_RPDemo__c@Account': o['cp']['a']['key'],
                                       'Product_RPDemo__c@Product2': P[o['cp']['code']]['key']}, ERP_Order_Number_RPDemo__c=o['num'], Order_Date_RPDemo__c=D(o['day']),
                                       Division_RPDemo__c=o['cp']['div'], ERP_Source_RPDemo__c=o['cp']['erp'], Lbs_RPDemo__c=o['lbs'], Price_per_Lb_RPDemo__c=o['price'],
                                       Cost_per_Lb_RPDemo__c=o['cost']) for o in orders],
     ['RPDemo_Key__c', 'Name', 'Customer_Product_RPDemo__c@Customer_Product_RPDemo__c', 'Account_RPDemo__c@Account', 'Product_RPDemo__c@Product2', 'ERP_Order_Number_RPDemo__c', 'Order_Date_RPDemo__c', 'Division_RPDemo__c', 'ERP_Source_RPDemo__c', 'Lbs_RPDemo__c', 'Price_per_Lb_RPDemo__c', 'Cost_per_Lb_RPDemo__c'])
orows = []
for o in opps:
    orows.append({'RPDemo_Key__c': o['key'], 'Name': o['Name'], 'AccountId@Account': o['a']['key'], 'RecordTypeId@RecordType': o['rt'], 'StageName': o['StageName'],
                  'CloseDate': D(o['close']), 'Amount': o['Amount'], 'Pricebook2Id@Pricebook2': PB_KEY, 'OwnerId@User': o['owner'],
                  'Requested_Product_RPDemo__c': o.get('req', ''), 'Estimated_Annual_Volume_Lbs_RPDemo__c': o['vol'],
                  'Feasibility_Status_RPDemo__c': o.get('fstat', ''), 'Feasibility_Submitted_Date_RPDemo__c': D(o['fsub']) if 'fsub' in o else '',
                  'Feasibility_Decision_Date_RPDemo__c': D(o['fdec']) if 'fdec' in o else (D(o['fsub'] + 9) if o.get('fstat') == 'Declined' else ''),
                  'Lab_Review_Notes_RPDemo__c': o.get('lab', ''), 'Customer_Product_RPDemo__c@Customer_Product_RPDemo__c': o['cp']['key'] if 'cp' in o else '',
                  'Outcome_Reason_RPDemo__c': o.get('reason', '') if o['StageName'] == 'Closed Lost' else '', 'LeadSource': R.choice(['Referral', 'Website', 'ZoomInfo', ''])})
save('10_Opportunity.csv', orows, list(orows[0].keys()))
save('11_Quote.csv', [{'RPDemo_Key__c': q['key'], 'Name': q['Name'], 'OpportunityId@Opportunity': q['o']['key'], 'Pricebook2Id@Pricebook2': PB_KEY, 'Status': q['status'],
                       'ExpirationDate': D(q['day'] + 30), 'ContactId@Contact': (contact_for(q['o']['a']) or {}).get('key', ''), 'Decline_Reason_RPDemo__c': q['reason'] if q['status'] == 'Denied' else ''}
                      for q in quotes], ['RPDemo_Key__c', 'Name', 'OpportunityId@Opportunity', 'Pricebook2Id@Pricebook2', 'Status', 'ExpirationDate', 'ContactId@Contact', 'Decline_Reason_RPDemo__c'])
save('12_QuoteLineItem.csv', [{'RPDemo_Key__c': l['key'], 'QuoteId@Quote': l['q']['key'], 'PricebookEntryId@PricebookEntry': pbe[l['code']],
                               'Quantity': l['qty'], 'UnitPrice': l['price']} for l in qlines],
     ['RPDemo_Key__c', 'QuoteId@Quote', 'PricebookEntryId@PricebookEntry', 'Quantity', 'UnitPrice'])
for l, subj, due in lead_tasks:
    tasks.append(dict(key=key('task', len(tasks) + 1), Subject=subj, Status='Not Started', Priority='Normal', day=due, sub='Task', what='', who=f'Lead:{l["key"]}', Description='', owner=l['owner']))
for l, subj, day, hour, desc in lead_events:
    events.append(dict(key=key('evt', len(events) + 1), Subject=subj, start=DT(day, hour), end=DT(day, hour + 1), Location='',
                       what='', who=f'Lead:{l["key"]}', Description=desc, owner=l['owner']))
# Outlook-style emails on the hero deals and Carla's lead (logged emails, as Outlook for Salesforce records them)
DALE, TERESA = HC[0], HC[1]
def outlook(subject, frm, to, body, day, what, who, owner):
    tasks.append(dict(key=key('task', len(tasks) + 1), Subject=f'Email: {subject}', Status='Completed', Priority='Normal', day=day, sub='Email',
                      what=what, who=who, owner=owner,
                      Description=f'Logged from Outlook\nFrom: {frm}\nTo: {to}\nSubject: {subject}\n\n{body}'))
YOU = 'Marc Parsons'
outlook('RE: FS-80 renewal pricing', f'Dale Whitmore <{DALE["Email"]}>', YOU,
        "Marc, $1.72/lb isn't going to work for us. We have another supplier quoting FS-80 near $1.60. Can you sharpen the number before the end of the month? - Dale",
        -6, f'Opportunity:{HERO_EP["key"]}', f'Contact:{DALE["key"]}', 'presenter')
outlook('RE: FS-80 renewal pricing', YOU, f'Dale Whitmore <{DALE["Email"]}>',
        "Dale, understood. I'm putting together a revised price for 80,000 lbs and can bundle WA-45 with it. I'll bring it to our review Thursday. - Marc",
        -5, f'Opportunity:{HERO_EP["key"]}', f'Contact:{DALE["key"]}', 'presenter')
outlook('Line 3 retrofit - low-VOC additive', f'Teresa Nunn <{TERESA["Email"]}>', YOU,
        "We need a low-VOC antimicrobial additive for the interior paint line before the Line 3 retrofit in January. Raj will need the SDS before we can run a trial.",
        -12, f'Opportunity:{HERO_NP["key"]}', f'Contact:{TERESA["key"]}', 'presenter')
outlook('RE: MFG coatings additives overview', f'Carla Mendes <{CARLA["Email"]}>', 'Ely East',
        "Thanks for the overview. We're launching a new architectural paint line in Q1 and need a wetting and leveling package. Can you send TDS and pricing per lb?",
        -7, '', f'Lead:{CARLA["key"]}', CARLA['owner'])
outlook('RE: MFG coatings additives overview', 'Ely East', f'Carla Mendes <{CARLA["Email"]}>',
        "Carla, attached are the TDS for Wetting Agent WA-45 and Flow and Leveling Agent FS-80. Happy to send samples. Who should I work with in your lab?",
        -6, '', f'Lead:{CARLA["key"]}', CARLA['owner'])
# Today on Home: Today's Tasks and Today's Events each show up to five, for the presenter (Marc Parsons).
# Events drop off once they happen, so they start after the demo: 1:30 PM Eastern (UTC-5 in November) onward.
OAK = next(a for a in accounts if a['Name'] == 'Oak Hollow Metalworking Fluids')
GREENWAY = next(a for a in accounts if a['Name'] == 'Greenway Minerals')
GRANITE = next(l for l in leads if l['Company'] == 'Granite Water Services')
def who_of(c): return f'Contact:{c["key"]}' if c else ''
def addr_of(x, pre='Billing'):
    st = 'StateCode' if pre == '' else 'BillingStateCode'
    return f'{x[pre + "Street"]}, {x[pre + "City"]}, {x[st]} {x[pre + "PostalCode"]}'
def today_task(subject, desc, what, who, pri='Normal'):
    tasks.append(dict(key=key('task', len(tasks) + 1), Subject=subject, Status='Not Started', Priority=pri, day=0, sub='Task',
                      what=what, who=who, owner='presenter', Description=desc))
today_task('Call Oak Hollow: orders have stopped', 'Grade D. Find out why orders stopped before planning the next visit.',
           f'Account:{OAK["key"]}', who_of(contact_for(OAK)), 'High')
today_task('Get the low-VOC additive SDS from the lab for Teresa', 'Raj needs the SDS before Ridgeway can run the Line 3 trial.',
           f'Opportunity:{HERO_NP["key"]}', who_of(TERESA))
today_task('Prep for the Greenway Minerals check-in', 'Grade C and slipping. Bring volume by product for the last 12 months.',
           f'Account:{GREENWAY["key"]}', who_of(contact_for(GREENWAY)))
today_task('Research Granite Water Services before the intro visit', f'ZoomInfo prospect, five minutes from Greenway. Interest: {GRANITE["interest"]}',
           '', f'Lead:{GRANITE["key"]}')
def today_event(subject, start, length, location, what, who, desc):
    def z(m): m += 5 * 60; return f'D+0T{m // 60:02d}:{m % 60:02d}:00Z'  # Eastern clock time -> UTC
    h, mi = start
    events.append(dict(key=key('evt', len(events) + 1), Subject=subject, start=z(h * 60 + mi), end=z(h * 60 + mi + length), Location=location,
                       what=what, who=who, Description=desc, owner='presenter'))
today_event('Check-in: Greenway Minerals', (13, 30), 60, addr_of(GREENWAY), f'Account:{GREENWAY["key"]}', who_of(contact_for(GREENWAY)),
            'Volume trend by product and open samples.')
today_event('Intro visit: Granite Water Services', (15, 0), 60, addr_of(GRANITE, ''), '', f'Lead:{GRANITE["key"]}',
            'ZoomInfo prospect, five minutes from Greenway.')
today_event('Call: Dale Whitmore, FS-80 win-back quote', (16, 15), 30, 'Phone', f'Opportunity:{HERO_EP["key"]}', who_of(DALE),
            'Walk Dale through the revised price on 80,000 lbs with WA-45 bundled.')
today_event('Lab sync: Ridgeway low-VOC sample', (17, 0), 30, 'Teams', f'Opportunity:{HERO_NP["key"]}', '',
            'Line 3 retrofit in January. Confirm sample batch timing with the lab.')
today_event('Weekly pipeline review', (17, 30), 30, 'Teams', '', '',
            'Leadership pipeline review from the Sales Management dashboard.')
save('13_Task.csv', [{'RPDemo_Key__c': t['key'], 'Subject': t['Subject'], 'Status': t['Status'], 'Priority': t['Priority'], 'ActivityDate': D(t['day']), 'TaskSubtype': t['sub'],
                      'WhatId@': t['what'], 'WhoId@': t['who'], 'OwnerId@User': t['owner'], 'Description': t['Description']} for t in tasks],
     ['RPDemo_Key__c', 'Subject', 'Status', 'Priority', 'ActivityDate', 'TaskSubtype', 'WhatId@', 'WhoId@', 'OwnerId@User', 'Description'])
save('14_Event.csv', [{'RPDemo_Key__c': e['key'], 'Subject': e['Subject'], 'StartDateTime': e['start'], 'EndDateTime': e['end'], 'Location': e['Location'], 'WhatId@': e['what'],
                       'WhoId@': e['who'], 'OwnerId@User': e['owner'], 'Description': e['Description']} for e in events],
     ['RPDemo_Key__c', 'Subject', 'StartDateTime', 'EndDateTime', 'Location', 'WhatId@', 'WhoId@', 'OwnerId@User', 'Description'])
save('15_Note.csv', [{'RPDemo_Key__c': n['key'], 'Title': n['Title'], 'Body': n['Body'], 'LinkedEntityId@': n['link']} for n in notes],
     ['RPDemo_Key__c', 'Title', 'Body', 'LinkedEntityId@'])

# ======================= RECIPE CHECKS =======================
checks = []
def check(label, ok, detail=''): checks.append((label, ok, detail))
fs = fs80; ch = (fs['l12'] - fs['prior']) / fs['prior']
check('Hero FS-80 down about 30%', -0.36 <= ch <= -0.25, f'{ch:+.0%} ({fs["l12"]:,} vs {fs["prior"]:,} lbs), last order {-fs["last"]} days ago')
check('Hero FS-80 margin below target', fs['mar12'] / fs['l12'] < fs['target'], f'${fs["mar12"] / fs["l12"]:.2f} vs ${fs["target"]:.2f}')
check('Hero: FS-80 is the only product below target margin', [c['code'] for c in cps if c['a'] is HERO and below_target(c)] == ['FS-80'], str([c['code'] for c in cps if c['a'] is HERO and below_target(c)]))
check('Hero buys from MFG and HPP', {c['erp'] for c in cps if c['a'] is HERO} == {'Chempax', 'Sage'})
vol = {a['key']: sum(c['l12'] for c in cps if c['a'] is a) for a in accounts}
mlb = {a['key']: sum(c['mar12'] for c in cps if c['a'] is a) / max(1, vol[a['key']]) for a in accounts}
top = max(vol, key=vol.get); top6 = sorted(accounts, key=lambda a: a['rank'])[:6]
check('Dashboard top 6: Crestline biggest and thinnest margin', CREST in top6 and min(top6, key=lambda a: mlb[a['key']]) is CREST,
      ', '.join(f"{a['Name']} {vol[a['key']] / 1e6:.2f}M ${mlb[a['key']]:.2f}" for a in top6))
check('Crestline is the biggest by volume', top == CREST['key'], f'{vol[CREST["key"]]:,} lbs')
bigs = sorted(vol, key=vol.get, reverse=True)[:10]
check('Crestline has the thinnest margin per lb among the top 10', min(bigs, key=mlb.get) == CREST['key'], f'${mlb[CREST["key"]]:.2f}/lb')
for a in LAPSED:
    last = -max(c['last'] for c in cps if c['a'] is a); check(f'Lapsed: {a["Name"]}', last > 180, f'last order {last} days ago')
for a in NSONLY: check(f'NetSuite only: {a["Name"]}', {c['erp'] for c in cps if c['a'] is a} == {'NetSuite'})
both = sum(1 for a in accounts if {'Chempax', 'Sage'} <= {c['erp'] for c in cps if c['a'] is a})
check('About 30 accounts buy from MFG and HPP', 25 <= both <= 35, str(both))
months = defaultdict(lambda: [0, 0, 0])
for o in orders:
    if -730 <= o['day'] < 0:
        m = o['day'] // 30; months[m][0] += o['lbs']; months[m][1] += o['lbs'] * o['price']; months[m][2] += o['lbs'] * (o['price'] - o['cost'])
ms = sorted(months)
first6 = sum(months[m][2] for m in ms[:6]) / sum(months[m][0] for m in ms[:6]); last6 = sum(months[m][2] for m in ms[-6:]) / sum(months[m][0] for m in ms[-6:])
check('Company margin per lb slides over two years', last6 < first6, f'${first6:.3f} -> ${last6:.3f}')
fr = [o for o in opps if o['StageName'] == 'Feasibility Review']
ages = sorted(-o['fsub'] for o in fr)
check('Feasibility reviews span green, amber and red', ages[0] < 14 and any(14 <= x <= 30 for x in ages) and ages[-1] > 30, str(ages))
g = Counter(a['grade'] for a in accounts)
ep_stages = Counter(o['StageName'] for o in opps if o['rt'] == 'Existing_Product_RPDemo')
check('Existing Product deals use the new stages', ep_stages['Pricing Review'] > 0 and ep_stages['Price Negotiation'] > 0 and ep_stages['Commercial Review'] == 0 and HERO_EP['StageName'] == 'Price Negotiation', dict(ep_stages))
check('Grade spread roughly A 22, B 35, C 28, D 15', all(abs(g[k] - v) <= 12 for k, v in dict(A=22, B=35, C=28, D=15).items()), dict(sorted(g.items())))
check('Hero relationship is Strong', HERO['rel'] == 'Strong', HERO['rel'])
check('Hero grades B', HERO['grade'] == 'B', f'{HERO["grade"]} ({HERO["score"]}): {HERO["rel"]}, growth {HERO["growth"]}, pressure {HERO["pressure"]}')
check('Hero drops to C when Competitive Pressure goes to High', letter(HERO['score'] - 5) == 'C', f'{HERO["score"]} -> {HERO["score"] - 5}')
check('Every contact and lead has a unique name and email', len({(x['FirstName'], x['LastName']) for x in contacts + leads}) == len(contacts) + len(leads) and len({x['Email'] for x in contacts + leads}) == len(contacts) + len(leads))
check('About 23 visits in the last 30 days', 18 <= sum(1 for e in events if e['what'] and e['start'].startswith('D-') and int(e['start'][2:].split('T')[0]) <= 30) <= 28)
check('Carla Mendes has activity', sum(1 for e in events if e['who'] == f'Lead:{CARLA["key"]}') == 2 and any(t['who'] == f'Lead:{CARLA["key"]}' for t in tasks))
today_t = [t['Subject'] for t in tasks if t['owner'] == 'presenter' and t['day'] == 0 and t['Status'] != 'Completed']
check("Today's Tasks: five open tasks due today for the presenter", len(today_t) == 5, '; '.join(today_t))
today_e = sorted((e['start'], e['Subject']) for e in events if e['owner'] == 'presenter' and e['start'].startswith('D+0T'))
check("Today's Events: five events today for the presenter, from 1:30 PM Eastern", len(today_e) == 5 and today_e[0][0] >= 'D+0T18:30:00Z' and today_e[-1][0] < 'D+0T24',
      '; '.join(f'{s[4:9]}Z {n}' for s, n in today_e))
check('Greenway Minerals grades C and Oak Hollow grades D', GREENWAY['grade'] == 'C' and OAK['grade'] == 'D', f"{GREENWAY['grade']}, {OAK['grade']}")
for label, ok, detail in checks: print(f'{"PASS" if ok else "FAIL"}  {label}{"  -  " + str(detail) if detail else ""}')
print('\nFiles:'); [print(f'  {k:34} {v:6,}') for k, v in FILES.items()]; print(f'  {"total":34} {sum(FILES.values()):6,}')
print('Quote statuses:', dict(Counter(q['status'] for q in quotes)))
sys.exit(0 if all(c[1] for c in checks) else 1)

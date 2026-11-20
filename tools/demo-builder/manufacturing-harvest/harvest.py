#!/usr/bin/env python3
"""Harvests the MFG Chemical prospect demo into the generic Manufacturing demo type.

    python3 tools/demo-builder/manufacturing-harvest/harvest.py

Reads archive/mfg-chemical/restorable (as captured from the org) and writes demo-types/manufacturing. It is a rename, not a
rebuild: every page, layout, report and data file is carried over as it is, with the prospect's name, divisions and
chemical-specific ERP swapped for generic ones. Rerun it after a new capture of the prospect folder; README.md,
demo.json and maps-setup.md in the demo type are written by hand and are left alone.

What changes (decided Nov 16, 2026):
  - "MFG Chemical" / MFG_ in API names and labels -> Manufacturing; the app is "RedPoint Manufacturing".
  - Divisions MFG, HPP, NetSuite Integration   -> Industrial, Performance Products, Specialty.
  - ERPs: API names Chempax_/Sage_/NetSuite_   -> ERP1_/ERP2_/ERP3_; visible names Epicor, Sage, NetSuite.
  - The two hand-built visit fields and the check-out field set get the RPDemo ending.
  - Record keys mfg-...                        -> manufacturing-...
The checks at the end fail the run if a prospect name survives or a renamed API name is over 40 characters.
"""
import csv, io, os, re, shutil, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = os.path.join(ROOT, 'archive', 'mfg-chemical', 'restorable')
DEST = os.path.join(ROOT, 'demo-types', 'manufacturing')
HAND_WRITTEN = {'README.md', 'demo.json', 'maps-setup.md'}          # never copied, never overwritten
DROP = [os.path.join('main', 'default', 'lwc', 'mfgCustomerGradeRPDemo')]  # retired component, on no page

W = r'(?<![A-Za-z0-9_])'          # not in the middle of a name

# ---- 1. API names. Longest and most specific first; the generic MFG_ rule comes last. -------------------------
API_NAMES = [
    ('MFG_Chemical_Dashboards_RPDemo', 'Manufacturing_Dashboards_RPDemo'),
    ('MFG_Chemical_Access_RPDemo', 'Manufacturing_Access_RPDemo'),
    ('MFG_Chemical_RPDemo', 'Manufacturing_RPDemo'),
    # list views named after a division or an ERP
    ('MFG_MFG_Division_RPDemo', 'Manufacturing_Industrial_Division_RPDemo'),
    ('MFG_HPP_Division_RPDemo', 'Manufacturing_Perf_Products_RPDemo'),
    ('MFG_NetSuite_Products_RPDemo', 'Manufacturing_Specialty_Division_RPDemo'),
    ('MFG_Buys_MFG_and_HPP_RPDemo', 'Manufacturing_Buys_Two_Divisions_RPDemo'),
    ('MFG_NetSuite_Only_RPDemo', 'Manufacturing_Specialty_Only_RPDemo'),
    ('MFG_Chempax_RPDemo', 'Manufacturing_ERP1_RPDemo'),
    ('MFG_Sage_RPDemo', 'Manufacturing_ERP2_RPDemo'),
    ('MFG_NetSuite_RPDemo', 'Manufacturing_ERP3_RPDemo'),
    # names that would pass 40 characters with the longer prefix
    ('MFG_Sales_Performance_by_Manager_RPDemo', 'Manufacturing_Sales_by_Manager_RPDemo'),
    ('MFG_Customer_Product_Performance_RPDemo', 'Manufacturing_Product_Performance_RPDemo'),
    ('MFG_Customer_Orders_Last_90_Days_RPDemo', 'Manufacturing_Orders_Last_90_Days_RPDemo'),
    ('MFG_Pipeline_by_Account_Manager_RPDemo', 'Manufacturing_Pipeline_by_Manager_RPDemo'),
    ('MFG_Declining_Customer_Products_RPDemo', 'Manufacturing_Declining_Products_RPDemo'),
    ('MFG_Open_Feasibility_Reviews_RPDemo', 'Manufacturing_Open_Feasibility_RPDemo'),
    ('MFG_Customers_by_Last_Order_RPDemo', 'Manufacturing_By_Last_Order_RPDemo'),
    ('MFG_Recent_Customer_Visits_RPDemo', 'Manufacturing_Recent_Visits_RPDemo'),
    ('MFG_Open_Pipeline_by_Stage_RPDemo', 'Manufacturing_Pipeline_by_Stage_RPDemo'),
    ('MFG_Existing_Product_Path_RPDemo', 'Manufacturing_Existing_Path_RPDemo'),
    ('MFG_All_Customer_Products_RPDemo', 'Manufacturing_All_Cust_Products_RPDemo'),
    ('MFG_Quality_Lab_Contacts_RPDemo', 'Manufacturing_Quality_Contacts_RPDemo'),
    ('MFG_Closing_This_Quarter_RPDemo', 'Manufacturing_Closing_Quarter_RPDemo'),
]
API_PATTERNS = [(re.compile(W + re.escape(a) + r'(?![A-Za-z0-9])'), b) for a, b in API_NAMES] + [
    (re.compile(W + r'MFG_'), 'Manufacturing_'),
    (re.compile(r'(?<![A-Za-z0-9])Chempax_'), 'ERP1_'),
    (re.compile(r'(?<![A-Za-z0-9])Sage_'), 'ERP2_'),
    (re.compile(r'(?<![A-Za-z0-9])NetSuite_'), 'ERP3_'),
    (re.compile(r'Visit_Outcome__c'), 'Visit_Outcome_RPDemo__c'),
    (re.compile(r'Competitor_Activity__c'), 'Competitor_Activity_RPDemo__c'),
    (re.compile(r'Visit_Check_Out(?!_RPDemo)'), 'Visit_Check_Out_RPDemo'),
    (re.compile(r'mfgErpCardsRPDemo'), 'manufacturingErpCardsRPDemo'),
    (re.compile(r'MfgErpCardsRPDemo'), 'ManufacturingErpCardsRPDemo'),
    (re.compile(r'Facet-mfg-'), 'Facet-m-'),
]

# ---- 2. Visible text in configuration files. Order matters. ---------------------------------------------------
DIVISIONS_FORMULA_OLD = ('&quot;MFG &quot;', '&quot;HPP &quot;', '&quot;NetSuite&quot;)), &quot; &quot;, &quot;, &quot;)')
TEXT = [
    # list view labels (40 characters at most)
    ('MFG Chemical – MFG Division', 'Manufacturing – Industrial Division'),
    ('MFG Chemical – HPP Division', 'Manufacturing – Performance Products'),
    ('MFG Chemical – NetSuite Integration Only', 'Manufacturing – Specialty Only'),
    ('MFG Chemical – NetSuite Integration', 'Manufacturing – Specialty Division'),
    ('MFG Chemical – Buys from MFG and HPP', 'Manufacturing – Buys from Two Divisions'),
    ('MFG Chemical – Chempax', 'Manufacturing – Epicor'),
    ('MFG Chemical – ', 'Manufacturing – '),
    # descriptions
    ('<description>MFG Chemical demo: customers across Chempax, Sage and NetSuite, pricing and margin per lb, new product feasibility.</description>',
     '<description>Manufacturer selling by the pound: purchases across three ERPs, customer grade, lab feasibility for new products, margin per lb on quotes.</description>'),
    ('MFG Chemical products sold by the lb.', 'Products sold by the lb.'),
    ('MFG Chemical customer accounts.', 'Manufacturing customer accounts.'),
    ('Prospects for MFG Chemical.', 'Manufacturing prospects.'),
    ('Rank among MFG customers by pounds', 'Rank among customers by pounds'),
    ('People at MFG customers.', 'People at customer accounts.'),
    ('MFG customer accounts with grade', 'Customer accounts with grade'),
    ('MFG quotes and outcomes.', 'Quotes and outcomes.'),
    ('MFG lead process.', 'Manufacturing lead process.'),
    # the Divisions formula built "MFG, HPP" by turning spaces into ", ", which breaks on a two-word name:
    # two-word names carry an underscore through that step and get the space back at the end.
    ('SUBSTITUTE(TRIM(IF(ISBLANK(Chempax_Last_Order_RPDemo__c), &quot;&quot;, &quot;MFG &quot;) &amp; IF(ISBLANK(Sage_Last_Order_RPDemo__c), &quot;&quot;, &quot;HPP &quot;) &amp; IF(ISBLANK(NetSuite_Last_Order_RPDemo__c), &quot;&quot;, &quot;NetSuite&quot;)), &quot; &quot;, &quot;, &quot;)',
     'SUBSTITUTE(SUBSTITUTE(TRIM(IF(ISBLANK(Chempax_Last_Order_RPDemo__c), &quot;&quot;, &quot;Industrial &quot;) &amp; IF(ISBLANK(Sage_Last_Order_RPDemo__c), &quot;&quot;, &quot;Performance_Products &quot;) &amp; IF(ISBLANK(NetSuite_Last_Order_RPDemo__c), &quot;&quot;, &quot;Specialty&quot;)), &quot; &quot;, &quot;, &quot;), &quot;_&quot;, &quot; &quot;)'),
    # the ERP cards component
    ("{ api: 'Chempax', label: 'Chempax', division: 'MFG', theme: 'mfg', pitch: 'Not buying from MFG yet. Cross-sell opportunity.' }",
     "{ api: 'ERP1', label: 'Epicor', division: 'Industrial', theme: 'erp1', pitch: 'Not buying from Industrial yet. Cross-sell opportunity.' }"),
    ("{ api: 'Sage', label: 'Sage', division: 'HPP', theme: 'hpp', pitch: 'Not buying from HPP yet. Cross-sell opportunity.' }",
     "{ api: 'ERP2', label: 'Sage', division: 'Performance Products', theme: 'erp2', pitch: 'Not buying from Performance Products yet. Cross-sell opportunity.' }"),
    ("{ api: 'NetSuite', label: 'NetSuite', division: 'NetSuite Integration', theme: 'ns', pitch: 'Not buying from this business yet. Cross-sell opportunity.' }",
     "{ api: 'ERP3', label: 'NetSuite', division: 'Specialty', theme: 'erp3', pitch: 'Not buying from Specialty yet. Cross-sell opportunity.' }"),
    ('.card.mfg', '.card.erp1'), ('.card.hpp', '.card.erp2'), ('.card.ns', '.card.erp3'),
    # picklist values, filters and labels that are exactly a division name
    ('>MFG<', '>Industrial<'), ('>HPP<', '>Performance Products<'), ('>NetSuite Integration<', '>Specialty<'),
    ('MFG Chemical', 'Manufacturing'),
    ('MFG Price Book', 'Manufacturing Price Book'),
    ('<value>mfg-</value>', '<value>manufacturing-</value>'),      # reports that filter on the record key prefix
]
TEXT_PATTERNS = [
    # the "Specialty Only" list view filters the Divisions text, where the third division used to read "NetSuite"
    (re.compile(r'(<field>Divisions_RPDemo__c</field>\s*<operation>equals</operation>\s*<value>)NetSuite(</value>)'), r'\1Specialty\2'),
    (re.compile(r'\bMFG\b(?![_-])'), 'Manufacturing'),
    (re.compile(r'\bHPP\b(?![_-])'), 'Performance Products'),
    (re.compile(r'\bChempax\b'), 'Epicor'),
    (re.compile(r'NetSuite Integration'), 'Specialty'),
]
APP_LABEL = ('<label>Manufacturing</label>', '<label>RedPoint Manufacturing</label>')   # applied to the app file only

# The Quote record type listed every SDO quote status. Other demo types replace the org-wide status list
# (Construction drops Approved and Rejected), and a record type cannot offer a value the org does not have.
# The demo data only uses Draft, Presented, Accepted and Denied, so the two at risk are left off.
QUOTE_STATUS_DROP = ('Approved', 'Rejected')
QUOTE_RECORD_TYPE = 'main/default/objects/Quote/recordTypes/Manufacturing_Quote_RPDemo.recordType-meta.xml'


def trim_quote_statuses(s):
    def fix(m):
        block = m.group(0)
        if '<picklist>Status</picklist>' not in block:
            return block
        for v in QUOTE_STATUS_DROP:
            block, n = re.subn(r'[ \t]*<values>\s*<fullName>' + v + r'</fullName>.*?</values>\n', '', block, flags=re.S)
            if n != 1:
                sys.exit(f'harvest: expected one {v} entry in the Quote record type, found {n}')
        return block
    return re.sub(r'<picklistValues>.*?</picklistValues>', fix, s, flags=re.S)

# ---- 3. Data files. ------------------------------------------------------------------------------------------
EXACT = {'MFG': 'Industrial', 'HPP': 'Performance Products', 'NetSuite Integration': 'Specialty', 'Chempax': 'Epicor'}
DATA_PATTERNS = [
    (re.compile(r'(?<![A-Za-z0-9])mfg-(?=[a-z]+-\d)'), 'manufacturing-'),      # record keys
    (re.compile(r'\bMFG-(?=[A-Z]{2}-\d)'), 'IND-'),                            # product codes
    (re.compile(r'\bHPP-(?=[A-Z]{2}-\d)'), 'PP-'),
    (re.compile(r'\bNET-(?=[A-Z]{2}-\d)'), 'SP-'),
    (re.compile(r'\bMFG-(?=\d)'), 'EP-'),                                      # ERP customer IDs
    (re.compile(r'\bHPP-(?=\d)'), 'PP-'),
    (re.compile(r'\bCPX-SO-'), 'EP-SO-'),                                      # ERP order numbers
    (re.compile(r'MFG Chemical list prices per lb\.'), 'List prices per lb.'),
    (re.compile(r'MFG Price Book'), 'Manufacturing Price Book'),
    (re.compile(r'(?<=: )MFG coatings additives'), 'Coatings additives'),
    (re.compile(r'the MFG coatings line'), 'the coatings line'),
    (re.compile(r'MFG coatings additives'), 'coatings additives'),
    (re.compile(r'\bMFG\b(?![_-])'), 'Industrial'),                             # division named in running text
    (re.compile(r'\bHPP\b(?![_-])'), 'Performance Products'),
    (re.compile(r'\bChempax\b'), 'Epicor'),
    (re.compile(r'NetSuite Integration'), 'Specialty'),
]


def api(s):
    for pat, new in API_PATTERNS:
        s = pat.sub(new, s)
    return s


def config_text(s, rel):
    for old, new in TEXT:                 # text rules first: they match the prospect's original wording
        s = s.replace(old, new)
    for pat, new in TEXT_PATTERNS:
        s = pat.sub(new, s)
    s = api(s)
    if rel.replace(os.sep, '/').startswith('main/default/applications/'):
        s = s.replace(*APP_LABEL)
    return s


def finish(text, dest_rel):
    if dest_rel.replace(os.sep, '/') == QUOTE_RECORD_TYPE:
        return trim_quote_statuses(text)
    return text


def data_cell(v):
    if v in EXACT:
        return EXACT[v]
    v = api(v)
    for pat, new in DATA_PATTERNS:
        v = pat.sub(new, v)
    return v


def data_file(text):
    rows = list(csv.reader(io.StringIO(text, newline='')))
    out = io.StringIO(newline='')
    w = csv.writer(out, quoting=csv.QUOTE_ALL, lineterminator='\n')
    w.writerow([api(h) for h in rows[0]])
    for r in rows[1:]:
        w.writerow([data_cell(c) for c in r])
    return out.getvalue()


def new_path(rel):
    parts = rel.split(os.sep)
    return os.sep.join(api(re.sub(r'\bMFG\b(?![_-])', 'Manufacturing', p)) for p in parts)


def main():
    kept = {}
    for name in HAND_WRITTEN:
        p = os.path.join(DEST, name)
        if os.path.exists(p):
            kept[name] = open(p, 'rb').read()
    if os.path.isdir(DEST):
        shutil.rmtree(DEST)
    count = 0
    for base, dirs, files in os.walk(SRC):
        rel_dir = os.path.relpath(base, SRC)
        if any(rel_dir == d or rel_dir.startswith(d + os.sep) for d in DROP):
            continue
        for f in files:
            rel = os.path.normpath(os.path.join(rel_dir, f))
            if rel in HAND_WRITTEN:
                continue
            raw = open(os.path.join(SRC, rel), 'rb').read()
            try:
                text = raw.decode('utf-8-sig' if rel.endswith('.csv') else 'utf-8').replace('\r\n', '\n')
            except UnicodeDecodeError:
                text = None
            if text is None:
                out = raw
            elif rel.endswith('.csv'):
                out = data_file(text).encode('utf-8')
            elif rel.endswith('load-plan.json'):
                out = data_cell(text.replace('"keyPrefix": "mfg-"', '"keyPrefix": "manufacturing-"')
                                .replace("LIKE 'mfg-", "LIKE 'manufacturing-")).encode('utf-8')
            else:
                out = finish(config_text(text, rel), new_path(rel)).encode('utf-8')
            dest = os.path.join(DEST, new_path(rel))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            open(dest, 'wb').write(out)
            count += 1
    for name, data in kept.items():
        open(os.path.join(DEST, name), 'wb').write(data)
    print(f'Wrote {count} files to demo-types/manufacturing')
    check()


def check():
    problems = []
    banned = re.compile(r'mfg|chempax|\bhpp\b|netsuite integration|\bcpx\b', re.I)
    names = set()
    for base, dirs, files in os.walk(DEST):
        for f in files:
            p = os.path.join(base, f)
            rel = os.path.relpath(p, DEST)
            if rel in HAND_WRITTEN:
                continue
            if banned.search(rel):
                problems.append(f'prospect name in a file name: {rel}')
            try:
                text = open(p, encoding='utf-8').read()
            except UnicodeDecodeError:
                continue
            for m in banned.finditer(text):
                line = text[text.rfind('\n', 0, m.start()) + 1: text.find('\n', m.end())]
                problems.append(f'prospect name left in {rel}: {line.strip()[:110]}')
                break
            names.update(re.findall(r'(?<![A-Za-z0-9_])(Manufacturing_[A-Za-z0-9_]*?RPDemo)(?![A-Za-z0-9])', text))
            if f.endswith('.listView-meta.xml'):
                for lab in re.findall(r'<label>([^<]*)</label>', text):
                    if len(lab) > 40:
                        problems.append(f'list view label over 40 characters ({len(lab)}): {lab}')
    for n in sorted(names):
        if len(n) > 40:
            problems.append(f'API name over 40 characters ({len(n)}): {n}')
    if problems:
        print('HARVEST CHECK FAILED:')
        for x in problems[:40]:
            print('  ' + x)
        sys.exit(1)
    print(f'Checks passed: no prospect names left, {len(names)} renamed API names all within 40 characters.')


if __name__ == '__main__':
    main()

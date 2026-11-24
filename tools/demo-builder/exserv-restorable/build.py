#!/usr/bin/env python3
"""Builds archive/exserv/restorable: ExServ as shown on July 21, 2026, installable into any SDO.

    python3 tools/demo-builder/exserv-restorable/build.py
    bash scripts/install.sh archive/exserv/restorable <org-alias> --validate-only
    bash scripts/install.sh archive/exserv/restorable <org-alias>

It runs the Commercial Services harvest (same archive, same install fixes) into a temporary folder, then puts ExServ's
look back: the ExServ app and dashboard title, ExServ record types (Building, Customer, Property Company, Project,
Contact, Lead, Work Order), the Moving work type and work plan, ExServ list views, and its own API names (ending in
ExServ) and record keys (exs-), so it can sit in the same SDO as Commercial Services without either one changing the
other. README.md and demo.json in the restorable folder are written by hand and left alone.
"""
import os, re, shutil, subprocess, sys, tempfile, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DEST = os.path.join(ROOT, 'archive', 'exserv', 'restorable')
HAND_WRITTEN = {'README.md', 'demo.json'}
TMP = tempfile.mkdtemp(prefix='exserv-restorable-')

r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'demo-builder', 'commercial-services-harvest', 'harvest.py')],
                   env=dict(os.environ, HARVEST_DEST=TMP), capture_output=True, text=True)
if r.returncode: print(r.stdout, r.stderr); sys.exit('harvest failed')

# Ordered: specific names first, then the general patterns.
LITERAL = [
    ('Commercial Quote', 'ExServ Quote'),
    # the demo type's generic listing service is CoStar in ExServ's demo (harvest GENERIC, reversed)
    ('Property_Listing_Id_RPDemo__c', 'CoStar_Property_Id_RPDemo__c'), ('Property_Listing_Id_cField', 'CoStar_Property_Id_cField'),
    ('Property Listing Id', 'CoStar Property Id'), ('Commercial_Listing_Leads_RPDemo', 'Commercial_CoStar_Leads_RPDemo'),
    ('Listing Service Leads By Status', 'CoStar Leads By Status'), ('Listing Service', 'CoStar'),
    ('Is_Commercial_Project', 'Is_ExServ_Project'), ('<name>Commercial_Project</name>', '<name>ExServ_Project_Rule</name>'),
    ('Commercial Services Access (RPDemo)', 'ExServ Archive Access'), ('Commercial_Access_RPDemo', 'ExServ_Archive_Access'),
    ('<description>Commercial Services demo:', '<description>ExServ demo:'),
    ('RedPoint Commercial Services', 'ExServ'), ('Commercial Services Home', 'ExServ Home'),
    ('Commercial Services Utility Bar', 'ExServ Utility Bar'), ('Commercial Services Dashboards', 'ExServ Dashboards'),
    ('Commercial Services RPDemo', 'ExServ Projects'), ('Commercial Project &amp; Pipeline Hub', 'ExServ Project &amp; Pipeline Hub'),
    ('RedPoint Commercial Services demo', 'ExServ demo as shown'),
    ('Commercial Services demo', 'ExServ demo as shown'), ('Commercial Services', 'ExServ'),
    ('Commercial Move Work Plan', 'Moving Work Plan'), ('Commercial Move', 'Moving'),
    ('DFW Crew Hours', 'ExServ Crew Hours'), ('Dallas–Fort Worth', 'ExServ Dallas–Fort Worth'),
    ('Commercial – ', 'ExServ – '), ('Commercial: ', 'ExServ: '),
    ('Commercial Tenant', 'ExServ Customer'), ('Property Company', 'ExServ Property Company'),
    ('Commercial Building', 'ExServ Building'), ('Commercial Contact', 'ExServ Contact'), ('Commercial Lead', 'ExServ Lead'),
    ('Commercial Project', 'ExServ Project'), ('Commercial Work Order', 'ExServ Work Order'),
    ('Commercial Service Appointment', 'ExServ Service Appointment'), (' (RPDemo)', ''),
]
REGEX = [
    (r'(?<![A-Za-z0-9])Commercial_([A-Za-z0-9_]+?)_RPDemo(?![A-Za-z0-9])', r'ExServ_\1'),
    (r'(?<![A-Za-z0-9])CS_([A-Za-z_]+)', r'ExServ_\1'),
    (r'([A-Za-z0-9])_RPDemo__c', r'\1_ExServ__c'), (r'([A-Za-z0-9])_RPDemo(?![A-Za-z0-9])', r'\1_ExServ'),
    (r'(?<![A-Za-z])cs-', 'exs-'),
]
RT_LABELS = {'ExServ_Building': 'ExServ Building', 'ExServ_Tenant': 'ExServ Customer', 'ExServ_Company': 'ExServ Property Company'}
def convert(t):
    for a, b in LITERAL: t = t.replace(a, b)
    for a, b in REGEX: t = re.sub(a, b, t)
    return t

if os.path.isdir(DEST):
    for n in os.listdir(DEST):
        if n in HAND_WRITTEN: continue
        p = os.path.join(DEST, n); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
for root, _, files in os.walk(TMP):
    for f in files:
        if f in {'README.md', 'demo.json', 'maps-setup.md', 'demo-script.md'}: continue
        rel = os.path.relpath(os.path.join(root, f), TMP)
        out = os.path.join(DEST, convert(rel))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        t = convert(open(os.path.join(root, f), encoding='utf-8').read())
        rt = re.search(r'recordTypes/(ExServ_\w+)\.recordType', out.replace(os.sep, '/'))
        if rt and rt.group(1) in RT_LABELS:
            t = re.sub(r'<label>[^<]*</label>', '<label>%s</label>' % RT_LABELS[rt.group(1)], t, count=1)
        open(out, 'w', encoding='utf-8', newline='\n').write(t)
shutil.rmtree(TMP)

problems = []
for root, _, files in os.walk(DEST):
    for f in files:
        if f in HAND_WRITTEN: continue
        t = open(os.path.join(root, f), encoding='utf-8').read() + f
        for bad in ('RPDemo__c', '_RPDemo', 'Commercial_', 'CS_', "'cs-", '"cs-', 'RedPoint'):
            if bad in t.replace('RPDemo_Key__c', ''): problems.append('%s still has %s' % (os.path.relpath(os.path.join(root, f), DEST), bad)); break
        if f.endswith('.xml'):
            import xml.dom.minidom
            try: xml.dom.minidom.parse(os.path.join(root, f))
            except Exception as e: problems.append('%s: %s' % (f, e))
for f in glob.glob(os.path.join(DEST, 'manifest', 'package.xml')):
    for m in re.findall(r'<members>([^<]*)</members>', open(f).read()):
        n = m.split('/')[-1].split('.')[-1]
        if len(n) > 40 and not m.startswith(('Account-', 'Contact-', 'Lead-', 'Opportunity-', 'WorkOrder-')): problems.append('over 40: ' + m)
chk = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'check-list-views.js'), DEST], capture_output=True, text=True)
print(chk.stdout.strip())
if chk.returncode: problems.append('list views')
print('Built archive/exserv/restorable: %d files' % sum(len(f) for _, _, f in os.walk(DEST)))
if problems: print('PROBLEMS:'); [print('  - ' + p) for p in problems[:40]]; sys.exit(1)

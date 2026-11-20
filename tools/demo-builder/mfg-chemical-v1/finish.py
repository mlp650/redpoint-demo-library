from lib import *
import objects, ui2, pages, analytics, json
from lib import MANIFEST
import shutil, os as _os
for comp in sorted(_os.listdir('/home/claude/gen/lwc')):
    shutil.copytree(f'/home/claude/gen/lwc/{comp}', f'{OUT}/archive/mfg-chemical/restorable/main/default/lwc/{comp}')
    MANIFEST.setdefault('LightningComponentBundle', set()).add(comp)
t = ''.join(f'    <types>\n' + ''.join(f'        <members>{esc(m)}</members>\n' for m in sorted(MANIFEST[k])) + f'        <name>{k}</name>\n    </types>\n' for k in sorted(MANIFEST))
write('archive/mfg-chemical/restorable/manifest/package.xml', f'{HDR}<Package {NS}>\n{t}    <version>68.0</version>\n</Package>\n')
write('archive/mfg-chemical/restorable/demo.json', json.dumps({
    "name": "MFG Chemical demo",
    "buildOrg": "mfg-sdo",
    "permissionSets": ["MFG_Chemical_Access_RPDemo"],
    "postInstall": [
        "Lead field mapping: Setup > Object Manager > Lead > Fields & Relationships > Map Lead Fields: Product Interest -> Requested Product.",
        "Maps: follow archive/mfg-chemical/restorable/maps-setup.md (written during curation)."
    ]}, indent=2) + '\n')
proj = json.load(open('/home/claude/repo/sfdx-project.json', encoding='utf-8-sig'))
if not any(d['path'] == 'archive/mfg-chemical/restorable' for d in proj['packageDirectories']):
    proj['packageDirectories'].append({"path": "archive/mfg-chemical/restorable"})
write('sfdx-project.json', json.dumps(proj, indent=2) + '\n')
write('archive/mfg-chemical/restorable/README.md', '''# MFG Chemical (prospect demo)

Built for MFG Chemical, a specialty chemical manufacturer selling across three ERPs (Chempax for MFG, Sage for HPP,
NetSuite for a third business). Prospect demos keep the prospect's name and language; the reusable Manufacturing demo
type is harvested from this one after the demo.

## The story

1. **Preparing for a customer visit:** one account, purchases from every ERP side by side, products with price and
   margin per lb, last order, contacts and notes.
2. **Keeping the relationship:** everything a long-tenured rep knows has a place: relationship summary, contact
   notes, product notes, meeting notes, activity.
3. **A new chemical:** a New Product opportunity goes through lab feasibility before it is quoted.
4. **Profitable quoting:** Existing Product opportunities and quote lines show margin per lb against target.
5. **Performance:** Customer and Product Performance, and Sales Management dashboards.

## Install

```bash
bash scripts/install.sh archive/mfg-chemical/restorable <org-alias>
```

## What the org needs

An SDO with Salesforce Maps. Lead field mapping and Maps layers are set up by hand (see demo.json postInstall).
''')
print(sum(len(v) for v in MANIFEST.values()), 'components;', ', '.join(f'{k} {len(v)}' for k, v in sorted(MANIFEST.items())))

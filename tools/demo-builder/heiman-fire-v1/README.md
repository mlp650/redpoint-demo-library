# Heiman Fire generator (v1)

Generates `archive/heiman-fire/restorable`. Run from the repo root:

```bash
python3 tools/demo-builder/heiman-fire-v1/build.py   # metadata + manifest/package.xml
python3 tools/demo-builder/heiman-fire-v1/data.py    # data CSVs + data/load-plan.json (fails if a status doesn't match the orders)
node scripts/check-list-views.js archive/heiman-fire/restorable
node scripts/load.js archive/heiman-fire/restorable any-alias --check
```

`build.py` forks the Fuel Distribution builder (`fuel-distribution-v1/build.py`), whose output deployed cleanly.
Fix the scripts, not the output, until the demo is curated in an org. After that, `scripts/capture.sh` owns the
files and the scripts are only a record of how they started. The data is committed as CSVs, so installing needs no
Python.

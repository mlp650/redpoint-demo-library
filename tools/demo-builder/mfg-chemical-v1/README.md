# MFG Chemical generator (v1)

Python that generated the MFG Chemical prospect demo. Written in a Claude chat workspace, so output paths at the top of
`lib.py` and `gen_data.py` point there. Kept as the starting point for the shared demo-builder skill.

| File | Builds |
|---|---|
| `lib.py`, `objects.py`, `ui.py`, `ui2.py`, `pages.py`, `analytics.py`, `finish.py` | The metadata: fields, record types, layouts, pages, app, list views, reports, dashboards, manifest |
| `gen_data.py` | The dummy data: a recipe (hero, outlier, lapsed accounts, grade tiers, two years of orders), the CSV files, and self-checks that fail the run if the data doesn't tell the story |

The data is generated in Claude's workspace and committed as CSV files, so nobody installing the demo needs Python.

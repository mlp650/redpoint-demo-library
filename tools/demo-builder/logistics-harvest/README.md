# Logistics harvest

`harvest.py` turns the restorable Max Trans archive (`archive/max-trans/restorable/package` and
`archive/max-trans/data`) into the generic Logistics demo type (`demo-types/logistics`). It needs Python 3 and
nothing else.

```bash
python3 tools/demo-builder/logistics-harvest/harvest.py
```

The rules and the decisions behind them are at the top of the script. It rewrites `main/`, `manifest/` and `data/`
and leaves `README.md`, `demo.json`, `demo-script.md` and `prereq/` alone. It stops, saying what it expected, if
the archive no longer matches a rule, and it ends with its own checks: no source name left, no API name over 40
characters, every file well-formed, every field named by a page, layout, report or permission defined.

Unlike the Manufacturing harvest, the source here is an archive in Metadata API layout with no RPDemo naming, so
the script also splits each object file into one file per field, record type and list view, and adds the ending.

Run it again only before the demo type has been curated in its own org: it rebuilds the folder from the archive.

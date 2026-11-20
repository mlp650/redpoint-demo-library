# Manufacturing harvest

`harvest.py` turns the captured MFG Chemical prospect demo (`archive/mfg-chemical/restorable`) into the generic Manufacturing
demo type (`demo-types/manufacturing`). It needs Python 3 and nothing else.

```bash
python3 tools/demo-builder/manufacturing-harvest/harvest.py
```

The rename rules and the decisions behind them are at the top of the script. It ends with its own checks and stops
if a prospect name is left anywhere or a renamed API name is over 40 characters. It never touches the demo type's
`README.md`, `demo.json` or `maps-setup.md`.

Run it again only to pick up a new capture of the prospect folder, and only before the demo type has been curated
in its own org: it rebuilds the folder from the prospect's files.

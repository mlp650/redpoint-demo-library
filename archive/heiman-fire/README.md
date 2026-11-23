# Heiman Fire (archive)

A Salesforce Maps demo for Heiman Fire Equipment, a Sioux Falls fire equipment distributor and existing RedPoint client
(Nov 2026). Heiman is deciding whether Salesforce is worth keeping now that a sales support coordinator does the quoting.
Dalton asked for a short Maps segment to show how reps could use Salesforce without doing order entry. The segment is
meant to show: the day's route, what each station has bought, who we know and who we haven't met, a station we've never
sold to, check-out notes handed to sales support, and visit reporting for Nicholas, the sales manager.

Sources: the Heiman Fire RedPoint Weekly Sync (Nov 19, Ben's conversation with Dalton from 18:00) and the Kilcor /
MedPharm / Sales Touchbase call (Nov 20, Heiman from 18:50).

Like MFG Chemical, this demo was built from a recipe, so `restorable/` is the demo itself. There is no separate as-built
capture. Once it has been curated in an org, capture it into `restorable/` with `scripts/capture.sh`.

| Folder | What it is |
|---|---|
| `restorable/` | The whole demo: `bash scripts/install.sh archive/heiman-fire/restorable <org>`, then `restorable/maps-setup.md` |
| `tools/demo-builder/heiman-fire-v1/` | The generator scripts (`build.py` for the metadata, `data.py` for the data) |

Left out on purpose: quoting and orders entered by reps (Dalton: stay away from order entry), CPQ, territory planning,
the Sage integration. A quote request is a check-out field that the coordinator picks up from a report.

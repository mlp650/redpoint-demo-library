# Manufacturing demo type

**The story:** a manufacturer that sells by the pound (chemicals, coatings, resins) and has grown by acquisition, so
its customers are spread across three ERPs. Reps can't see what a customer buys, the relationship history lives in
one person's head, and leadership reviews the pipeline from a spreadsheet. Here one account shows purchases from
every ERP side by side, each customer carries a grade, new products go through the lab before they're quoted, and
every quote line shows margin per lb against target.

**Inspired by:** MFG Chemical (specialty chemical manufacturer, Salesforce co-sell, Nov 2026). The demo as it was
shown lives in `archive/mfg-chemical/restorable`. This is the generic, client-free version, harvested from it by
`tools/demo-builder/manufacturing-harvest/harvest.py`.

## Install

```bash
sf org login web --alias <org-alias>                                    # once per org
bash scripts/install.sh demo-types/manufacturing <org-alias> --validate-only   # dry run, changes nothing
bash scripts/install.sh demo-types/manufacturing <org-alias>            # deploy, permissions, data
```

Then, once per org: map the Lead field **Product Interest** to the Opportunity field **Requested Product**
(Setup > Object Manager > Lead > Fields & Relationships > Map Lead Fields). Open the App Launcher and search
"Manufacturing" to find it. Maps is optional: see `maps-setup.md`.

## What the org needs

- A Salesforce SDO with Quotes enabled and Salesforce Maps installed (the app has a Maps tab). A fresh SDO is cleanest.
- Salesforce CLI and Node.js on the computer running the install (see `docs/process.md`).

## What's included

| Area | Components |
|---|---|
| Purchase history | Customer Product and Purchase History objects: one line per product per order, 24 months deep |
| Account | Manufacturing Customer record type; purchases per ERP (Epicor, Sage, NetSuite) as cards and roll-ups; customer grade and score; rep assessment (relationship strength, growth potential, competitive pressure) |
| Opportunity | New Product (Qualified, Feasibility Review, Sample / Evaluation, Commercial Review) and Existing Product (Qualified, Pricing Review, Price Negotiation), each with its own sales process and Path; lab feasibility fields |
| Quote and product | Margin per lb against target on quote lines, decline reason, a price list with published prices and "quote only" products |
| Lead | Manufacturing Lead record type and process; ZoomInfo and LinkedIn sources; Division of Interest and Product Interest |
| Home and reporting | Home page, 18 reports, 2 dashboards (Customer and Product Performance, Sales Management), 36 list views that all start with "Manufacturing –" |
| Visits | Visit Outcome and Competitor Activity on Activity, and the Visit Check-Out field set on Task, for the Maps check-out form |
| Access | Manufacturing Access permission set; Manufacturing record types default for System Administrators |
| Demo data | 100 accounts, 350 contacts, 100 leads, 24 products, 371 customer products, 6,543 purchase history lines, 90 opportunities, 94 quotes, 115 quote lines, 785 tasks, 263 events. Dates are relative to load day |

**Divisions:** Industrial (Epicor), Performance Products (Sage), Specialty (NetSuite).

**Heroes:** Ridgeway Coatings (the FS-80 win-back, in Price Negotiation), Oak Hollow Metalworking Fluids (grade D,
gone quiet), Greenway Minerals (grade C), and the lead Granite Water Services (from ZoomInfo).

## Known limits

- Not yet installed in a fresh SDO. The dry run passes against `build-sdo` (which holds Construction and Fuel
  Distribution), and the data passes the loader's offline check.
- Sold by the pound. About 60 fields are per-lb; a unit-based manufacturer would be a separate demo type.
- The ERP names are labels and picklist values (the API names are ERP1, ERP2, ERP3), so relabeling for a prospect is
  a find-and-replace on labels, not a rebuild.
- It can't share an org with the MFG Chemical archive: it is built from that demo, so the two use the same objects, fields and record types, and together they pass Salesforce's limit of 25 roll-up fields on Account. The installer stops if the other is already in the org
- It can share an SDO with other demo types: the installer adds its stages and lead sources to the org's lists
  instead of replacing them. One thing does change for the whole org: the Manufacturing record types become the
  default for System Administrators.
- Manufacturing quotes offer six statuses: Draft, Needs Review, In Review, Presented, Accepted, Denied. Approved and
  Rejected are left off because other demo types remove them from the org's status list.
- Not included: Maps layers and settings (manual, `maps-setup.md`), account notes (the data file exists but is not
  loaded), a written demo walkthrough.

## Maintaining the demo type

- To change it, curate in its SDO, then `bash scripts/capture.sh demo-types/manufacturing` and commit.
- Anything new you create must be added to `manifest/package.xml` before it can be captured.
- Do not rerun the harvest after curating here: it rebuilds this folder from `archive/mfg-chemical/restorable` and would
  overwrite the curation (README.md, demo.json and maps-setup.md are the only files it leaves alone).
- Reset demo data: `node scripts/load.js demo-types/manufacturing <org-alias> --reset`, then load again.

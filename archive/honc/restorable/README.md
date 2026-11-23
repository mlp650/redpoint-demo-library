# Honc: restorable version

The as-built archive (`archive/honc/force-app`, `archive/honc/data`) is the untouched record. This folder is a copy
that installs into any SDO and looks the way the demo did on July 9, 2026. It is built by a script, so don't edit it by
hand: change `tools/demo-builder/honc-restorable/build.py` and run it again.

    python3 tools/demo-builder/honc-restorable/build.py                       # rebuild this folder
    bash scripts/install.sh archive/honc/restorable <org-alias> --validate-only   # dry run, changes nothing
    bash scripts/install.sh archive/honc/restorable <org-alias>                   # install + load the data

Then: App Launcher > **Honc Sales**.

## What it restores

- **The Honc Sales app** (Home, Maps, Leads, Accounts, Contacts, Opportunities, Reports, Dashboards) with the Honc
  red header. Home opens the **Honc Opportunties and Projects** dashboard, the copy from the reel.
- **All six dashboard components and the eight reports** behind them.
- **Record types, layouts, headers and paths** for Honc accounts, contacts, leads, opportunities (sales and service
  check-in) and projects, plus the Honc Demo sales process.
- **The Project object** with its record page, list view and path.
- **List views for every object loaded**, each filtered to Honc's records: Honc – All Accounts, All Contacts,
  All Leads, All Opportunities, Quoted (Proposal Sent), Active Builds, Service Check-Ins, All Projects, All Quotes,
  All Products.
- **The Maps check-out form** (Task field set): dock dimensions, sq ft, water depth, access type, lift capacity,
  power notes, estimating notes.
- **The data**: 111 accounts, 111 contacts, 110 leads, 136 opportunities (111 sales, 25 service check-ins),
  10 projects, the Honc price book and products, 5 quotes with 27 lines, and 11 tasks.
- **Dates shifted so the load day plays July 9, 2026.** Every date moves by the same number of days. Bennet's
  timeline shows "Today" and "Yesterday" as in the reel, and Days Since Proposal Sent reads as it did that day.

## Changed to make it install

| As built | Here | Why |
|---|---|---|
| App labelled "Sales" | "Honc Sales" | Every SDO already has a Sales app |
| Honc logo in the header | Header colour only | The logo file isn't in the capture yet |
| McLeod Orders tab in the app | Removed | Max Trans added it in October |
| Home page showed an SDO dashboard (as captured) | Shows the Honc dashboard | The reel shows the Honc dashboard on Home |
| Account header showed Estimated Annual Revenue and Last Load Date | Name, Phone, Billing Address | Max Trans swapped its fields in on Oct 13; July's version isn't recorded |
| Fields from earlier demos on the layouts (Bid Due Date, Loss Reason, Bid/No Bid, Pursuit Lead Source, External ID, Notes, Equipment Types, Territory) and Max Trans's Lane Compatibility on leads | Removed | Not part of Honc; a fresh SDO doesn't have them |
| Project Roles, territory and Swarm related lists | Removed | Same |
| Gender, pronoun, marital status and buyer attribute values on the contact and lead record types | Left to the org | Those picklists depend on org features; a SDO without them rejects the record type |
| No tab for Project | A Project tab (App Launcher > Projects), not on the app's bar | So Honc – All Projects can be opened; the bar stays as shown |
| Opportunity.Project__c lookup | Added | Made before Honc, so not captured; 10 Honc opportunities use it |
| Honc Opportunity record type assigned to another layout | Honc Layout | The reel shows the Honc layout on Bennet |
| Opportunity page: the org's shared Opportunity_Record_Page (Max Trans rebuilt it in October; not captured) | Honc Opportunity Record Page, rebuilt from the recording (21:04 – 23:37): header Amount, Close Date, Opportunity Owner; path; Opportunity Summary and Opportunity Information sections; Related; Activity with Files | An SDO's own opportunity page looks nothing like the demo |
| SheetRocks "estimator" action and the Create Quote / Create Quote from File buttons on the opportunity layout, Quote header with Account for Quote, Price Book Entry layout | Left out | Added after the demo (Aug), and need packages or org settings |
| Lead "Sales Lead" process | Left out | The SDO's own; the org keeps its version |
| Opportunity stages and lead sources | Added to the org's lists, never replacing them | Same rule as every demo type |
| Dashboard folder shared to the old org's user, dashboard running user | Share removed; running user set to the installer | Org-specific |
| One opportunity at "Estimating" (Palmer) | "On-Site Complete" | Stage added after the demo, not in the Honc Demo process |
| Ten leads with no company (homeowners) | "First Last Residence" | Lead needs a company in orgs without Person Accounts |
| Three products on Bennet Dock Quote and Dock Estimate B (Dock Spec, Permitting, Steel Cable Hand Rail) | Rebuilt from the quote lines | Made before the HONC- product codes, so the export missed them |

**Org-wide changes:** the SDO's Maps check-out form (`SDO_MAPS_SF_Maps_Checkout_Example`) gets Honc's dock fields,
and Opportunity Stage and Lead Source gain Honc's values. Nothing else outside Honc's own components changes, so it can
go into an org that holds other demos.

## Not restored yet

- **Files on the opportunities:** Bennet's Dock, Lift, Installation photos and the Honc Proposal PDF; Johnson's
  sketches and estimates. The export didn't include files.
- **The Honc logo** (a content asset).
- **Maps saved layers.** They were never saved in demo-org. Build them by hand (below).
- **Converted leads, created dates:** records are created on the load day.

## Maps layers (by hand, about 5 minutes)

Maps tab > Layers > New > Markers, base object **Opportunity**. Save each in a folder called Honc.

| Layer | Filter | Marker |
|---|---|---|
| Projects Underway | Record Type = Honc Opportunity, Project Status = Active | Pink square |
| Opportunities — Working | Record Type = Honc Opportunity or Honc Service Check-In, Stage not Closed Won/Closed Lost/Proposal/Quote | Blue |
| Opportunities — Quoted | Stage = Proposal/Quote | Colour by Days Since Proposal Sent: 0–30 green, 30–60 yellow, 60+ red |

The reel showed 8, 120 and 77 records on these layers. The filters above are read from the layer names and the
reel; adjust them if the counts look wrong.

## Fidelity check

Compare against `archive/honc/screens/`: Home dashboard (01, 02), Maps layers (03, 04), the Bennet opportunity (10).

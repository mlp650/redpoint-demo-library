# Honc Docks & Lifts (archive)

Marine construction, Southwest Florida. Demo shown July 9, 2026 (Google Meet, recorded). Built in demo-org,
July 7–9, with a quoting proof of concept added July 31 – Aug 12 (SheetRocks, Parse Connect, quote fields).

| Folder | Holds |
|---|---|
| `force-app/` | Configuration as built, retrieved from demo-org on Nov 17, 2026 with `honc-archive.xml`. Never edited |
| `force-app/dashboards/HoncAsShown/` | The dashboard from the reel, retrieved separately (`capture-extras.sh`); `SOURCE.txt` says where it was |
| `data/` | The data export (`export.sh` and its queries) |
| `screens/` | Frames from the demo reel: the only record of how the pages looked in July |
| `restorable/` | A copy that installs into any SDO; see its README |

## What was captured

The Sales_Honc app, the Home page and utility bar, the Project object and its record page, record types for
Account, Contact, Lead, Opportunity (Honc Opportunity, Honc Service Check-In) and Project, the Honc layouts, headers
and paths, the Honc Demo sales process, 26 Opportunity/Contact/Activity fields, the two quote fields and the price
book entry match key from the proof of concept, the Maps check-out field set, eight reports, the dashboard, and the
Opportunity Stage and Lead Source lists.

Data: 111 accounts, 111 contacts, 110 leads, 136 opportunities (111 sales, 25 service check-ins), 10 projects,
9 HONC- products and the Honc price book, 5 quotes with 27 lines, 11 tasks, 1 Maps route, 2 Parse Connect templates
and 9 SheetRocks workbooks.

## What changed after the demo (demo-org is shared)

Max Trans was built in the same org in October and changed things Honc used:

- Opportunity relabelled "Request for Proposal" org-wide.
- The default Account and Lead record pages converted for Max Trans; the Sales Home page shows the Max Trans dashboard.
- Honc's own account header (`Honc_Demo_Account_Compact`, Oct 13), lead layout (Oct 8) and quote header (Oct 13)
  edited, and the McLeod Orders tab added to the Honc app.

The archive holds these as they are now. `restorable/` puts back what the reel shows.

## Not in demo-org any more, or never saved

- **Maps saved layers** (Projects Underway, Opportunities — Working, Opportunities — Quoted): no layer was saved
  between January and November. The reel shows them under "On The Map"; `restorable/README.md` has steps to rebuild them.
- **The BuilderTrend send-email action and report CSV button:** not found.
- **Proposal versions** were files on the opportunity (Johnson: Sketch B, Sketch C, Estimate A/B PDFs, Existing Dock),
  not a separate object. Files were not exported.

## The demo itself

The full recording ("Honc Docks RedPoint Salesforce Demo - 2026_07_09 13_59 CDT - Recording.mp4") is in Google Drive,
with the Fireflies transcript. `screens/README.md` lists which minute shows which screen. The demo never opened an
account or project record: Home dashboard, leads list, Maps, mobile route and check-in, opportunities list, the Bennet
opportunity, its quote, the generated proposal, back to the dashboard.

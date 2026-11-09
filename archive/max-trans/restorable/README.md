# Max Trans: restorable version

The as-built archive (`archive/max-trans/force-app`) is the untouched record. This folder is a copy that deploys into
an SDO with one command and shows the demo in its own app:

    bash archive/max-trans/restorable/restore.sh <org-alias>

Then: App Launcher > **Max Trans Sales**. List views: Max Trans Accounts, Max Trans Leads, Prospect Pool, Max Trans RFPs.

## What was changed to make it deploy

- Report and dashboard folders: the share to the old org's user replaced with All Internal Users (view).
- Prospect Pool queue: the old org's user removed as a member (leads are owned by the queue directly).
- Dashboards: running user and owner swapped to the installing user at restore time.
- Account record type: Honc's compact layout unassigned. Contact record type: picklist sections for fields a fresh SDO
  doesn't have (Gender, Marital Status) removed.
- Layouts: fields and related lists from other demos removed (Project Role, Honc contact fields, the April model's
  External ID Number on Contact and Quote, Honc/Blue Ridge cost and markup fields on Quote Line Item).
- Quotes report type: columns for Honc and April-model quote fields removed.
- Lead Priority: the badge used images by document Id that exist only in the old org; here it shows the Rating as text.
- Max Trans edited the SDO's default Account and Lead pages. Here they are their own pages (Max Trans Account Page,
  Max Trans Lead Page), shown only for Max Trans records inside the Max Trans Sales app, so the org's defaults stay put.
- The SDO's Sales Lead process is left alone (not redeployed).
- Picklists are merged add-only at restore time: the org keeps every value it has, and gains Lusha, Optimus and
  Seamless (Lead Source), the four RFP stages, and Sent, Countered and Rejected (Quote Status; Rejected is reactivated
  if the org had deactivated it).
- Added: Max Trans Archive Access permission set (fields, record types, McLeod Orders, the app), Admin layout
  assignments, three list views, and the McLeod Orders tab in the app.

## Org-wide effects (kept as built)

The Quote and Quote Line Item layouts, Lead conversion settings, the Standard Lead Duplicate Rule (activated) and the
MaxTrans theme (deployed, not activated) apply to the whole org.

## Sample records

`data/load-sample.js` loads, by the legacy `External_ID__c`: Great Lakes Bar & Steel with 3 contacts, its RFP
(GLBS 2027 Dry Van & Flatbed RFP) and 147 McLeod Orders; and 4 leads: Kevin Marsh and Chris Duval (Southern Pine,
unconverted, ready to convert live), Stephanie Brooks (Riverbend Packaging, overdue to return to the pool) and
Susan Harper (Bridgeport Toys, in the Prospect Pool queue). Dates are as built (Oct 2026).

## Not included

The full data set, a sample spot quote (added once the quote export is rerun), Maps, users.

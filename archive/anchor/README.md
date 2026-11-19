# Anchor Medical (archive)

Anchor Medical, a medical equipment prospect. A short demo video (Aug 2026) showing where sales works (Opportunity)
and where service works (Work Order): two records tied to one account and one serialized asset. Built with almost no
new configuration ("if you are building something, you are doing it wrong"). Archive only; no demo type.

Built in the ExServ Field Service org (`field-service-lightning-with-maps-demo`), Aug 18 - Sep 3, 2026. Captured
Nov 19, 2026 by `archive/exserv/capture.sh`, manifest `anchor-archive.xml`.

## What's here

| Path | Contents |
|---|---|
| `force-app/` | Configuration as built: Anchor Medical app and utility bar, Anchor Demo record types on Account and Opportunity, the Anchor Demo sales process and Path, Account and Opportunity layouts and pages, the Work Order Status at a Glance page, the Work Orders report and the Work Order Status dashboard (FSL Dashboards folder) |
| `data/` | Export queries and CSVs: 1 account, 1 asset, 1 opportunity, 1 work order, and the My Open Site Visits Maps layer |

Hero: Bayfront Regional Medical Center, a Portable Ultrasound System (serial number carried in the asset name),
the closed-won purchase opportunity and its delivery work order.

## Changes Anchor made to ExServ's pieces

`WorkOrder-System Administrator Work Order Layout` (Aug 18), `Work_Order_Record_Page2` (Aug 21) and the
`Account.AllAccounts` list view (Aug 18). Both archives hold the Anchor-era version of the layout and list view;
`Work_Order_Record_Page2` is in the ExServ archive.

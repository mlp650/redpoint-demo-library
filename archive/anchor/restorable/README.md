# Anchor Medical: restorable version

The as-built archive (`archive/anchor/force-app`, `archive/anchor/data`) is the untouched record. This folder installs
into any SDO and shows the Anchor Medical video demo (Aug 2026): where sales works (the opportunity) and where service
works (the work order), two records on one account, tied to one serialized asset. Built by
`tools/demo-builder/anchor-restorable/build.py`; don't edit by hand.

    python3 tools/demo-builder/anchor-restorable/build.py
    bash scripts/install.sh archive/anchor/restorable <org-alias> --validate-only
    bash scripts/install.sh archive/anchor/restorable <org-alias>

## What it restores

- **The Anchor Medical app** (Home, Accounts, Opportunities, Work Orders, Assets, Reports, Dashboards).
- **Anchor Demo record types** on Account and Opportunity, the Anchor Demo sales process and Path, the peeled-back
  layouts, the account header and record pages.
- **The hero:** Bayfront Regional Medical Center; Portable Ultrasound System – SN AMS-2291-0417; Bayfront Regional –
  Ultrasound System Purchase ($48,500); its work order, On-site installation and calibration.
- **The ten repair work orders** behind the Work Order Status dashboard (Evaluation, Repair In Progress, Ready To Ship,
  Completed with and without issues, Closed), with Anchor's work order statuses added to the org's list.
- **List views** for every object loaded, starting with "Anchor –". Dates moved so load day plays Aug 21, 2026.
- **The Work Order Status dashboard and Work Orders report** on Home, once the report type is captured (below).

## Changed to make it install

| As built | Here | Why |
|---|---|---|
| Work orders on the org-wide System Administrator layout, using ExServ's Opportunity, Technician Notes and Completion Outcome fields | Anchor Work Order record type and layout, with Anchor's own copies of those three fields | So Anchor doesn't change the org's work order layout or depend on ExServ |
| Einstein company insight and merge-candidate cards on the pages | Removed | Not every SDO has them |
| Record type picklist value lists from the ExServ org | Not carried | They name values an SDO may not have |
| Report and dashboard in unfiled / FSL Dashboards | Anchor Medical folders, report limited to Anchor's records | Shared folders named after the demo |

## Not yet included

- The custom report type behind the Work Orders report (`Work_Orders__c`) wasn't in the capture. Until it is, the
  report, the dashboard and the Home page are left out. Retrieve it with:
  `sf project retrieve start --metadata "ReportType:Work_Orders__c" --target-org field-service-lightning-with-maps-demo --output-dir archive/anchor/force-app`

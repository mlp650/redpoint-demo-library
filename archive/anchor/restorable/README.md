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
- **The Work Order Status dashboard and Work Orders report** on Home.

## Changed to make it install

| As built | Here | Why |
|---|---|---|
| Work orders on the org-wide System Administrator layout, using ExServ's Opportunity, Technician Notes and Completion Outcome fields | Anchor Work Order record type and layout, with Anchor's own copies of those three fields | So Anchor doesn't change the org's work order layout or depend on ExServ |
| Einstein company insight and merge-candidate cards on the pages | Removed | Not every SDO has them |
| Record type picklist value lists from the ExServ org | Not carried | They name values an SDO may not have |
| Report and dashboard in unfiled / FSL Dashboards | Anchor Medical folders, report limited to Anchor's records | Shared folders named after the demo |
| Custom report type Work Orders, with ~140 fields including that org's own Account fields | Anchor Work Orders report type with standard Work Order fields and Anchor's fields | The org's fields don't exist in a fresh SDO |
| Dashboard runs as the ExServ org's Maps user | Runs as the person viewing it | That user doesn't exist in another org |
| Work Order Status path on the master record type | On the Anchor Work Order record type | An SDO already has a Work Order path on master, and only one is allowed |
| Work order quick actions the ExServ org made (Test Status, Change Status, Needs Escalation, Complete Job) | Removed from the layout | They aren't part of Anchor |
| Report limited to work orders created Aug 21, 2026, and to the viewer's own | All dates, all of Anchor's work orders | Installed records are created on install day, by whoever installs |
| Dashboard: work order table beside the status donut | Donut only; the Work Orders List report ships for the table, added by hand after install (see demo.json) | The deploy can't resolve table columns on a custom report type |

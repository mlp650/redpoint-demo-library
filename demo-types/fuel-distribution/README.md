# Fuel Distribution (demo type)

**Inspired by:** Walthall Oil discovery (fuel and lubricant distributor, Salesforce co-sell). Walthall never had a demo
built; this demo type was designed from scratch in a Claude chat, from concept mockups to a deployable package.

## The story

A regional distributor delivers diesel, gasoline, DEF and lubricants to job sites, farms and fleets. Reps see in one
place which customer tanks are running low, which deliveries are scheduled or missed, and which supply deals are in
the pipeline.

**Hero:** Summit Ridge Excavating. Three tanks; the Highway 93 job site tank is at 18% against a 25% reorder point,
with a 1,640-gallon delivery scheduled. Open deal: DEF and Lubricants Add-On.

## Install

```bash
bash scripts/install.sh demo-types/fuel-distribution <org-alias>
```

## What's included

| Area | Components |
|---|---|
| Account, Contact, Opportunity | Fuel record types (Opportunity with its own sales process on the SDO's standard stages), fields, compact layouts, record pages |
| Tank Site, Fuel Delivery | Custom objects with activities on, layouts, compact layouts, record pages, tabs |
| Record pages | Header and Right Sidebar: details and related lists on the left, Activity on the right. App default for this app only, so other demo types' pages are untouched |
| Navigation | RedPoint Fuel Distribution app; list views: Fuel Customers, Fuel Construction Customers, Fuel Contacts, Open Supply Deals, All Tank Sites, Needs Delivery, All Fuel Deliveries, Scheduled Deliveries, Missed Deliveries |
| Reporting | 2 custom report types, 5 reports, Fuel Distribution Overview dashboard on the app's Home page |
| Access | Fuel Distribution Access permission set (app, objects, fields, record types) |
| Demo data | 10 accounts, 10 contacts, 10 opportunities, 10 tank sites, 10 deliveries, plus contact roles, 10 tasks and 4 events. Dates relative to load day |

## Known limits

- No Admin profile is shipped (a second Admin profile in the repo can collide with Construction's), so the New-record
  form on Account, Contact and Opportunity uses the org's existing layout. Record pages don't depend on it.
- Completed tasks show the load day in the activity timeline (Salesforce sets that date); past meetings are Events,
  which keep their dates.
- Product Lines (multi-select) can't sit in a compact layout, so the Opportunity header shows Est. Annual Gallons;
  Product Lines is in the Supply Agreement section.
- The deals report groups by stage: Product Lines is a multi-select picklist, which reports can't group by.

## Maintaining

Generator: `tools/demo-builder/fuel-distribution-v1/`. Curate in the org, then `bash scripts/capture.sh demo-types/fuel-distribution`.

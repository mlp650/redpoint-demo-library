# MFG Chemical (restorable archive)

Built for MFG Chemical, a specialty chemical manufacturer selling across three ERPs (Chempax for MFG, Sage for HPP,
NetSuite for a third business). Archives keep the client's name and language; the reusable Manufacturing demo
type is harvested from this one after the demo.

## The story

1. **Preparing for a customer visit:** one account, purchases from every ERP side by side, products with price and
   margin per lb, last order, contacts and notes.
2. **Keeping the relationship:** everything a long-tenured rep knows has a place: relationship summary, contact
   notes, product notes, meeting notes, activity.
3. **A new chemical:** a New Product opportunity goes through lab feasibility before it is quoted.
4. **Profitable quoting:** Existing Product opportunities and quote lines show margin per lb against target.
5. **Performance:** Customer and Product Performance, and Sales Management dashboards.

## Install

```bash
bash scripts/install.sh archive/mfg-chemical/restorable <org-alias>
```

## What the org needs

An SDO with Salesforce Maps. Lead field mapping and the Maps setup are done by hand after the install:
see `demo.json` (postInstall) and `maps-setup.md`.

## State

Captured from `mfg-sdo` on Nov 16, 2026, as it was shown: record pages, layouts, the app, both dashboards, the price
list, the visit fields and the Visit Check-Out field set. The data in `data/` is the demo-day set (the presenter's
tasks and visits follow the Maps route). `archive/mfg-chemical/maps-kit` is the light kit used for mobile Maps in `demo-org`.

## One per org

This demo and the Manufacturing demo type (built from it) use the same objects, fields and record types, and together they pass Salesforce's limit of 25 roll-up fields on Account. Install one or the other in an org, not both; the installer stops if the other is already there.

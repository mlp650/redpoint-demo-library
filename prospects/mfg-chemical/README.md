# MFG Chemical (prospect demo)

Built for MFG Chemical, a specialty chemical manufacturer selling across three ERPs (Chempax for MFG, Sage for HPP,
NetSuite for a third business). Prospect demos keep the prospect's name and language; the reusable Manufacturing demo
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
bash scripts/install.sh prospects/mfg-chemical <org-alias>
```

## What the org needs

An SDO with Salesforce Maps. Lead field mapping and Maps layers are set up by hand (see demo.json postInstall).

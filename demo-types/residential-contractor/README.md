# Residential Contractor demo type

**The story:** a residential remodeler and builder (kitchens and baths, decks and outdoor living, additions, roofing
and exterior) that has plenty of leads but loses them between the first call and a signed job. Proposals go out
and nobody follows up; what the estimator learned on site lives on paper; the hand-off to production is an email.
Here every inquiry is tracked from the first call, the site visit is captured on a phone in Maps, proposals that
have gone quiet show up by age, and a signed job hands off to production with its site details.

**Inspired by:** Honc Docks & Lifts (marine construction, demo shown July 9, 2026). The demo as it was shown lives
in `archive/honc`. This is the generic version, harvested from `archive/honc/restorable` by
`tools/demo-builder/residential-harvest/harvest.py` and generalized from docks and lifts to residential trades.

## Install

```bash
sf org login web --alias <org-alias>                                                   # once per org
bash scripts/install.sh demo-types/residential-contractor <org-alias> --validate-only   # dry run, changes nothing
bash scripts/install.sh demo-types/residential-contractor <org-alias>                   # deploy, permissions, data
```

Then open the App Launcher, search "Residential Contractor" and open it. Click **Refresh** on the Home
dashboard once. Maps is optional: see `maps-setup.md`. The walkthrough is in `demo-script.md`.

## What the org needs

- A Salesforce SDO with Quotes enabled and Salesforce Maps installed (the app has a Maps tab).
- Salesforce CLI and Node.js on the computer running the install (see `docs/process.md`).

## What's included

| Area | Components |
|---|---|
| Jobs (Opportunity) | Residential Job and Service Visit record types, Residential Sales process (Prospecting, Qualification, On-Site Scheduled, On-Site Complete, Proposal/Quote, Negotiation/Review) and Path; Line of Work; site-visit fields (Project Dimensions, Approx. Sq Ft, Site Access, Existing Condition, Utilities / Electrical Notes, Notes for Estimating); proposal follow-up (Proposal Sent Date, Days Since Proposal Sent); production hand-off (Handoff Status, Handoff Sent Date, Production Job #, Project Status). Own record page modeled on the Honc demo: header Amount, Close Date, Owner; path; Opportunity Summary and Job Information sections; Related; Activity with Files |
| Projects | The demo's own Project object with a tab, record page, Path and list views, linked to the job and the customer |
| Customers | Residential Customer, Contact and Lead record types, layouts and headers; Preferred Contact Channel and Time, Seasonal Resident. Own account page (no Parent Account; Related shows only Contacts and Opportunities), lead page (details, no Related tab) and contact page (Details first; Related shows only Opportunities and Related Accounts); every job has its homeowner as primary contact |
| Quotes | Residential Quote record type, modeled on the Honc quote: header Quote Number, Opportunity, Account, Grand Total; status Path (Draft to Denied); Related first (Quote Line Items, Quote PDFs), then a short Details tab; Activity. Estimate Version (A, B, C, Revised) and Estimate Date, for proposal versions; a residential price list |
| Site visits | The Site Visit Check-Out field set on Task, for the Maps check-out form |
| Home and reporting | Residential Home page with the Residential Pipeline & Projects dashboard (open pipeline by stage, customer quoted with no response, active builds, quotes over 60 days, win/loss, service pipeline), 8 reports, 11 list views that all start with "Residential –" |
| Access | Residential Access permission set (app, fields, Project object, record types) |
| Demo data | 111 customers, 111 contacts, 110 leads, 136 jobs (111 sales, 25 service visits), 10 projects, 12 products, 4 quotes with 27 lines, 11 tasks. Dates are relative to load day |

**Lines of work:** Kitchen & Bath, Deck & Outdoor Living, Addition, Roofing & Exterior, Service.

**Hero:** Bennett Residence, **Bennett — Kitchen Remodel + Pantry**: a website inquiry, intro call yesterday, site
visit today, estimate next. Johnson Residence carries proposal versions A and C.

## Known limits

- Installed in `build-sdo` on Nov 19, 2026 (10 minutes, every record loaded), next to Manufacturing, Logistics and
  the Honc archive. Installed in the fresh-SDO test (Nov 2026) and reviewed.
- It can share an SDO with other demo types. It adds its stages and lead sources to the org's lists instead of
  replacing them, and it does not change any default record type. Nothing else outside its own components changes.
- The customers are in Southwest Florida and Tampa Bay (the Honc data, with the trades rewritten), so the map shows
  that area.
- Not included: Maps layers, route and check-out settings (manual, `maps-setup.md`), a proposal document template,
  files on the jobs, the logo.

## Maintaining the demo type

- To change it, curate in its SDO, then `bash scripts/capture.sh demo-types/residential-contractor` and commit.
- Anything new you create must be added to `manifest/package.xml` before it can be captured.
- Do not rerun the harvest after curating here: it rebuilds this folder from `archive/honc/restorable` and would
  overwrite the curation (README.md, demo.json, maps-setup.md and demo-script.md are the only files it leaves alone).
- Reset demo data: `node scripts/load.js demo-types/residential-contractor <org-alias> --reset`, then load again.

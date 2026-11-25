# Logistics (demo type)

**Inspired by:** Max Trans (freight brokerage, Salesforce co-sell, demoed Oct 14, 2026). The as-built demo is in
`archive/max-trans`; this is the same build with the client's name and tools taken out and the RPDemo naming applied.

## The story

A freight broker's sales team works three motions in one place. New shippers come out of a shared prospect pool,
scored so reps call the best fits first. Existing customers ask for spot prices on single loads, and the team sees
which quotes it wins and why it loses the rest. Larger customers run annual RFPs with hard bid deadlines. Behind all
of it, the load history from the transportation management system (TMS) shows what each customer is really worth.

**Heroes**

| Record | What to show |
|---|---|
| Account: Great Lakes Bar & Steel | Priority score of 85, margin this month and year to date, 8 spot quotes (recent ones lost on price), the 2027 RFP, a full activity timeline, two shipping locations under it. Its 50 TMS orders are on the TMS Orders tab and the Customer Order Trends dashboard |
| Lead: Ashley Owens, Cascade Home Goods | Score of 75, Pause Reason "RFP Pending", Pool Status "Protected: RFP expected ..." so the lead does not fall back into the pool |
| RFP: GLBS 2027 Dry Van & Flatbed RFP | Bid Preparation, bid due in three weeks, open pricing tasks |
| Spot quote: Chicago to Atlanta - Dry Van | Rejected, lost on price |

## Install

```bash
bash scripts/install.sh demo-types/logistics <org-alias>
```

Before the usual dry run the installer gets the org ready (see "What it changes for the whole org").

## Modules

Each module stands on its own in the demo; skip the ones the audience does not need.

| Module | What it is | Where |
|---|---|---|
| Prospect Pool | Leads sit in the Prospect Pool queue until a rep claims one. A rep keeps a lead while they keep working it: Pool Status counts down 30 days from the last activity, then reads "Overdue: returns to pool". A lead waiting on an RFP is protected. | Leads tab: Unclaimed Leads, Prospect Pool, Logistics Leads. Lead page: Prospect Management |
| Lead and account scoring | Priority Score from revenue, headcount, commodity and lane fit, with a written Priority Reason. The same score sits on the account. | Lead page: Lead Prioritization. Account page: Account Prioritization |
| Spot Quoting | New Spot Quote on the account opens a quote for that account with no opportunity behind it, already Sent and dated today. Outcomes: Sent, Countered, Accepted, Rejected, with a Lost Reason. | Account page button and Quotes list. Quotes tab: Logistics Spot Quotes |
| RFP Management | Opportunities on their own sales process: RFP Identified, RFP Received, Bid Preparation, Submitted, Closed. Bid Due Date with a days-until countdown. | Opportunities tab: Logistics RFPs |
| Customer Economics | One TMS Order per load: revenue, cost, margin, lane, team. Margin this month and year to date on the account. | Account page: Freight & Revenue Overview. TMS Orders tab. Customer Order Trends dashboard |
| Dashboards | Sales Overview (on Home): leads by prospecting tool, lead prioritization, leads needing follow-up, RFPs by stage, upcoming RFP deadlines, spot quote outcome and win rate. Customer Order Trends: loads, average load value and margin by month and by customer. | Home, Dashboards tab |

## What's included

| Area | Components |
|---|---|
| Account, Contact, Lead, Opportunity | A Logistics record type on each, with its layout and compact layout. Account, Contact, Lead, Quote, Opportunity and TMS Order have their own record pages (app default), modeled on the Max Trans demo: details and Activity, no empty Related tabs. The spot quote page and New Spot Quote form carry only Account, Quote Name, Price, Estimate Date, Status, Lost Reason and Description; the RFP page has one Opportunity Summary section with a path. Quote Status keeps Logistics' order (Sent, Countered, Accepted, Rejected) for the path. Opportunity has the Logistics RFP sales process |
| Quote | Logistics Spot Quote record type, layout, record page and path. Five fields: Price, Estimate Date, Submitted Date, Lost Reason, Missed Reason |
| TMS Order | Custom object under Account (master-detail), layout, tab, list view |
| Lead fields | Priority Score, Priority, Priority Reason, Pool Status, Pause Reason, Days Since Last Contact, Expected RFP Date, Prospecting Tool, Primary Commodity, Lane Compatibility, Estimated Annual Revenue, Employee Count |
| Navigation | Logistics app: Home, Leads, Accounts, Contacts, Quotes, Opportunities, TMS Orders, Reports, Dashboards. A "Logistics ..." list view on Leads, Accounts, Contacts, Quotes and Opportunities; All on TMS Orders |
| Reporting | 1 custom report type (spot quotes with their account), 13 reports, 2 dashboards. All org-wide, filtered to this demo's records, with no fixed dates or customer names |
| Access | Logistics Access permission set. The Admin profile file carries layout assignments and record type visibility only |
| Prospect Pool | A Lead queue with All Internal Users as members, so any rep can claim from it |
| Demo data | 18 customers and 6 shipping locations, 45 contacts, 60 leads (22 in the pool), 22 RFPs, 59 spot quotes, 250 TMS orders, 103 tasks, 7 events. Dates are relative to the load day |

## What it changes for the whole org

| Change | Why | Effect on other demos |
|---|---|---|
| Quote Settings: "Create Quotes Without a Related Opportunity" switched on (`prereq/1-quote-setting`) | A spot quote attaches to the account through the Account for Quote field, which only exists with this setting | None: an opportunity becomes optional on a quote |
| Logistics Quote Account permission set (`prereq/2-quote-account-access`) | Some SDOs hide the Account for Quote field from users | None |
| Opportunity Stage gains RFP Identified, RFP Received, Bid Preparation, Submitted. Quote Status gains whichever of Sent, Countered, Accepted, Rejected the org lacks | The org's own lists are kept and these are added (the installer does this for every demo type) | None |
| Logistics Spot Quote becomes the Admin profile's default Quote record type | The New Spot Quote button cannot name a record type, so it uses the default | Manufacturing sets its own quote record type as the default too, so in an org with both, whichever was installed last wins. New quotes made by hand start as that type unless you pick the other |

It relies on one thing every SDO ships: the "Sales Lead" lead process.

## What changed from Max Trans

- Lusha, Optimus and Seamless are gone from Lead Source. A Prospecting Tool field carries AI Prospecting Tool,
  Contact Database and Purchased List, and the "Leads by Source" chart is now "Leads by Prospecting Tool".
- McLeod Order is TMS Order. Opportunity keeps its name (Max Trans relabeled it "Request for Proposal").
- Spot quotes have their own record type and page; Max Trans edited the org's Quote Layout.
- "RFP Pending" is an active Pause Reason. Priority reads High, Medium or Low from the score (Max Trans used badge
  images that never existed in the org).
- Left out: the red theme, lead conversion mapping, the duplicate rule, the quote line fields (no line data was ever
  loaded), the superseded dashboard, and two account fields left over from another demo.
- Reports that listed five customers by name or started on a fixed date now cover every Logistics record.
- Bar charts by customer or prospecting tool sort biggest first. Max Trans sorted them alphabetically.

## Status and known limits

- **Installed in `build-sdo` on Nov 17, 2026** (an SDO already holding Construction, Fuel and Manufacturing): passed
  the dry run first time, every record loaded. Installed in the fresh-SDO test (Nov 2026) and reviewed.
- Lead conversion does not carry the scoring fields to the account until the field mapping is set (post-install note).
- Completed tasks show the load day in the activity timeline (Salesforce sets that date).

## Maintaining

Built by `tools/demo-builder/logistics-harvest/harvest.py` from `archive/max-trans`. Until the first install passes,
fix problems in the harvest script and rerun it. After that, curate in the org and
`bash scripts/capture.sh demo-types/logistics`; do not rerun the harvest over a curated folder.

# Max Trans (archive)

Max Trans Logistics, a freight brokerage. Salesforce co-sell demo built Oct 2026 in `demo-org`
(`marc@redpointcrm.com2026_01_16_9-31-12.demo`, re1768573880416), demoed Oct 14, 2026. Parts of the build were done
in ChatGPT. This folder is the demo exactly as built; the generic version is the Logistics demo type.

## What's here

| Folder | Contents |
|---|---|
| `max-trans-archive.xml` | The named-component manifest used for the capture |
| `force-app/` | Configuration as built (see below) |
| `data/` | Export queries, `export.sh`, and the exported CSVs |
| `labels/` | The Opportunity relabel, retrieved separately |
| `screens/` | Reference screenshots of the live demo, for the fidelity check |
| `restorable/` | One-command restore into an SDO (see its README) |

## The demo

- **Prospect pool.** Max Trans leads (record type `Max_Trans_Lead_Record`) with Priority Score and Reason, Pool Status,
  Pause Reason, Days Since Last Contact and Expected RFP Date. Unclaimed leads sit in the **Prospect Pool** queue;
  the "Prospect Pool" list view shows them. Lead sources added: Lusha, Optimus, Seamless.
- **Spot quotes.** A **New Spot Quote** button on Account (and on Quote) opens the standard New Quote form with the
  account filled in (and, from Quote, Status = Sent and Estimate Date = today). There is no spot quote flow.
  Quotes carry Price, Lost Reason (Price, Competitor, No Response, Capacity) and Missed Reason; quote lines carry
  Origin, Destination, Equipment (Dry Van, Reefer, Flatbed) and Pickup Date. Statuses: Sent, Countered, Accepted,
  Rejected.
- **RFPs.** Opportunities on `Max_Trans_Opportunity_Record` with the **Max Trans RFP** sales process: RFP Identified,
  RFP Received, Bid Preparation, Submitted, Closed Won, Closed Lost; Bid Due Date and Days Until Bid Due.
- **TMS order history.** `McLeod_Order__c` (master-detail to Account): Ship Date, Revenue, Cost, Margin, Margin %,
  Origin, Destination, Team. Account summary fields (Last Load Date, Current Month and YTD Gross Margin) are plain
  fields stamped by the data load, not roll-ups.
- **Reporting.** 21 reports in **Max Trans Demo Reports** and 3 dashboards in **Max Trans Sales Dashboards**:
  Max Trans Sales Overview (final), Customer Order Trends ("2026 year to date"), and an older Max Trans Sales Overview
  with a gauge, which is **superseded**. Margin is always sum of margin ÷ sum of revenue.
- **App:** Max Trans Sales (Home, Leads, Accounts, Contacts, Quotes, Opportunities, Reports, Dashboards) with the
  MaxTrans theme.

Data at capture: 71 accounts, 141 contacts, 178 leads (`MT-` keys), 65 RFP opportunities, 202 Max Trans quotes, 763 McLeod Orders, 268 tasks, 5 events.
Heroes: Great Lakes Bar & Steel (order history, stale-account story), Kevin Marsh claiming a lead, Riverbend
Packaging returning to the pool, Southern Pine Building Products (live conversion on Oct 14).

## Org-wide changes Max Trans made to demo-org

- The SDO's default **Account** and **Sales Lead** record pages (`SDO_Account_Default`, `SDO_Sales_Lead_Default`)
  were converted to Dynamic Forms with Max Trans sections (Account Prioritization, Freight & Revenue Overview). Every
  account and lead in the org sees them.
- **Lead Source** list replaced: Lusha, Optimus and Seamless added; Community, Data.com, Marketing Event,
  Salesforce IoT and Social Media removed.
- **Opportunity Stage** list replaced: RFP stages added (alongside Honc's), Discovery removed.
- **Quote Status** list replaced: only Sent, Countered, Accepted and Rejected are active.
- **Standard Lead Duplicate Rule** activated (it is off in a fresh SDO).
- **Opportunity** relabeled **Request for Proposal / Requests for Proposal** (Rename Tabs and Labels).
- The SDO's **Sales Home** page edited to show only the embedded Max Trans Sales Overview dashboard.
- The SDO's Opportunity header (compact layout) set org-wide with Bid Due Date; Max Trans accounts used Honc's
  account header (Estimated Annual Revenue, Last Load Date, Phone).

## Not captured as configuration

- Queue membership (the Prospect Pool queue has no members; leads are owned by it directly).
- Users: records are spread across several SDO users to show a team.
- The Lead **Priority** badge field points at images that were never uploaded to this org (checked Nov 10, 2026).
- The **Unclaimed Leads** list view (Prospect Pool queue, status Working) was a personal list view; it is
  recreated in the restorable copy.
- Report and dashboard folders are shared to the build user only (fix before any restore).

## Shared with other demos in this org

`demo-org` also holds Honc, the ExServ Maps enclave, the April construction model, Blue Ridge and (since Nov 2026)
the MFG Maps kit (`mfg-` keys). Shared pieces captured here because Max Trans uses them: the Opportunity bid and
proposal date fields, Quote Estimate Date, the Quote and Quote Line Item layouts, and Lead conversion settings. The
Max Trans layouts also show leftovers from other demos (Project Role related list, Honc contact fields).

## Restore

See `restorable/README.md`: `bash archive/max-trans/restorable/restore.sh <org-alias>`.

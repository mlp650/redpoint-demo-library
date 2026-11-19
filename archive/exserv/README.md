# ExServ (archive)

ExServ Facility Services, Dallas: commercial office moves, furniture installation and decommissioning. Sales Cloud,
Salesforce Maps and Field Service demo, shown live at Salesforce's Dallas office on July 21, 2026 (ROI and pricing
follow-up July 22). ExServ became a RedPoint client (kickoff Aug 12). This folder is the demo exactly as built; the
generic version will be the Commercial Services demo type.

Built in the ExServ Field Service org (Developer Edition, alias `field-service-lightning-with-maps-demo`,
`salesforcemaps@fieldserviceredpointcrm.com.demo2026`, org `00Dg8000005LxSPEA0`), June 29 - July 24, 2026.
A small Maps area was also built in `demo-org` on July 20 (see `enclave/`). Captured Nov 19, 2026.

## What's here

| Path | Contents |
|---|---|
| `survey.sh` | Read-only survey of the org (Field Service objects, licenses, reports, Maps) used to write the manifest |
| `exserv-archive.xml` | The named-component manifest used for the capture |
| `capture.sh` | Retrieves ExServ, Anchor and the `demo-org` area, then runs all three exports |
| `force-app/` | Configuration as built |
| `data/` | Export queries, `export.sh`, and the exported CSVs |
| `files/` | The branded BluePeak proposal PDF as shown (also attached to the hero opportunity in the org) |
| `enclave/` | The ExServ Maps area in `demo-org`: its manifest, configuration and data |

## The demo

- **Buildings are accounts.** Account record types **Building** (45) and **Customer** (58). A customer is a child
  account of the building it occupies. Building fields: CoStar Property Id, number of floors (stored in the field
  `Building_Class__c`), elevator dimensions, loading dock access, security requirements, current tenant, property
  manager and building owner (field history shows when they change). Customer fields: current building and suite,
  lease commencement and expiration, account grade and tier, target move date.
- **Three relationships per building.** Tenant, property manager and owner contacts are joined to the building through
  Account Contact Relationships (234 rows), with status and start/end dates. One management company runs several
  buildings.
- **Opportunities** run on the master record type with the **Exserv_Demo** Path: Requirements Gathering, Site Visit,
  Quote, Proposal, Submitted, Closed Won, Closed Lost, with guidance on each step. Building lookup and the estimating
  fields (crew size, estimated days, trucks required, on-site dimensions, site visit notes). Data Quality score from
  the AppExchange dashboard pack.
- **Quoting** with general line items (labor, delivery, receiving, storage, disposal), not a product catalog.
- **Closed Won to Work Order.** `Opp_I_Create_WOLI_on_Won` (Renato's flow) creates the work order from the closed
  opportunity and turns its products into work order line items; `Building_Address_to_Work_Order` copies the building's
  address and logistics fields onto the work order before save.
- **Field Service.** Work type Moving with the **Moving Work Plan** template (work steps), job items (`Job_Item__c`),
  Completion Outcome on the work order, and a **Needs Escalation** path: the Work Step status value "Not Applicable"
  was relabelled "Needs Escalation", the `Needs_Escalation` quick action sets it from mobile, and
  `Escalation_Selected` notifies the office. `Job_Completed_With_Issues` handles the issue outcome;
  `Data_Capture_I_Take_Picture` adds photos from mobile. Work order, line item and service appointment record pages
  and FSL mobile templates were customised. The mobile technician signs in as Marc Parsons on **Demo Profile**.
- **Maps.** Seven marker layers made July 7-20: Buildings, Previous Customers, Co-Star Leads, Open Pipeline,
  Projects In Delivery, No Activity 90+ Days, Lease Expirations. Saved in a personal folder (no Maps folder).
- **Reporting.** Dashboard **ExServ Project & Pipeline Hub** (in "1 - Adoption Dashboards"): Total Open Pipeline,
  Upcoming Lease Expirations, Open Pipeline by Stage, Upcoming Lease Expirations by Grade, Projects In Progress,
  Opportunities by Building, CoStar Leads By Status. Its 6 reports are in Public Reports.
- **Apps.** Field Service Console (edited for the demo) and the Sales Home page.

**Heroes:** Riverfront Exchange Tower (building, 1100 Commerce St) and BluePeak Advisors LLC (tenant, lease ending
Aug 31, 2026), with Maya Benton (BluePeak), Elena Cruz (property manager) and Grant Ellison (owner). Opportunity
**BluePeak Advisors - Suite 1840 to 2320 Relocation**, $10,200; it sits at Requirements Gathering in the org now
(reset after the demo). Its work order carries service appointments SA-0040 to SA-0042 (Jul 21, Dispatched), and
SA-0077 to SA-0079 were created live during the July 21 demo.

## Data at capture

184 lines of accounts (152 records: 45 buildings, 58 customers, 49 without a record type), 110 contacts,
234 account-contact relationships, 92 leads, 176 opportunities, 24 products, 4 quotes, 34 work orders,
10 work order line items, 6 job items, 6 service appointments, 3 service resources, 2 territories, 3 operating
hours, 5 work types, 1 work plan template, 3 work plans, 9 work steps, 300 tasks, 32 events.

Not everything in the org is ExServ's: 63 opportunities and 19 work orders were created in May, before ExServ, as
the org's earlier sample data; 11 work orders were created in August during the Anchor work. All of them are in the
export with their created dates, so a restore can pick.

## Org-wide changes ExServ made

- **Opportunity Stage** list replaced with ExServ's seven stages.
- **Work Step Status** value "Not Applicable" relabelled **Needs Escalation** (shows everywhere except the FSL app's
  built-in status sheet).
- The standard **Account, Contact, Lead, Opportunity, work order, service appointment and work type layouts** were
  edited, and the **Sales Home** page.
- The FSL mobile quick action sits in the Classic publisher section of the work order layout (the mobile app reads
  that section, not the Lightning actions section).

## Edited again later (what was captured is the later version)

- `WorkOrder-System Administrator Work Order Layout` (Aug 18), `Work_Order_Record_Page2` (Aug 21) and the
  `Account.AllAccounts` list view (Aug 18) were changed for Anchor. The Aug 20 ExServ Demo Reel (Drive) is the
  reference for how they looked for ExServ.

## Not captured as configuration

- Maps layers are records, not metadata: they are in `data/33_maps_marker_layers.csv` and
  `data/34_maps_marker_layer_components.csv` (filters span several lines, so the files look longer than 7 rows).
- Field Service setup is records: resources, territories, operating hours, work types, work plan templates and steps
  are in `data/`. Users and their Field Service licenses are not.
- Managed packages the demo needs: FSL (Field Service), Salesforce Maps, Field Service mobile.
- Reports from the July 20 build plan (today's installations, average time on site, delayed jobs) are not in the
  org; only the six dashboard reports exist.

## Shared with Anchor

Anchor Medical was built in this org in August (`archive/anchor`). Its records use the Anchor Demo record types and
are left out of this export, except the work order export, which takes all 34 work orders.

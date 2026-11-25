# Commercial Services demo type

**The story:** a commercial facility services company (office moves, furniture installation, decommissioning) that
sells into buildings it doesn't own. Owners, property managers and tenants rotate around a fixed address, and the
next move starts when a lease ends. Here the building is the anchor: tenants, the property manager and the owner are
tied to it, lease expirations show who is about to move, a deal walks a six-step path with the site-visit
estimate on it, and Closed Won creates the work order with the building's address, dock, elevator and security
details, ready for the crew. The crew works a checklist on mobile and can escalate a step back to the office.

**Inspired by:** ExServ Facility Services (Dallas), demo shown at Salesforce's Dallas office on July 21, 2026. The
demo as built lives in `archive/exserv`. This is the generic version, harvested from it by
`tools/demo-builder/commercial-services-harvest/harvest.py`.

## Install

```bash
sf org login web --alias <org-alias>                                                 # once per org
bash scripts/install.sh demo-types/commercial-services <org-alias> --validate-only   # dry run, changes nothing
bash scripts/install.sh demo-types/commercial-services <org-alias>                   # deploy, permissions, data
```

Then do the post-install steps the installer prints (open the app; add one technician to the Dallas–Fort Worth
territory). Maps is optional: see `maps-setup.md`.

## What the org needs

- A Salesforce SDO with **Field Service** (the FSL managed package, Field Service licenses) and **Salesforce Maps**.
  The SDOs RedPoint gets have both (checked Nov 19, 2026: 50 Field Service seats, about 25 free).
- **Contacts to Multiple Accounts** switched on (Setup > Account Settings > Allow users to relate a contact to
  multiple accounts). The building relationships load as account-contact relationships and fail without it.
- **Work Plans** switched on (Setup > Field Service Settings), for the crew checklist.
- Salesforce CLI and Node.js on the computer running the install (see `docs/process.md`).

## What's included

| Area | Components |
|---|---|
| Buildings and tenants (Account) | Building, Tenant and Property Company record types (plus Commercial Contact and Commercial Lead), layouts, record pages and headers. Building: Property Listing Id, Number of Floors, Elevator Dimensions, Loading Dock Access, Security Requirements, Current Tenant, Property Manager, Building Owner. Tenant: Current Building, Current Suite, Lease Commencement, Lease Expiration, Account Grade, Account Tier, Target Move Date |
| Relationships | Tenant, Property Manager and Building Owner contacts on each building (account-contact relationships), with Relationship Status, Start and End |
| Projects (Opportunity) | Commercial Project record type, Commercial Services sales process and Path with guidance (Requirements Gathering, Site Visit, Quote, Proposal, Submitted, Closed Won/Lost); Building lookup; estimating fields (Crew Size, Estimated Days, Trucks Required, On-Site Dimensions, Site Visit Notes); general line items (Labor, Delivery, Receiving, Storage, Disposal, Punch). Commercial Quote record type with its own layout, record page (status path, line items and quote PDFs on Related, details, Activity) and header (Quote Number, Expiration Date, Syncing, Opportunity, Account, Grand Total) |
| Closed Won to Field Service | Flow: a Commercial Project moving to Closed Won creates the work order (Commercial Move work type) with its line items. Flow: a new work order linked to a project takes the building's address, floors, elevator, dock and security details. Work order record page with the work plan, and a Complete Job action (status + Completion Outcome). Work order details as in the demo: Information, then Description with Technician Notes and the building's floors, dock, elevator and security details, then Address |
| Crew checklist | Commercial Move Work Plan: Take Furniture Images, Confirm Site Access, Verify Job Items and Quantities, Record Existing Damage, Install According to Floor Plan, Take Completion Photos, Obtain Customer Sign-Off. **Needs Escalation** added as a Work Step status: setting it emails the user who set it (stand-in for the office); Completed – With Issues on a work order does the same |
| Field Service setup (records) | Dallas–Fort Worth territory, DFW Crew Hours, Commercial Move work type with the work plan selection rule |
| Home and reporting | Commercial Services Home with the Commercial Project & Pipeline Hub dashboard (open pipeline, upcoming lease expirations, pipeline by stage, lease expirations by grade, projects in progress, opportunities by building, listing service leads), 6 reports, list views that all start with "Commercial –" |
| Access | Commercial Services Access permission set (app, fields, record types) |
| Demo data | 45 buildings, 40 tenants, 18 property companies, 59 contacts, 124 building relationships, 50 leads, 113 projects, 6 services with prices, the hero quote, 10 work orders with 40 line items and 10 appointments (completed, in progress, today, tomorrow, one late), 238 tasks, 27 events. Dates are relative to load day |

**Hero:** BluePeak Advisors moving from Suite 1840 to 2320 at **Riverfront Exchange Tower** (Maya Benton at BluePeak,
Elena Cruz and Lonestar Property Group managing, Grant Ellison and Riverstone Office Holdings owning). The project sits
at Requirements Gathering: walk the Path, close it Won, and a new work order appears with the building's details.
The move's own work order is there too, as it was shown: **BluePeak Move & Installation – Riverfront Exchange
Tower**, Completed – With Issues, with the technician notes, five line items, three appointments today and the
seven-step work plan done.

## Known limits

- Installed in the fresh-SDO test (Nov 2026) and reviewed.
- Service resources (technicians) are not loaded: they need users with Field Service licenses, and every SDO
  already has some. One post-install step puts one on the demo's territory.
- Record types: Building, Tenant and Property Company on Account; Commercial Contact, Commercial Lead, Commercial
  Project (Opportunity) and Commercial Work Order, each with its own layout, record page and header. The Closed Won
  flow gives the work order it creates the Commercial Work Order record type. **Service appointments can't have record
  types** (Salesforce has no record type field on that object), so their page is assigned in the app only and their
  list view picks them out by their `cs-` keys. Work order line items, work plans and steps are reached through the
  work order.
- The escalation emails go to the person who triggers them. In a real build they go to the office or the PM.
- Not included: Maps layers (manual, `maps-setup.md`), the Field Service mobile app's page templates (they change
  the mobile app for every demo in the org), the branded proposal PDF (`archive/exserv/files`), the logo.
- The buildings are real Dallas–Fort Worth addresses; the tenants, managers and owners are fictional.

## Maintaining the demo type

- To change it, curate in its SDO, then `bash scripts/capture.sh demo-types/commercial-services` and commit.
- Do not rerun the harvest over a curated folder; it rebuilds the folder from the archive.

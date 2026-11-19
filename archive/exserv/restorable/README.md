# ExServ: restorable version

The as-built archive (`archive/exserv/force-app`, `archive/exserv/data`, `archive/exserv/files`) is the untouched
record. This folder is a copy that installs into any SDO and looks the way the demo did on July 21, 2026. It is built
by a script, so don't edit it by hand: change the script and run it again.

    python3 tools/demo-builder/exserv-restorable/build.py                         # rebuild this folder
    bash scripts/install.sh archive/exserv/restorable <org-alias> --validate-only   # dry run, changes nothing
    bash scripts/install.sh archive/exserv/restorable <org-alias>                   # install + load the data

Then: App Launcher > **ExServ**, and the post-install steps the installer prints.

**What the org needs:** Field Service (FSL package and licenses), Salesforce Maps, Contacts to Multiple Accounts on
(Setup > Account Settings), Work Plans on (Setup > Field Service Settings). Same as Commercial Services.

## What it restores

- **The ExServ app** with Home showing the **ExServ Project & Pipeline Hub** dashboard (open pipeline, upcoming lease
  expirations, pipeline by stage, lease expirations by grade, projects in progress, opportunities by building,
  CoStar leads) and its six reports.
- **Buildings and customers:** ExServ Building and ExServ Customer record types with ExServ's building fields
  (CoStar Id, floors, elevator, dock, security, current tenant, property manager, owner) and customer fields (current
  building and suite, lease dates, grade, tier, target move date), on their record pages and headers.
- **The three relationships** on every building (tenant, property manager, owner) as account-contact relationships.
- **Projects** on the ExServ Project record type with ExServ's six-step Path and its guidance, the estimating fields,
  and the general line items (Labor, Delivery, Receiving, Storage, Disposal, Punch).
- **Closed Won to work order:** Renato's flow (work order, line items, appointments) and the building address flow.
- **The hero as shown:** Riverfront Exchange Tower; BluePeak Advisors (Suite 1840, lease ending in about six weeks);
  Maya Benton, Elena Cruz, Grant Ellison; Lonestar Property Group as manager (the live history swap); the BluePeak
  project at Requirements Gathering with its quote; and **BluePeak Move & Installation**, Completed – With Issues, with
  the technician notes, five line items, three appointments today and the Moving Work Plan's seven steps done.
- **Field Service setup:** Moving work type, Moving Work Plan template and selection rule, ExServ Dallas–Fort Worth
  territory and crew hours. Escalation and completed-with-issues emails.
- **List views for every object loaded**, all starting with "ExServ –".
- **Dates shifted so the load day plays July 21, 2026.**

## Changed to make it install

| As built | Here | Why |
|---|---|---|
| ExServ's own field and object names (`Lease_Expiration__c`, `Building__c`...) | Same fields ending in `_ExServ` (`Lease_Expiration_ExServ__c`) | So ExServ and Commercial Services (same fields, `_RPDemo`) can sit in one SDO without overwriting each other |
| Record types Building and Customer; property companies were Customers; opportunities, contacts, leads and work orders had none | ExServ Building, ExServ Customer, ExServ Property Company, ExServ Project, ExServ Contact, ExServ Lead, ExServ Work Order | Pages, layouts and list views can only be scoped by record type in a shared SDO. Service appointments can't have record types |
| Field Service Console app and the SDO's pages | The ExServ app; pages assigned in it | The app is the archive's front door |
| Work Step status "Not Applicable" relabelled "Needs Escalation" | "Needs Escalation" added as a new value | A relabel changes every demo in the org |
| Escalation emails hardcoded to WO-0032 and Riverfront, recipient not captured | Generic text, sent to the user who triggers it | The recipient wasn't in the capture |
| Completed-with-issues email fired on create and update | Update only | Loading the data would send mail |
| Closed Won flow fired for every opportunity | Only ExServ Project opportunities | Other demos in the org |
| The Take Furniture Images step ran the photo flow | Plain step | A data load can't set the step's action; one click in Setup (see Commercial Services README) |
| Staged appointments for Jul 21-22 (gone from the org by capture) | Ten work orders with appointments around load day (completed, in progress, today, tomorrow, one late) | The dashboard and dispatcher console need them |
| Reports in Public Reports; dashboard in "1 - Adoption Dashboards"; fixed July dates in two reports | ExServ folders; relative dates | Shared folders named after the demo; dates that don't go stale |
| Job Items, the Create Case "Needs Escalation" action, Test Status, the FSL mobile page templates, the Western Field Service theme, Demo ID and Data Quality fields, May sample data, Anchor | Not included | Not part of what was shown, or org-wide |
| The branded proposal PDF on the BluePeak project | Not loaded | It is in `archive/exserv/files`; attach it by hand if the story needs it |

## Not restored

- Maps layers (records, not configuration): follow `demo-types/commercial-services/maps-setup.md`.
- Service resources (they need licensed users): one post-install step puts an SDO technician on the territory.

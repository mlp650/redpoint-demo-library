# Heiman Fire Maps demo

A contained **Heiman Fire** app with fire departments, Sage order history and visit tracking. Salesforce Maps is the
front end. The data and objects are built so that each Maps screen (tooltips, layers, the route, check-out) has
something real behind it.

```bash
bash scripts/install.sh archive/heiman-fire/restorable fresh-sdo --validate-only   # dry run, changes nothing
bash scripts/install.sh archive/heiman-fire/restorable fresh-sdo                   # install and load
```

Then follow `maps-setup.md` (by hand, about 25 minutes). To remove the demo's records:
`node scripts/load.js archive/heiman-fire/restorable fresh-sdo --reset`.

The org needs **Salesforce Maps installed**: the app has the Maps tab, so the dry run fails without it.

## The route (demo day, Sioux Falls metro, the presenter's own accounts)

| Stop | Fire department | What it shows on arrival |
|---|---|---|
| 1, 8:30 | Big Sioux Valley Fire & Rescue, Brandon | Active. Turnout gear for 6 firefighters shipped 16 days ago. Chief Dan Kessler and the board treasurer are known; Cody Vanderwal, the new training officer, is **Not Yet Met**. Next focus: confirm fit, meet Cody, SCBA packs hit 15 years in 2027 |
| 2, 10:00 | East Falls Fire Protection District, Sioux Falls | Career department, sales down on last year. 14 hose lengths failed testing; bring replacement pricing |
| 3, 11:15 | Prairie Ridge Fire District, Harrisburg | Active. Chief Gary Olander is on file as Met. The live check-out logs that he is retiring and Megan Ruiz takes over: the **contact change** story |
| 4, 1:00 | Tea Area Fire & Rescue, Tea | **Never purchased**, no contacts, never visited, Visit Due. "Who should I meet?" |
| 5, 2:30 | Split Rock Fire & Rescue, Hartford | **Lapsed**: $43k the year before last, nothing in 15 months, last visit 7 months ago. Visit Due banner on the page |

Each stop has a follow-up task due on demo day, so the Home page's Today's Tasks reads like the rep's morning.

## What's in it

**App:** Heiman Fire (Home, Maps, Accounts, Contacts, Sales Orders, Reports, Dashboards), desktop and phone. Home shows
the Heiman Sales Visits dashboard and today's tasks.

| Object | Records | Fields (labels; API names start `Heiman_` or end `_RPDemo__c`) |
|---|---|---|
| Account, record type **Fire Department** | 45 departments: 30 active, 8 lapsed, 7 never purchased, across 5 territories | Sage Customer Number, Customer Status, Department Type, Territory, Last Purchase, Sales (Last 12 Months), Sales (Prior 12 Months), Next Visit Focus; formulas Sales Trend, Days Since Last Contact, Visit Due |
| Contact, record type **Fire Department Contact** | 133 | Department Role, Relationship (Met / Not Yet Met / No Longer There) |
| **Sales Order** (custom, labelled like Heiman's own orders) | 164 orders over two years | Sage Order Number (name), Fire Department, Order Start Date, Status (Draft / Activated, Heiman's real statuses), Customer PO, Invoice #, Invoice Date, Entered By (Sales Rep / Sales Support), Order Summary, Order Amount (roll-up) |
| **Order Line** (custom, child of Sales Order) | 259 | Product, Quantity, Unit Price, Line Total, Product Line |
| Product, record type **Fire Equipment** | 35, named and coded the way Heiman's catalog is (`4519-CAC` Coat, Advanced Cleaning; `1810-ART.500.102.2` Kodiak VSS Deluxe Kit) | Product Line |
| Task: past station visits | 127 over the last year | The check-out fields below, filled in |
| Task: open follow-ups | 12 (6 due on demo day, on the route) | |

**Check-out form** (Task field set **Heiman Visit Check-Out**, used as the Maps Custom Disposition): Visit Result,
Spoke With, Comments, Send to Sales Support, Quote Request Details, Contact Change, New Contact Details. Sales Support
Status (New / In Progress / Quote Sent) is the coordinator's field and is not on the form.

**Why some fields are formulas:** Days Since Last Contact and Visit Due read Salesforce's own Last Activity date, so a
check-out made live in the demo moves them straight away. The Sage numbers (last purchase, 12-month sales) are plain
fields, the way an integration would fill them, and `data.py` computes them from the orders so they always agree.

**List views** (every object, all scoped to Heiman records): Heiman – All Fire Departments, My Fire Departments,
Visit Due (90+ Days), Never Purchased, Lapsed Customers; All Contacts, Not Yet Met, No Longer There; Products; All
Sales Orders, Draft Orders, Entered by Sales Support; All Order Lines.

**Reports** (folder Heiman Fire Reports) and the **Heiman Sales Visits** dashboard:

| Report | On the dashboard |
|---|---|
| Visits by Rep (Last 90 Days) | Bar |
| Visit Results (Last 90 Days) | Donut |
| Fire Departments Due for a Visit | Column, by rep |
| Sales by Rep (Last 12 Months) | Bar |
| Quote Requests for Sales Support | (the coordinator's queue: 2 waiting on load day) |
| Contact Changes from Visits | (6 past changes; for sales support and marketing) |

Visit reports find visits by their Visit Result, not by the RPDemo key, so a check-out done live shows up in them.

## What has to be done by hand

Everything in `maps-setup.md`: Maps stores layers, routes, tooltips and settings as its own records, so the installer
can't deploy them. Some of these Maps settings apply to the whole org. **In fresh-sdo they replace MFG Chemical's and
Honc's:** the Account tooltips and the Custom Disposition form. `maps-setup.md` says how to switch them back.

## Data notes

- Department names and people are invented. The street addresses are public facility addresses in the right towns
  (city halls and fire stations from public listings), so pins land where a Heiman rep would expect. The names on them
  are not those departments. If Scott sends real departments or orders, swap them into `data.py`, not the CSVs.
- Reps: the presenter owns the Sioux Falls metro. The other territories go to the SDO users Alan Reed, Cindy Central,
  Ely East and Bill South. If the org doesn't have them, the loader gives those records to the presenter, and the
  by-rep charts show one bar.
- Dates are relative to load day. Reload before a demo (`node scripts/load.js archive/heiman-fire/restorable fresh-sdo`)
  so "shipped 16 days ago" stays true. The reload replaces the loaded visits and tasks, but **not** check-ins made by
  hand. Delete those from the account's activity timeline after a rehearsal, or they count as the last visit.

## Changes after the Scott review (Nov 23)

Labels and values were matched to Heiman's real org (API names unchanged, so Maps layers keep working): Sage Order
Number, Order Start Date, Order Amount, Customer PO, Sage Customer Number; order Status is Draft / Activated (they have
no shipped or paid status); Met instead of Known; products in Heiman's naming and code style, including the gear
cleaning and inspection and the per-spec fabrication work they sell. Dalton's story is unchanged.

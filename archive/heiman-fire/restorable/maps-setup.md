# Heiman Fire: Salesforce Maps setup

Maps stores layers, routes, tooltips and settings as records inside the Maps package, so the installer can't deploy
them. Build them by hand after the install. This takes about 25 minutes. The menu paths are the ones that worked for MFG
Chemical (`archive/mfg-chemical/restorable/maps-setup.md`).

What the installer does deploy for Maps: every field the tooltips and layers use, the check-out fields on Activity,
the Task field set **Heiman Visit Check-Out**, and the Maps tab in the Heiman Fire app.

> **Shared settings:** tooltips on the Account base object and the Custom Disposition form apply to the whole org.
> In fresh-sdo, setting them for Heiman replaces MFG Chemical's and Honc's. To switch back, set them as described in
> `archive/mfg-chemical/restorable/maps-setup.md`.

## 1. Before you start (2 minutes)

1. **Maps access.** Setup > Users > your user > Permission Set Assignments: you need **Salesforce Maps** and
   **Salesforce Maps Admin**. Under Permission Set License Assignments you need **Salesforce Maps**.
2. **Geocoding.** Setup > Quick Find **Data Integration Rules** > open **Geocodes for Account Billing Address** >
   **Activate**, if it isn't already. Nothing plots without it.
3. **Check the pins.** App Launcher > **Heiman Fire** > Accounts > list view **Heiman – All Fire Departments**. Open
   Big Sioux Valley Fire & Rescue and check that Billing Address shows 401 N Sioux Blvd, Brandon. Geocoding can take a
   few minutes after a load.

## 2. Account tooltips (3 minutes)

These show on every Account pin and on route stops.

App Launcher > **Salesforce Maps Admin** > **Base Objects** > **Account (Billing)** > Edit > **Tooltips**. Set them in
this order:

1. Customer Status
2. Next Visit Focus
3. Last Purchase
4. Sales (Last 12 Months)
5. Sales Trend
6. Days Since Last Contact
7. Department Type
8. Account Owner

Save.

## 3. Layers (8 minutes)

Heiman Fire app > **Maps** tab > **Layers** > create a folder **Heiman Fire**. In it: **New** > **Marker Layer**,
base object **Account**. On every layer:
- set the owner filter to **All records**;
- add the filter **Account Record Type equals Fire Department**. fresh-sdo holds five other demos' accounts, and this
  filter keeps them off the map.

| Layer | Extra filter | Color markers by | Colors |
|---|---|---|---|
| Heiman – Fire Departments | none | Customer Status | Active green, Lapsed orange, Prospect blue |
| Heiman – Visit Due | Visit Due equals True | Customer Status | same |
| Heiman – Never Purchased | Customer Status equals Prospect | (one color) | blue |

Optional, if they bring up territories again (Nicholas did once): a fourth layer, **Heiman – Sales Heat Map**, with the
same filter, shown as a heat map weighted by **Sales (Last 12 Months)**. Ben said they already make heat maps from Sage,
so this is a "yes, it does that too" moment, not part of the story.

## 4. Check-in and the check-out form (5 minutes)

Setup > **Installed Packages** > **Configure** next to Salesforce Maps.

1. **Settings > Activity tab:** log check-ins as **Task** (the check-out form only works with Tasks). Under **Custom
   Disposition**, select **Heiman Visit Check-Out**. Save. (This is the org-wide setting from the note at the top.)
2. **Base Objects > Account (Billing) > Check In:** turn check-in on. Leave **Verification Distance** off, since you
   won't be standing at the stations.
3. **Permission Groups:** open your group and make sure **Auto Check Out** is **not** selected. If it's on, Maps
   closes the visit without showing the form.

The form will show: Visit Result, Spoke With, Comments, Send to Sales Support, Quote Request Details, Contact Change,
New Contact Details.

## 5. The route (5 minutes)

Maps tab > turn on the layer **Heiman – Fire Departments** > click each pin below > **Add to Route**, in this order.
Then **Routes** > set the start times > **Save** as **Demo day – Sioux Falls metro**. Don't let Maps re-optimize the
order; it's set so the story builds.

| Stop | Time | Fire department | Town |
|---|---|---|---|
| 1 | 8:30 AM | Big Sioux Valley Fire & Rescue | Brandon |
| 2 | 10:00 AM | East Falls Fire Protection District | Sioux Falls (E Nye St) |
| 3 | 11:15 AM | Prairie Ridge Fire District | Harrisburg |
| 4 | 1:00 PM | Tea Area Fire & Rescue | Tea |
| 5 | 2:30 PM | Split Rock Fire & Rescue | Hartford |

The open follow-up tasks in the data (due on demo day) match these stops.

## 6. Mobile (5 minutes, optional)

- In the Salesforce app, use the **Maps Mobile** tab, not Maps. The standalone Salesforce Maps app was retired in
  August 2026. Setup > **Salesforce Navigation**: add **Maps Mobile**, but not as the first item. If it's offered in
  App Manager > **Heiman Fire** > Edit > Navigation Items, add it there too.
- On the phone, open the saved route, not the bare map. The app centers on your own location; a route zooms to its
  stops.
- MFG Chemical's phone demo hit marker cards that wouldn't scroll in one org. Test on the phone you'll present from,
  and keep the desktop as the fallback.

## 7. Test the live check-out (3 minutes)

This is the moment in the demo, so rehearse it once:

1. Open the route > stop 3, **Prairie Ridge Fire District** > **Check In**.
2. **Check Out** and fill in:
   - Visit Result: **Follow-Up Needed**
   - Spoke With: **Assistant Chief Megan Ruiz**
   - Comments: *Chief Olander retires Dec 31. Megan takes over. Wants SCBA cylinder pricing for the new year.*
   - Send to Sales Support: **checked**
   - Quote Request Details: *6 SCBA cylinders, 45-minute carbon*
   - Contact Change: **Contact Left or Retired**
   - New Contact Details: *Gary Olander retiring Dec 31. Megan Ruiz becomes chief.*
3. Check that:
   - Prairie Ridge's **Days Since Last Contact** reads 0. Refresh the page.
   - the visit is the first row in Reports > Heiman Fire Reports > **Quote Requests for Sales Support** and
     **Contact Changes from Visits**;
   - the dashboard's Visits by Rep bar for you went up by one (after the dashboard's **Refresh**).
4. **Afterwards, delete the test check-in** (Prairie Ridge > Activity > the visit > Delete), so the demo starts clean.
   Reloading the data does not remove check-ins made by hand.

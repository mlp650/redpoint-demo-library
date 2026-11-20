# MFG Chemical: Salesforce Maps setup

Maps layers, routes and settings are stored as records inside the Maps package, so the installer can't deploy them.
Rebuild them by hand after an install. About 20 minutes.

What the installer does deploy for Maps: the fields the layers use, the two visit fields on Activity
(Visit Outcome, Competitor Activity) and the Task field set **Visit Check-Out**.

## Before you start

1. **Base objects.** App Launcher > **Salesforce Maps Admin** > **Base Objects**. Account, Lead and Opportunity must
   be listed. Account uses the **Billing** address. If Opportunity is missing, create it with the related account's
   billing address (Opportunities have no address of their own).
2. **Geocoding.** Setup > **Data Integration Rules**: activate **Geocodes for Account Billing Address** and
   **Geocodes for Lead Address**. Without them nothing plots.

## Layers

Maps tab > Layers > create a folder **MFG Chemical** > New > **Marker Layer**. Set the owner filter to
**All records** on every layer.

| Layer | Base object | Filter | Color by | Tooltip fields |
|---|---|---|---|---|
| MFG Customers by Grade | Account | Account Record Type equals MFG Customer | Customer Grade: A green, B blue, C orange, D red | Customer Grade, Score, Divisions, Last Ordered, Buying Trend, Account Owner |
| MFG Open Deals | Opportunity | Opportunity Record Type equals New Product, Existing Product; Closed equals False | Opportunity Record Type: Existing Product blue, New Product purple | Opportunity Name, Account Name, Stage, Amount, Estimated Annual Volume (lbs), Close Date |
| MFG Prospects | Lead | Lead Record Type equals MFG Lead; Lead Status not equal to Unqualified | Lead Status: New light gray, Working yellow, Qualified green | Name, Company, Lead Source, Division of Interest, Product Interest, Lead Status |

If Customer Grade is not offered in the color-by list, color by Competitive Pressure instead
(Low green, Moderate orange, High red).

## Route pin tooltips

Route stops use the base object's tooltip, not the layer's. Salesforce Maps Admin > Base Objects >
**Account (Billing)** > Tooltips, in this order: Customer Grade, Score, Last Ordered, Buying Trend, Margin vs Target,
Divisions, Account Owner, Phone.

## Route: "Thursday - Dalton visits"

Add the four stops from the plotted markers, then save and optimize.

1. Oak Hollow Metalworking Fluids, Chattanooga (grade D, gone quiet)
2. Ridgeway Coatings, Dalton (the hero)
3. Greenway Minerals, Dalton (grade C, quick check-in)
4. Granite Water Services, Dalton (ZoomInfo prospect, a lead)

The demo-day tasks and visits in the data follow this route.

## Check-in and the check-out form

Setup > Installed Packages > **Configure** next to Salesforce Maps.

1. **Settings > Activity tab:** log check-ins as **Task** (the check-out form only works with Tasks). Under
   **Custom Disposition**, select **Visit Check-Out**. Save.
2. **Base Objects > Account (Billing) > Check In:** turn check-in on. Leave **Verification Distance** off unless the
   presenter is physically near the accounts.
3. **Permission Groups:** open the presenter's group and make sure **Auto Check Out** is not selected. If it is on,
   Maps closes the visit without showing the form.
4. **Task page layout** (Object Manager > Task > Page Layouts > Task Layout): add **Visit Outcome** and
   **Competitor Activity**, so a logged visit shows its answers on the account timeline. This is the SDO's own
   layout, so it is not in this folder.

Test on the desktop: click a route pin > Actions > **Check In**, then **Check Out**. The Visit Check-Out form should
open with Visit Outcome, Competitor Activity and Comments.

## Mobile

- Use the **Maps Mobile** tab in the Salesforce app, not the Maps tab (the Maps tab is the desktop page and its
  pop-ups do not respond on a phone). Setup > **Salesforce Navigation**: add Maps Mobile, but not as the first item.
- Open the saved **route** rather than the bare map: the app centers on the phone's location, and a route zooms to
  its stops.
- On the demo-day Android phone the marker card would not scroll or respond in this org. The fallback was the kit in
  `archive/mfg-chemical/maps-kit`, which runs the same Maps story in `demo-org`.

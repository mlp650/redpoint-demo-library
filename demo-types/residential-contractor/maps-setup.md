# Residential Contractor: Salesforce Maps setup

Maps layers, routes and settings are stored as records inside the Maps package, so the installer can't deploy them.
Rebuild them by hand after an install. About 15 minutes.

What the installer does deploy for Maps: the fields the layers use, the site-visit fields on Activity and the Task
field set **Site Visit Check-Out**.

## Before you start

1. **Base objects.** App Launcher > **Salesforce Maps Admin** > **Base Objects**. Account, Lead and Opportunity must
   be listed. Account uses the **Billing** address. If Opportunity is missing, create it with the related account's
   billing address (jobs have no address of their own).
2. **Geocoding.** Setup > **Data Integration Rules**: activate **Geocodes for Account Billing Address** and
   **Geocodes for Lead Address**. Without them nothing plots.

## Layers

Maps tab > Layers > create a folder **Residential** > New > **Marker Layer**. Set the owner filter to
**All records** on every layer.

| Layer | Base object | Filter | Color by | Tooltip fields |
|---|---|---|---|---|
| Projects Underway | Opportunity | Record Type equals Residential Job; Project Status equals Active | One color (square marker) | Opportunity Name, Account Name, Line of Work, Amount |
| Jobs – Working | Opportunity | Record Type equals Residential Job, Service Visit; Stage not equal to Proposal/Quote, Closed Won, Closed Lost | Line of Work | Opportunity Name, Stage, Line of Work, Amount, Close Date |
| Jobs – Quoted | Opportunity | Record Type equals Residential Job; Stage equals Proposal/Quote | Days Since Proposal Sent: 0–30 green, 30–60 yellow, over 60 red | Opportunity Name, Account Name, Proposal Sent Date, Days Since Proposal Sent, Amount |
| New Inquiries | Lead | Lead Record Type equals Residential Lead; Lead Status equals New, Working | Lead Source | Name, Phone, Lead Source, Rating |

## Route: "Today's site visits"

Add three or four stops near Cape Coral, with **Bennett Residence** as the main stop, then save and optimize. The
hero's tasks dated "today" in the data follow this visit.

## Check-in and the check-out form

Setup > Installed Packages > **Configure** next to Salesforce Maps.

1. **Settings > Activity tab:** log check-ins as **Task** (the check-out form only works with Tasks). Under
   **Custom Disposition**, select **Site Visit Check-Out**. Save.
2. **Base Objects > Opportunity > Check In** (and Account, if you check in on customers): turn check-in on. Leave
   **Verification Distance** off unless the presenter is physically near the addresses.
3. **Permission Groups:** open the presenter's group and make sure **Auto Check Out** is not selected. If it is on,
   Maps closes the visit without showing the form.

Test on the desktop: click a pin > Actions > **Check In**, then **Check Out**. The Site Visit Check-Out form should
open with Project Dimensions, Approx. Sq Ft, Site Access, Utilities / Electrical Notes and Notes for Estimating.

If another demo in the same org set its own field set as the Custom Disposition, only one can be selected at a
time: switch it before each demo.

## Mobile

- Use the **Maps Mobile** tab in the Salesforce app, not the Maps tab. Setup > **Salesforce Navigation**: add Maps
  Mobile, but not as the first item.
- Open the saved **route** rather than the bare map: the app centers on the phone's location, and a route zooms to
  its stops.

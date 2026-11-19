# Honc: screens as shown (July 2026)

These frames come from **Honc Demo Reel.mp4**, the 2:37 highlight reel cut on Aug 20, 2026 from the July 9 demo recording. They are the only record of how the org looked on demo day. Max Trans changed several shared pages and settings in October 2026.

| File | Reel time | What it shows |
|---|---|---|
| 01-home-dashboard.jpg | 0:06 | Home tab: the "Honc Opportunties and Projects" dashboard (the typo is in the original) |
| 02-home-dashboard-with-nav.jpg | 0:17 | Same dashboard with the Honc logo and tab bar in view. The Win/Loss and Service Pipeline titles are just visible at the bottom; their contents are not shown |
| 03-maps-all-layers.jpg | 0:24 | Salesforce Maps with three layers: Projects Underway, Opportunities — Working, Opportunities — Quoted |
| 04-maps-quoted-by-days.jpg | 0:44 | Quoted layer zoomed in, coloured by Days Since Proposal Sent (0-30, 30-60, 60+) |
| 05-mobile-route.jpg | 1:02 | Maps mobile: route to Bennet — Dock + 10k Lift |
| 06-mobile-checkin.jpg | 1:10 | Maps mobile check-in |
| 07-mobile-disposition-form.jpg | 1:26 | Check-out "Custom Disposition" form (Task field set): sq ft, water depth, access type, lift capacity, power notes, estimating notes |
| 08-proposal-cover.jpg | 1:40 | Generated proposal PDF: cover page "Dock & Boat Lift Installation" |
| 09-proposal-pricing.jpg | 2:04 | Proposal pricing pages: 01 Dock Construction, 02 Boat Lift Installation, 03 Boatlift Canopy |
| 10-opportunity-record.jpg | 1:53 | Opportunity record (Bennet — Dock + 10k Lift): Opportunity Information section, activity timeline, Files (Dock, Lift, Installation, Honc Proposal PDF) |
| 11-mobile-map.jpg | 2:14 | Maps mobile, Cape Coral pins |

## What the frames show beyond the metadata

- **App navigation:** Sales app with the Honc logo. Tabs: Home, Maps, Leads, Accounts, Contacts, Opportunities, Reports, Dashboards. Opportunity is labelled "Opportunity" (Max Trans later relabelled it "Request for Proposal").
- **Home dashboard components**, all built on the reports in `unfiled$public`:
  - Open Pipeline by Stage: horizontal bar, record count by Stage.
  - Customer Quoted - No Response: table from Quotes Untouched 30+ Days, with columns Account Name, Opportunity Name, Amount, Days Since Proposal Sent, Proposal Sent Date.
  - Active Build: table with Opportunity Name, Account Name, Amount, Close Date, Project Status.
  - Quotes From Over 60 Days Ago: funnel, Sum of Days Since Proposal Sent by Opportunity Name.
  - Win/Loss This Year and Service Pipeline sit in the lower row (contents not shown in the reel).
  - The dashboard is in the archive at `force-app/dashboards/HoncAsShown/`. It was saved in the SDO's "*Knowledge Dashboards" folder (edited Jul 9), not in HoncDashboards, which is empty.

## Not in the reel

The reel has no account page, lead record, quote record, project record or the top of the opportunity page (path and header). For the parts of the demo that showed them, see the full recording ("Honc Docks RedPoint Salesforce Demo - 2026_07_09 13_59 CDT - Recording.mp4" in Drive). The Fireflies transcript gives these times, and the recording runs within about 15 seconds of them:

| Recording time | Screen |
|---|---|
| 04:07 – 06:20 | Home dashboard, explained component by component |
| 07:24 – 09:00 | Leads list view, possibly a lead record |
| 20:19 – 21:04 | Opportunities list view |
| 21:04 – 23:37 | Opportunity record page |
| 23:37 – 24:50 | Quote record |
| 24:50 – 25:30 | Document generation and proposal |
| 26:12 – 27:30 | Back to the dashboard, incl. Service Pipeline |

The account page and the Project record page do not appear in the demo.

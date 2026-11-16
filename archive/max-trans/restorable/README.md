# Max Trans: restorable version

The as-built archive (`archive/max-trans/force-app`) is the untouched record. This folder is a copy that restores
the demo into an SDO so it looks and behaves the way it did when it was shown on Oct 14, 2026:

    bash archive/max-trans/restorable/restore.sh <org-alias>              # relabels Opportunity org-wide, as Max Trans did
    bash archive/max-trans/restorable/restore.sh <org-alias> --keep-labels # leaves the Opportunity label alone

Then: App Launcher > **Max Trans Sales**. To match the demo's red theme and logo, activate the MaxTrans theme
(Setup > Themes and Branding > MaxTrans > Activate); that applies to the whole org.

## What it restores

- **The full data set** from `archive/max-trans/data`: 71 accounts, 141 contacts, 178 leads (68 in the Prospect
  Pool), 65 RFPs, 200 spot quotes, 763 McLeod Orders, and their tasks, calls, emails and events.
- **Dates shifted so the load day plays demo day.** Every date moves by the same number of days, so "due in 7 days",
  "90 days since contact" and the overdue tasks read as they did on Oct 14. The fixed dates in the reports move by
  the same amount.
- **The Max Trans screens:** the Home page with the embedded Max Trans Sales Overview dashboard, the Account and Lead
  pages, the headers (compact layouts) Max Trans showed, the Unclaimed Leads and Prospect Pool list views, all 21
  reports and 3 dashboards.
- **A list view per tab** that shows only the Max Trans records, so they are easy to find in an org that holds other
  demos: Max Trans Accounts, Max Trans Contacts, Max Trans Leads, Max Trans RFPs, Max Trans Spot Quotes, and All
  on McLeod Orders.
- Leads that were converted live in the demo (Southern Pine) come back unconverted, ready to convert again.

## What was changed to make it deploy

- Folder shares and queue membership that pointed at the old org's user; dashboard running user set to the installer.
- Max Trans edited SDO components that every demo in an org shares (the default Account and Lead pages, the Sales
  Home page, the Opportunity and Account headers). Here they are the restorable's own copies, shown only for Max Trans
  records in the Max Trans Sales app.
- Leftovers from other demos in the old org removed from layouts, record types and the Quotes report type.
- Picklists merged add-only at restore time (Lead Source, RFP stages, quote statuses); nothing in the org is turned off.
- Access through the Max Trans Archive Access permission set.
- Two things Max Trans switched off after its data existed would block reloading it: the "RFP Pending" Pause Reason
  (inactive, still on 10 leads) and the Standard Lead Duplicate Rule (on; the Southern Pine reset leads are
  duplicates by design). The restore loads with them relaxed, then puts both back exactly as built.
- A scratch account in the old org ("TEST DELETE", no legacy key) is not loaded.

## Known differences from the original

- **Lead Priority badge:** its images never existed in the old org, so it shows Hot/Warm/Cool as text.
- **Quote header:** Max Trans set Quote's header org-wide; it's left alone here so other demos' quotes keep theirs.
- **Created dates:** restored records are created on the load day, so views grouped by created date (Quote Volume
  Over Time) bunch up on that day.
- **Quote line items** (lane details on quote lines) aren't loaded; nothing in the demo showed them.
- **Theme:** deployed but not switched on (one click, above).

## Fidelity check

Compare against the reference screenshots in `archive/max-trans/screens/` (Home, Great Lakes Bar & Steel,
a lead, Unclaimed Leads, the GLBS RFP, the Chicago to Atlanta spot quote, the Sales Overview dashboard).

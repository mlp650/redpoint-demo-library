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

## What the org needs

Spot quotes attach straight to an account, with no opportunity, through the **Account for Quote** field
(`Quote.QuoteAccountId`). Two things decide whether an org has it, and `restore.sh` handles both before it starts:

| What the org may be missing | What the restore does |
|---|---|
| Setup > Quote Settings > **Create Quotes Without a Related Opportunity** is off | Switches it on (`prereq/setting`). Org-wide; it only makes the opportunity optional on a quote |
| The field is not visible to the user (build-sdo) | Deploys and assigns the `Max Trans Quote Account` permission set (`prereq/access`) |

The org can take a minute or two to show the field after that, so the restore waits up to 3 minutes for it. If it
still has not appeared it stops, changing nothing else; run the same command again a few minutes later.

## Restoring into an org that holds another demo

```bash
bash archive/max-trans/restorable/restore.sh <org-alias> --shared
```

The plain restore changes a few things for the whole org, because Max Trans did. `--shared` leaves those alone:

| Org-wide change in a plain restore | With `--shared` |
|---|---|
| Opportunity relabeled "Request for Proposal" | Skipped |
| Lead conversion field mapping replaced with Max Trans's | Skipped; the org keeps its own mapping |
| Standard Quote Line Item layout replaced | Skipped |
| Lead duplicate rule set as Max Trans had it | The org's own rule is switched off for the load, then put back as found |
| Standard Quote layout replaced (quotes with no record type) | Still replaced; the org's version is saved first in `.tmp/restore/max-trans/before` |
| Lead Source, Opportunity Stage, Quote Status | Add-only, as always |

The Max Trans records still land in the same org as the other demo's, so reports, dashboards, Home components and
Maps layers that are not filtered to the other demo's record types will pick them up. To take them out again:

```bash
node archive/max-trans/restorable/data/unload.js <org-alias>
```

It deletes only records on the Max Trans record types, the `MT-QUO` spot quotes, McLeod Orders, and their tasks
and events. The app, fields and pages stay; they are not visible outside the Max Trans Sales app.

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

## Added Nov 23, 2026

- **RFP page** (`Max_Trans_RFP_Page`): demo-org's own opportunity page wasn't captured, so a restore opened RFPs on the
  SDO's busy page. Rebuilt from the demo: header (Amount, Close Date, Bid Due Date), stage path, one "Opportunity
  Summary" section, Related, Activity. Built by `tools/demo-builder/max-trans-rfp-page/build.py`.
- **Path order in a shared org:** Opportunity Stage and Quote Status keep Max Trans's order (RFP Identified, RFP
  Received, Bid Preparation, Submitted; Sent, Countered, Accepted, Rejected). Only Max Trans's own open values move,
  next to the anchor value (RFP Received / Accepted), so other demos' paths keep their order (`merge-values.js`).
- **Reports limited to Max Trans records:** in demo-org every lead, RFP and quote was Max Trans's, so eight dashboard
  reports had no record type filter (two had it captured blank). In a shared org they counted every demo's records.
  They now filter on the Max Trans record types (`tools/demo-builder/max-trans-report-scope/build.py`). Quote Volume
  Over Time is left as is: its report type has no account record type to filter on.

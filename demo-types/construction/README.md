# Construction demo type

**The story:** a commercial builder that loses projects in the cracks and can't tell whether it can staff a job
before chasing it. Projects arrive from Dodge and ConstructConnect, move through go/no-go and bidding to award,
and hand off to Procore. Leadership sees pipeline, team load and win/loss without asking for a spreadsheet.

**Inspired by:** Camosy Construction (pursuit visibility, team planning) and IET (the original construction
skeleton). The as-built Camosy demo lives in `archive/camosy`. This kit is the generic, client-free version.

## Install (under 7 minutes in a fresh SDO, configuration and data)

```bash
sf org login web --alias <org-alias>                                   # once per org
bash demo-types/construction/scripts/install.sh <org-alias>            # validate, deploy, permissions, data
```

Then, once per org: on the Opportunities tab, switch to **Construction Opportunities** and pin it.
Maps is optional: see `maps-setup.md`. The demo walkthrough is in `demo-script.md`.

## What the org needs

- A Salesforce SDO (Quotes enabled; the Quote setup in this kit uses the SDO's Revenue Cloud Quote components).
- Salesforce CLI and Node.js on the computer running the install (see `docs/process.md`).

## What's included

| Area | Components |
|---|---|
| Opportunity | Construction record type, sales process and Path; fields for intake and bidding, team planning, outcome and handoff; layout, record page and compact layout |
| Account / Contact | Construction record types, Organization Type and Construction Role fields, layouts, record pages, Account compact layout |
| Quote | Quote record page, layout, compact layout and status values (SDO components, captured as curated) |
| Home and reporting | Construction Home page, Construction Pipeline Review dashboard, 12 reports, Construction list views |
| Picklists | Construction stages and lead sources added alongside the SDO's own values; contact roles (Owner Representative, Architect, Engineer, Bidder, Awarded Bidder) |
| Access | Construction Access permission set; Construction record types default for System Administrators |
| Demo data | 99 accounts, 416 contacts, 206 opportunities, 230 contact roles, 389 tasks, 85 events. Dates are relative to load day. Demo company: Keystone Ridge Construction |

## Known limits

- Built for SDOs and the System Administrator profile. The Account header uses an SDO field (Days Since Activity), and
  the Quote pieces are the SDO's own components, so this kit is not meant for non-SDO orgs.
- The Quote layout, compact layout and status values are org-wide (Quote has no Construction record type), so
  installing this kit changes Quote for the whole org.
- Not included on purpose: the automated new-project intake notification (to be rebuilt generically), Easy Gantt
  team schedule (in the Camosy archive), Maps layers (manual, `maps-setup.md`).

## Maintaining the kit

- Curate in the build SDO, then `bash demo-types/construction/scripts/capture.sh` and commit.
- Anything new you create must be added to `manifest/package.xml` before it can be captured.
- Reset demo data: `node demo-types/construction/data/load.js <org-alias> --reset`, then load again.

# Construction demo type

**The story:** a commercial builder that loses projects in the cracks and can't tell whether it can staff a job
before chasing it. Projects arrive from Dodge and ConstructConnect, move through go/no-go and bidding to award,
and hand off to Procore. Leadership sees pipeline, team load and win/loss without asking for a spreadsheet.

**Inspired by:** Camosy Construction (pursuit visibility, team planning) and IET (the original construction
skeleton). The as-built Camosy demo lives in `archive/camosy`. This kit is the generic, client-free version.

## Install (under 7 minutes in a fresh SDO, configuration and data)

```bash
sf org login web --alias <org-alias>                                   # once per org
bash scripts/install.sh demo-types/construction <org-alias>  # validate, deploy, permissions, data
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
| Quote | Construction Quote record type with its own layout, record page (built on the SDO's Revenue Cloud quote components) and compact layout; quote status values; 11 bid items (lump-sum trade packages) in the standard price book |
| Home and reporting | Construction Home page, Construction Pipeline Review dashboard, 12 reports, Construction list views |
| Picklists | Construction stages and lead sources added alongside the SDO's own values; contact roles (Owner Representative, Architect, Engineer, Bidder, Awarded Bidder) |
| Access | Construction Access permission set (including quotes and the Construction Quote record type); Construction record types default for System Administrators |
| Demo data | 99 accounts, 416 contacts, 206 opportunities, 230 contact roles, 389 tasks, 85 events, 116 quotes with 1,276 line items. Every bid that went out has a quote priced to the opportunity and broken into trade packages: Presented for submitted bids, Accepted for awarded, Denied for lost, Draft for bids being estimated and due within 45 days; one in five submitted or awarded bids has a Version 1 that was value-engineered down to Version 2. The hero has no quote, so one can be created live. Dates are relative to load day. Demo company: Keystone Ridge Construction |

## Known limits

- Built for SDOs and the System Administrator profile. The Account header uses an SDO field (Days Since Activity), and
  the quote page uses the SDO's Revenue Cloud components, so this kit is not meant for non-SDO orgs.
- Quote status values are an org-wide list; Construction adds its values without removing any.
- New quotes created by hand open on the record type picker: pick Construction Quote.
- Not included on purpose: the automated new-project intake notification (to be rebuilt generically), Easy Gantt
  team schedule (in the Camosy archive), Maps layers (manual, `maps-setup.md`).

## Maintaining the kit

- Curate in the build SDO, then `bash scripts/capture.sh demo-types/construction` and commit.
- Anything new you create must be added to `manifest/package.xml` before it can be captured.
- Reset demo data: `node scripts/load.js demo-types/construction <org-alias> --reset`, then load again.

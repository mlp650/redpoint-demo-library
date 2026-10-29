# RedPoint Demo Library

Reusable Salesforce demo types for RedPoint pre-sales. Each demo type installs into an SDO with one command.

## Catalog

| Demo type | What it shows | Inspired by | Status |
|---|---|---|---|
| Construction | Project intake from Dodge/ConstructConnect, go/no-go and bidding, award and Procore handoff, PM and superintendent team planning, pipeline dashboard | Camosy, IET | Built; fresh-SDO test pending |
| Logistics | Lead pool, spot quotes, RFPs, TMS order and margin history | Max Trans | Not started |
| Residential Contractor | Inquiry, site visit, proposal versions and handoff, with the Maps check-in | Honc | Not started |
| Commercial Services | Building-centric selling, lease triggers, Closed Won to Work Order in FSL | ExServ | Not started |

## Install a demo type

```bash
sf org login web --alias <org-alias>
bash demo-types/<type>/scripts/install.sh <org-alias>
```

## Folders

- `docs/` - the process, conventions and lessons learned (`docs/process.md`)
- `foundation/` - the RPDemo Key fields every demo type uses
- `demo-types/` - one folder per demo type, each with its own README and demo script
- `archive/` - past client demos exactly as built, never edited

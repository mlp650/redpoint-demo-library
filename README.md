# RedPoint Demo Library

Reusable Salesforce demo types for RedPoint pre-sales. Each demo type installs into an SDO with one command.

## Catalog

| Demo type | What it shows | Inspired by | Status |
|---|---|---|---|
| Construction | Project intake from Dodge/ConstructConnect, go/no-go and bidding, award and Procore handoff, PM and superintendent team planning, pipeline dashboard | Camosy, IET | Ready. Tested in a fresh SDO: installs in under 7 minutes |
| Logistics | Prospect pool with lead scoring, spot quotes with no opportunity behind them, RFPs with bid deadlines, TMS order and margin history | Max Trans | Built by harvest from `archive/max-trans`. Installed in build-sdo (Nov 17); fresh-SDO test pending |
| Residential Contractor | Inquiry, site visit, proposal versions and handoff, with the Maps check-in | Honc | Installed in build-sdo Nov 19 |
| Commercial Services | Buildings, tenants and leases; property managers and owners on every building; Closed Won to a Field Service work order with the building's details; crew checklist with escalation | ExServ | Built by harvest from `archive/exserv` (Nov 19). Installed in build-sdo Nov 19; Marc's review pending |
| Fuel Distribution | Customer tanks running low, scheduled and missed deliveries, supply deals | Walthall Oil discovery | Ready. Designed from scratch, no source org |
| Manufacturing | Purchase history across ERPs, customer grade, lab feasibility for new products, margin per lb on quotes | MFG Chemical | Built by harvest from `prospects/mfg-chemical`. Not yet installed in a fresh SDO |

## Archive

| Demo | As built | Restorable |
|---|---|---|
| Camosy | Captured (configuration and data) | Yes: `bash archive/camosy/restorable/restore.sh <org>` |
| Max Trans | Captured (configuration, data, reference screenshots) | Yes: `bash archive/max-trans/restorable/restore.sh <org>`. Restored into `test-sdo` and `build-sdo` |
| Honc | Captured (configuration, data, reference screens) | Yes: see `archive/honc/restorable/README.md` |
| ExServ | Captured Nov 19 (configuration, data, the BluePeak proposal PDF, and its Maps area in `demo-org`) | Yes: `bash scripts/install.sh archive/exserv/restorable <org>`. Validated against build-sdo Nov 20 |
| Anchor | Captured Nov 19 with ExServ (same org) | Yes: `bash scripts/install.sh archive/anchor/restorable <org>`. Installed in build-sdo Nov 20 (dashboard table is a hand add, see its README) |

## Prospect demos

| Demo | What it is | Status |
|---|---|---|
| MFG Chemical (`prospects/mfg-chemical`) | Specialty chemical manufacturer selling across three ERPs. Built from a recipe with generated data | Captured as shown from `mfg-sdo`. Installs with `bash scripts/install.sh prospects/mfg-chemical <org>` |
| MFG Chemical Maps kit (`prospects/mfg-maps-mobile`) | Just enough of MFG Chemical to run the Maps story in a shared org | Installed in `demo-org` |

## Install a demo type

```bash
sf org login web --alias <org-alias>
bash scripts/install.sh demo-types/<type> <org-alias>
```

## Folders

- `scripts/` - the shared installer, capture script and data loader, used by every demo folder
- `docs/` - `process.md` (how a demo type is built, snags and fixes, archive restore checklist) and `conventions.md`
- `foundation/` - the RPDemo Key fields every demo type uses
- `demo-types/` - one folder per demo type, each with its own README, demo script and installer
- `prospects/` - demos built for a specific prospect (their name and language stay in), harvested into demo types afterwards
- `tools/` - generators used to build demo files; the seed of the shared demo-builder skill
- `archive/` - past client demos exactly as built, plus restorable copies where they exist

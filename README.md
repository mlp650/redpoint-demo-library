# RedPoint Demo Library

Reusable Salesforce demo types for RedPoint pre-sales. Each demo type installs into an SDO with one command.

## Catalog

| Demo type | What it shows | Inspired by | Status |
|---|---|---|---|
| Construction | Project intake from Dodge/ConstructConnect, go/no-go and bidding, bid quotes broken into trade packages, award and Procore handoff, PM and superintendent team planning, pipeline dashboard | Camosy, IET | Ready. Tested in a fresh SDO: installs in under 7 minutes |
| Logistics | Prospect pool with lead scoring, spot quotes with no opportunity behind them, RFPs with bid deadlines, TMS order and margin history | Max Trans | Built by harvest from `archive/max-trans`. Installed in build-sdo (Nov 17); fresh-SDO test pending |
| Residential Contractor | Inquiry, site visit, proposal versions and handoff, with the Maps check-in | Honc | Installed in build-sdo Nov 19 |
| Commercial Services | Buildings, tenants and leases; property managers and owners on every building; Closed Won to a Field Service work order with the building's details; crew checklist with escalation | ExServ | Built by harvest from `archive/exserv` (Nov 19). Installed in build-sdo Nov 19; Marc's review pending |
| Fuel Distribution | Customer tanks running low, scheduled and missed deliveries, supply deals | Walthall Oil discovery | Ready. Designed from scratch, no source org |
| Manufacturing | Purchase history across ERPs, customer grade, lab feasibility for new products, margin per lb on quotes | MFG Chemical | Built by harvest from `archive/mfg-chemical/restorable`. Not yet installed in a fresh SDO |

## Archive

| Demo | As built | Restorable |
|---|---|---|
| Camosy | Captured (configuration and data) | Yes: `bash archive/camosy/restorable/restore.sh <org>` |
| Max Trans | Captured (configuration, data, reference screenshots) | Yes: `bash archive/max-trans/restorable/restore.sh <org>`. Restored into `test-sdo` and `build-sdo` |
| Honc | Captured (configuration, data, reference screens) | Yes: see `archive/honc/restorable/README.md` |
| ExServ | Captured Nov 19 (configuration, data, the BluePeak proposal PDF, and its Maps area in `demo-org`) | Yes: `bash scripts/install.sh archive/exserv/restorable <org>`. Validated against build-sdo Nov 20 |
| Anchor | Captured Nov 19 with ExServ (same org) | Yes: `bash scripts/install.sh archive/anchor/restorable <org>`. Installed in build-sdo Nov 20 (dashboard table is a hand add, see its README) |
| MFG Chemical | Captured as shown from `mfg-sdo` (built from a recipe, so the capture installs as is), plus a Maps kit for `demo-org` | Yes: `bash scripts/install.sh archive/mfg-chemical/restorable <org>`, in an org without the Manufacturing demo type (they can't share one). Maps kit: `archive/mfg-chemical/maps-kit` |
| Heiman Fire | Built from a recipe (Nov 23) for a Salesforce Maps demo: fire departments, Sage order history, station visits and the check-out handoff to sales support | Built, not yet installed: `bash scripts/install.sh archive/heiman-fire/restorable <org>`, then `maps-setup.md` |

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
- `tools/` - generators used to build demo files; the seed of the shared demo-builder skill
- `archive/` - past client demos exactly as built, each with a restorable copy

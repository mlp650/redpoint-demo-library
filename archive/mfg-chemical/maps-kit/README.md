# MFG Chemical Maps kit (mobile Maps demo)

Just enough of the MFG Chemical demo to run the Maps story in the Max Trans org (`demo-org`), where mobile Maps works.
Same accounts, prospects and open deals as `archive/mfg-chemical/restorable`, with the tooltip values stamped as plain fields.
It changes nothing shared: no profile, record type defaults, page layouts or org-wide picklists. Records use the org's
existing Business Account, SDO Lead and New Opportunity record types and are told apart by `RPDemo Key` starting `mfg-`.

```bash
bash scripts/install.sh archive/mfg-chemical/maps-kit demo-org
node scripts/load.js archive/mfg-chemical/maps-kit demo-org --reset   # remove the kit's records
```

## Layers (built by hand in Maps)

Filter every layer on **RPDemo Key starts with mfg-** and owner **All records**.

| Layer | Base object | Color by | Tooltip fields |
|---|---|---|---|
| MFG Customers by Grade | Account | MFG Customer Grade (A green, B blue, C orange, D red) | MFG Customer Grade, MFG Score, MFG Last Order, MFG Buying Trend, MFG Margin vs Target, MFG Divisions, Account Owner, Phone |
| MFG Prospects | Lead | Lead Status (New gray, Working yellow, Qualified green) | Company, Name, Title, MFG Lead Source, MFG Division of Interest, MFG Product Interest, Phone |
| MFG Open Deals | Opportunity | MFG Deal Type (Existing Product blue, New Product purple) | Opportunity Name, MFG Deal Type, MFG Stage, MFG Est. Annual Volume (lbs), Close Date, MFG Days in Feasibility |

## Route: "Thursday – Dalton visits"

1. 8:30 AM Oak Hollow Metalworking Fluids, Chattanooga (D, gone quiet)
2. 10:30 AM Ridgeway Coatings, Dalton (the hero)
3. 1:30 PM Greenway Minerals, Dalton (C, quick check-in)
4. 3:00 PM Granite Water Services, Dalton (ZoomInfo prospect)

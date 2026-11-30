# Conventions

These rules are for **demo types**, the generic demos anyone can show. A demo built for a specific client uses the
client's real name throughout and is saved to the repo as an archive. Client demos still follow the naming, keys,
picklist and access rules.

| Rule | Detail |
|---|---|
| Naming | Everything we create gets `RPDemo` after the name in its API name (`Bid_Due_Date_RPDemo__c`, `Construction_RPDemo`). Labels stay plain. "(RPDemo)" is allowed only on Setup-only names (permission sets, record page names, Path names). |
| App | One per demo type, labelled with the type's plain name (Construction, Fuel Distribution, Commercial Services). No "RedPoint" in front. Client demos are named for the client. |
| Standard objects | Opportunity stays Opportunity. No Project/Pursuit/RFP relabels; relabeling is a per-audience customization. |
| Client names | Demo types only: never in the org (API names, labels, data, descriptions); name the inspiring client in the README's "Inspired by". Client demos and archives use the client's name. |
| Record types | Each demo type has its own record types on the objects it uses, with its own layout, Lightning record page and compact layout assigned to them. |
| Picklists | Add-only. Stage, Lead Source and other standard lists are deployed as the SDO's full list plus ours. Deactivating values happens in Setup and is captured. |
| SDO components | Don't modify them. A demo type that needs one changed ships its own copy under its own name, assigned to its own record type. |
| Access | One permission set per demo type (`<Type>_Access_RPDemo`) covering its fields, record types, app and the foundation keys. The Admin profile file carries only layout assignments and record type defaults. |
| Keys | `RPDemo_Key__c` on every loaded object; values `<type>-0001`. Activities use it as plain text. |
| Data | Dates stored relative to load day (`D+14`); relationships stored as keys; no org IDs in files. In demo types, real people and companies appear only as background, never as hero records. |
| Folders | Reports and dashboards live in shared folders named after the demo type. |
| Orgs | `build-sdo` is the workshop; fresh SDOs are for install tests and demos. Check the target username every time. |
| Commits | `<Demo type>: what changed` |

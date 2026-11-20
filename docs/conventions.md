# Conventions

| Rule | Detail |
|---|---|
| Naming | Everything we create gets `RPDemo` after the name in its API name (`Bid_Due_Date_RPDemo__c`, `Construction_RPDemo`). Labels stay plain. "(RPDemo)" is allowed only on Setup-only names (permission sets, record page names, Path names). |
| App | One per demo type, labelled with the type's plain name (Construction, Fuel Distribution, Commercial Services). No "RedPoint" and no client names. |
| Standard objects | Opportunity stays Opportunity. No Project/Pursuit/RFP relabels; relabeling is a per-audience customization. |
| Client names | Never in the org: not in API names, labels, data or descriptions. Allowed in docs (README "Inspired by"). |
| Record types | Each demo type has its own record types on the objects it uses, with its own layout, Lightning record page and compact layout assigned to them. |
| Picklists | Add-only. Stage, Lead Source and other standard lists are deployed as the SDO's full list plus ours. Deactivating values happens in Setup and is captured. |
| SDO components | Don't modify them. A demo type that needs one changed ships its own copy under its own name, assigned to its own record type. |
| Access | One permission set per demo type (`<Type>_Access_RPDemo`) covering its fields, record types, app and the foundation keys. The Admin profile file carries only layout assignments and record type defaults. |
| Keys | `RPDemo_Key__c` on every loaded object; values `<type>-0001`. Activities use it as plain text. |
| Data | Dates stored relative to load day (`D+14`); relationships stored as keys; no org IDs in files. Real people and companies only as background, never as hero records. |
| Folders | Reports and dashboards live in shared folders named after the demo type. |
| Orgs | `build-sdo` is the workshop; fresh SDOs are for install tests and demos. Check the target username every time. |
| Commits | `<Demo type>: what changed` |

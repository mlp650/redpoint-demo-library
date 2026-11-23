# Camosy (archive)

Camosy Construction, a Wisconsin/Illinois general contractor. Two demos built Sept-Oct 2026 in the IET SDO
(`marc@sdo.iet`): v1 pursuit tracking (presented and rejected), v2 PM/superintendent team planning with Easy Gantt.

## What's here

| Folder | Contents |
|---|---|
| `force-app/` | Configuration exactly as built (79 of 80 components; the dashboard could not be retrieved) |
| `data/` | Export of the Camosy records: 99 accounts, 416 contacts, 206 opportunities, 230 contact roles, tasks, events |
| `restorable/` | A copy that deploys into a fresh SDO in one command, with its own app and 5 sample records |

The data export contains real Camosy staff names (contacts, activities, PM and superintendent fields). Those stay in
this archive and are never loaded; the restorable copy loads only the accounts (public bodies) and pursuits.

## Not captured as configuration

- **Camosy Pipeline Review dashboard:** Salesforce refused to retrieve it ("private folder"). The Construction
  demo's Construction Pipeline Review is the rebuilt equivalent.
- **Easy Gantt:** AppExchange package, installed in the Camosy SDO. Reinstall from AppExchange; the Gantt helper
  fields and Team Schedule page are in `force-app/`.
- **Maps layers (v1, later dropped):** Site Visits for Estimating, Relationships by Organization Type, Won Work,
  Project Location, Active Pursuits, crews on site. Maps configuration is data in the Maps package.

## Org-wide changes Camosy made to its SDO

Stage and Lead Source lists were replaced (the SDO's values, including Closed Won, were removed; Awarded took its
place), which also wiped Kubota's stages. Opportunity sharing changed from Private to Read/Write. The default
Opportunity record page, compact layout and "All Opportunities" list view were repointed. The SDO's Winning
Competitor field was converted from picklist to text. None of these are reapplied by the restorable copy.

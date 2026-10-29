# Construction v2 (built on the deployed v1)

## Metadata
- Naming: Opportunity wording everywhere (record page "Construction Opportunity (RPDemo)", layout section
  "Opportunity Information", lookup related-list labels, Path guidance). Report labels renamed; report API
  names unchanged so no delete/recreate is needed.
- Reports: Upcoming Bids uses a rolling next-30-days bid due date; New Opportunities uses created in last
  30 days; Win/Loss counts Awarded + Closed Lost (zero-probability rows included); No Activity 30+ Days filter
  logic fixed (1 AND 2 AND (3 OR 4)) and no longer limited to the current fiscal year; Pipeline by State no
  longer limited to IL/WI; PM Workload and Superintendent Schedule show everyone, not just the running user.
- Layouts: RPDemo Key removed from all three layouts (internal field).
- Foundation: RPDemo Key on Activity (plain text, used to reset demo tasks and events); access added to the
  Construction permission set.
- Admin profile: Construction is the default record type for Account, Contact and Opportunity.
- List views: Construction Accounts, Construction Contacts, Construction Opportunities (record type filtered).

## Data (demo-types/construction/data)
- Harvested from the Camosy archive, made generic: demo company is Keystone Ridge Construction; the 11 real
  Camosy staff are replaced with fictional PMs and superintendents; client-specific and Kantiv text removed.
- 99 accounts, 416 contacts, 206 opportunities, 230 contact roles, 389 tasks, 85 events.
- Dates are stored relative to load day (anchor 2026-10-20), so the demo is always current.
- Hero: "Village of Pleasant Prairie - Village Hall Renovation" (construction-0144), at Go / No Go with a
  PM and superintendent assigned.
- Load: node demo-types/construction/data/load.js <org> [--check | --reset]

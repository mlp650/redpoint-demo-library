# Sources and verification boundary

Approved scope: user's uploaded Claude transcript, keep/cut table and the three
approved design points (per-demo permission set, complete value lists, minimal
Admin assignments). Dashboard remains a later manual rebuild.

Repository inspected: https://github.com/mlp650/redpoint-demo-library
Tree: 528d579faa679d5ea9c987f86489fb57bc6a06d0
Metadata sources: archive/camosy/force-app/objects/*/fields,
Opportunity record type and business process, Construction Path, Opportunity
layout, Opportunity record page, report-folder definition and all 12 archived
report definitions. Source files in the repository are not modified.

Fresh-SDO source: supplied build-sdo-baseline.zip, API 68.0, containing the current
OpportunityStage and LeadSource StandardValueSets. Its values are embedded in the
merged lists and copied into non-deployable baseline/*.baseline.xml files.

New authoring: generic layouts/record pages/app and access metadata implementing
the approved scope, renamed retained field definitions, renamed report copies,
foundation key field definitions, manifest, local checks and CLI wrappers.

Official command references:
https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_project_deploy_start.html
https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_project_retrieve_start.html
https://developer.salesforce.com/docs/platform/caf-dev/guide/caf-dev-manage.html

Verification: local well-formed XML, component inventory, retained-field coverage,
reference consistency, excluded-component scan, and supplied-baseline preservation.
No Salesforce login, deployment, data load or live schema validation was performed
from this workspace. A successful `build-sdo` dry run is required next.

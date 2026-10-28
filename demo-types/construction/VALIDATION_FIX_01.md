# Construction validation fix 01

This patch addresses the five component errors reported by the first build-sdo
validation. It is a local file correction, not a Salesforce deployment.

## Five changed metadata files

- Three Lightning record pages: force:recordDetail is corrected to force:detailPanel.
  Page regions, tabs, identifiers, related lists, and Path are otherwise unchanged.
- Contact-Construction (RPDemo) layout: TASK.WHO_NAME is corrected to TASK.WHAT_NAME
  in both the open activities and activity history related lists. No activity
  related list is removed.
- Admin profile: retain all three layout-to-record-type assignments. Remove the
  three duplicate recordTypeVisibilities entries (each specified default=false).
  Construction_Access_RPDemo already grants visibility to all three Construction
  record types and is unchanged. The deployment still uses the small Admin
  profile for layout assignments and the existing permission set for access.
  This patch does not specify a new profile default record type. It does not
  replace automatic layout assignment with manual setup.

## Unchanged

Fields, record types, reports, sales process, Path, app, permission set, stage
and Lead Source lists, foundation components, manifest, and deployment scripts.
No archive, .git, or sfdx-project.json files are included.
The target remains build-sdo. Data loading and dashboard curation are not part
of this patch.

## Apply and validate

Save Construction_RPDemo_Validation_Fix_01.zip in Downloads, then in Git Bash:

    cd ~/redpoint-demo-library
    unzip -o "$HOME/Downloads/Construction_RPDemo_Validation_Fix_01.zip" -d .
    bash demo-types/construction/scripts/validate.sh

The existing validation script uses --dry-run and does not save the metadata
configuration to the org. Stop if extraction fails. Do not deploy, commit, or
push until the validation result has been reviewed.

## Verification boundary

The revised files parse as XML. The local checks confirm that only the five
specified metadata files changed, that the three Admin layout assignments are
retained, and that the permission set still grants all three record types.
These are local checks, not a successful Salesforce validation. Revalidation
against build-sdo is required and can reveal additional errors.
The original LOCAL_CHECKS.json and PACKAGE_SHA256.json describe the initial
package; the patch manifest records hashes of the five revised files.

## Reference material

Salesforce LWC Recipes uses force:detailPanel for its Contact record page:
https://raw.githubusercontent.com/trailheadapps/lwc-recipes/main/force-app/main/default/flexipages/Contact_Record_Page.flexipage-meta.xml

Its Contact layout uses TASK.WHAT_NAME in open activities and history:
https://raw.githubusercontent.com/trailheadapps/lwc-recipes/main/force-app/main/default/layouts/Contact-Contact%20Layout.layout-meta.xml

Salesforce documents record type access through permission sets and layout
assignment through profiles:
https://help.salesforce.com/s/articleView?id=sf.permissions_record_type_access.htm&language=en_US&type=5

Salesforce CLI --dry-run validates without saving to the org:
https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_project_deploy_start.html

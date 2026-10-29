# Build SDO checks

## Before / during first validation

The ZIP's XML and internal references were checked locally, not against Salesforce.
The `validate.sh` script performs the first target-org check without applying changes.

The approved Project Address remains an Address field. If validation reports that
custom address fields are unavailable, review Setup > User Interface > Use custom
address fields and Salesforce's prerequisites. Enabling this feature cannot be
undone; this package deliberately does not silently enable it.

The Construction Path requires Path Settings to be enabled in the target org.
The package does not change org-wide Path settings. Let validation identify any
prerequisite instead of enabling unrelated features.

## After successful metadata deployment

- Open the Construction (RPDemo) app.
- Confirm the Construction Access (RPDemo) permission set was assigned.
- Check Admin layout assignments for the three new Construction record types.
- Check the three record pages inside the Construction app for those record types.
- Check the Construction Path contains the nine Construction stages in order.
- Confirm existing SDO record types, stage definitions and layouts still work.
- Opportunity keeps its standard name (no Project relabel). Maps configuration and branding stay in the
  agreed curation/manual setup stage. This package does not change them globally.
- Do not judge empty reports as a load failure: this package has not loaded data.
- Review report date/filter observations in CURATION_NOTES.md before demo use.
- Rebuild the dashboard using the original screenshots at the agreed later step.

## Capture the curated demo

`retrieve-curated.sh` downloads the manifest-selected metadata to a staging ZIP
outside the repository. Review that snapshot, especially the returned Admin
profile and shared value sets, before merging changes into the kit. Separately
export and update the portable seed dataset. Rebuild/capture the dashboard before
adding its exact API name to the kit manifest. Never deploy the entire SDO or the
original client archive as the reusable kit.

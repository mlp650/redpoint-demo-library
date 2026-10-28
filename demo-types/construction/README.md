# Construction (RPDemo)

Metadata build prepared from the approved Claude keep/cut list and the Camosy
archive in mlp650/redpoint-demo-library (tree 528d579faa679d5ea9c987f86489fb57bc6a06d0).
Target for the first validation: build-sdo.

## Scope of this delivery

This is the metadata build and first validation package, not the completed,
data-loaded demo. Includes the retained fields, foundation keys, full merged
Stage/Lead Source lists, three Construction record types, sales process, Path,
three layouts, three record pages, Construction app, Construction Access
permission set, the approved minimal Admin assignments and 12 reports.

The source archive is not changed or included in the deployment manifest.
Existing sfdx-project.json and packageDirectories are not replaced.

## Immediate next step

From the repository root, run:

```bash
bash demo-types/construction/scripts/validate.sh
```

This uses `sf project deploy start --dry-run` with the explicit kit manifest and
build-sdo alias. It saves console output to logs/validation.txt. Salesforce's
successful server-side validation is still required; local XML/reference checks
are not an org validation.

If the command is still running when its wait period expires, use the job ID
with `sf project deploy report --target-org build-sdo --job-id JOB_ID --wait 20`.
Do not repeatedly resubmit the same job.

## After validation succeeds and the result is reviewed

```bash
bash demo-types/construction/scripts/deploy.sh --apply
```

This applies metadata and assigns Construction_Access_RPDemo to the authenticated
build-sdo user. The script does not load records, commit files, push to GitHub,
change the default CLI org, or apply destructive changes. A minimal Admin profile
is included because that was explicitly approved; this is not a promise that all
profile deployments are harmless.

## Before committing

Review `git diff` and `git status`. Stage the foundation and Construction files
only; do not include authentication files or an unrestricted org/profile export.
No automatic git commit or push is performed by these scripts.

## Baseline behavior

All six current build-sdo stage definitions are preserved, including colors,
probabilities and forecasting properties. Seven construction stages are added.
Construction's nine-stage business process uses the archived order. Both the
original SDO order and the Construction order are preserved in the merged list.
Qualification remains at 20% (the archive has 30%); it is not overwritten.
All ten existing Lead Sources are preserved; seven archived values are added.
See BASELINE_MERGE.json and baseline/build-sdo for the supplied snapshot.

## Naming and access

Custom demo fields use `_RPDemo__c` and labels end with `(RPDemo)`.
Foundation keys retain the existing repository convention `RPDemo_Key__c`.
Construction_RPDemo is the developer name of each of the three record types.
The permission set is Construction_Access_RPDemo. No shared permission set.
App record-page assignments target Admin and the new record types, inside the
new Construction app. No org-wide record-page or default-record-type change.

## Remaining agreed steps

After the first metadata deployment: load the portable dataset with SFDMU;
curate the demo in build-sdo; rebuild the dashboard from the reports/screenshots;
retrieve the selected finished metadata and export curated data; review and
commit/push the changes; test reusability in the second compatible fresh SDO.
Seed CSVs, an SFDMU load configuration and a completed dashboard are NOT supplied
in this metadata-only delivery. The preserved source data remains in archive/camosy/data.

See CURATION_NOTES.md for retained source-report issues and MANUAL_STEPS.md for
feature checks and UI verification. No additional business scope is introduced.

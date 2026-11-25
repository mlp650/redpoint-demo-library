# Building a demo type: the process

Proven on Construction (Oct 2026). Follow it for every new demo type.

## One-time setup per computer

- Git Bash, the Salesforce CLI (`sf --version`) and Node.js (`node --version`). If `node` isn't found, install the
  LTS version from nodejs.org and reopen Git Bash.
- The repo cloned to `~/redpoint-demo-library`.
- Orgs connected with `sf org login web --alias <alias>`. If an org's old address stops resolving, log in again
  without `--instance-url` and let Salesforce find it from the username.

## The steps

1. **Snapshot the source org** with the shared snapshot manifest, and compare it against the vanilla SDO snapshot.
   Identical = came with the SDO; only in the source = built by us; different = modified by us.
2. **Archive** the demo as built (`archive/<demo>`): configuration by named manifest, plus a data export.
3. **Decide the scope:** keep/cut list for the demo type. No client names, no client-specific automation.
4. **Build the demo-type files** in `demo-types/<type>`, following the conventions (`RPDemo` after the name in API
   names, plain labels, Opportunity stays Opportunity, stages and picklists add-only).
5. **Validate and deploy to the build SDO** with the installer. Fix what the dry run reports.
6. **Load the data** (dates relative to load day, keys instead of Ids).
7. **Curate in the build SDO**, then capture with `bash scripts/capture.sh <demo-folder>`. Anything new goes into the manifest first.
8. **Test in a fresh SDO:** one install command, walk the demo script, time it. Anything that needs a manual fix
   goes back into the kit.
9. **Document:** README (story, inspired by, what the org needs), demo script, maps notes, catalog row.

## Snags we hit, and the fixes

| Snag | Fix |
|---|---|
| Git Bash: `>` or `<` inside a command argument is treated as a file redirect by Windows | Put SOQL in a file and use `--file`. Never type placeholders like `<name>` into commands. |
| Pasted block's last line doesn't run | Press Enter once more after every paste. |
| `fetch failed` during a long retrieve | A dropped connection. Delete the partial folder and rerun. |
| Wildcard `CustomObject: *` misses Account, Opportunity and other standard objects | Name standard objects explicitly in manifests. |
| Reports/dashboards in private folders can't be retrieved | Save them in a shared folder first. One old Camosy dashboard never retrieved at all; rebuild instead. |
| Folder internal names differ from labels (`ConstructionDashboards`, not `Construction_Dashboards`) | Query the Folder object for DeveloperName. |
| Dashboards store the running user's login | The installer swaps in the target org's user automatically. |
| The installer's temporary backup inside a package folder broke the deploy | Keep temporary files outside `demo-types/` and `foundation/`. |
| Bulk loads: Windows needs CRLF line endings | The loader writes the right line endings per platform. |
| Some SDOs have state/country picklists, some don't | The loader adapts columns to whatever fields the org has. |
| Activity fields need permissions on Task and Event separately | Grant `Task.X` and `Event.X` in the permission set. |
| Browser renames repeat downloads (`load (1).js`) | Give each delivered file a unique name, or copy the newest match. |
| `validate.sh` reported failure on a successful dry run | Judge success by `Status: Succeeded` in the output, not the exit code. |
| Retrieved Admin profile includes every system permission and login IP range | `capture.sh` trims it to layout assignments and record type defaults. Never deploy a full profile. |
| "(RPDemo)" ended up in field labels | Suffix goes in API names only; labels stay plain. |
| Highlights Panel looks empty in App Builder | Normal. Its fields come from the compact layout, so give each demo type its own compact layout. |
| Deactivating a picklist value leaves it in report filters and data | Clean the reports and remap the data in the same change. |

## Archive restore checklist

Archives are as-built and won't deploy into a fresh SDO unchanged. Convert the archive to a deployable copy
(`sf project convert source --root-dir archive/<demo>/force-app --output-dir <copy>`), dry-run it, and expect:

| Leftover | Fix |
|---|---|
| Report/dashboard folders shared to the old org's user | Remove user-specific folder shares |
| Other demos built in the same org (Kubota in Camosy) | Strip their fields from layouts, record-type filters from reports, page assignments from apps |
| Fields from an older SDO template or its packages | Remove them from layouts, record types and report types |
| Managed package components (Easy Gantt) | Remove the component, or install the package first |
| Custom objects not in the archive (Contractor__c) | Remove their related lists |
| Pages that embed an unretrievable dashboard | Leave the page out |
| Standard value sets (stages, lead sources) | Leave out; they replace the target org's lists |
| No field access in the archive | Add a permission set and layout assignments |
| Unused custom report types | Leave them out rather than chase fields one by one |

Save the result as `archive/<demo>/restorable` with a `restore.sh`. The as-built archive is never edited.

## More lessons (Oct 29)

| Snag | Fix |
|---|---|
| A record-triggered flow with an org-specific ID blocked every new opportunity in the target org | Restorable archives ship automation inactive; turn flows on only after checking them |
| `sf org login web` silently attached a new alias to the org the browser was already logged into | Log into new orgs in a private/incognito window, then confirm with `sf org list` |
| A deploy went to the wrong org | Read the "Target Org" / "installing as" username line before trusting any result |
| Bulk loads reported "sent" while every record failed | Loaders print ok/failed counts and Salesforce's error per record |
| A repeat download got saved under a new name and the old file was used | Check with `ls -lt ~/Downloads/<name>*` before copying |

## Shared scripts (Oct 30)

One installer, capture script and loader serve every demo folder. Each folder supplies its own settings:

| File | Holds |
|---|---|
| `demo.json` | Display name, build org, permission sets to assign, post-install clicks |
| `manifest/package.xml` | Everything the installer deploys and `capture.sh` retrieves |
| `data/load-plan.json` | Key prefix, load order, record type per step, user aliases, offline checks |

```bash
bash scripts/install.sh <demo-folder> <org-alias> [--skip-data | --validate-only]
bash scripts/capture.sh <demo-folder> [org-alias]
bash scripts/org-inventory.sh <demo-folder> [org-alias]
node scripts/load.js <demo-folder> <org-alias> [--check | --reset]
```

Data file conventions the loader understands: `Field@Object` columns hold RPDemo keys; `WhatId@` holds `Object:key`;
`RecordTypeId@RecordType` holds a record type developer name per row; `OwnerId@User` holds a user alias mapped to a
user's name in `load-plan.json` (anyone not found falls back to the user running the load);
`Pricebook2Id@Pricebook2` accepts `STANDARD`. `--check` runs offline and reports duplicate keys and keys that point
at nothing. Temporary files, logs and the dashboard backup go to `.tmp/` at the repo root, never inside a package folder.

## One demo folder at a time (Nov 16)

Several demo folders ship their own copy of shared components: the Opportunity stage list, Lead Source and the Admin
profile. The Salesforce CLI treats the whole repo as one project, so those copies collided.

| Snag | Fix |
|---|---|
| Installing by manifest from the repo packaged another folder's stage list (the last folder in `sfdx-project.json` won) and a profile merged from every folder | `install.sh` deploys from a staged copy, `.tmp/stage/<demo>`, holding only that demo folder and the foundation |
| A capture wrote the org's stage list and Admin profile over other demo folders' copies | `capture.sh` retrieves into `.tmp/capture/<demo>` and copies into that demo folder only |
| A capture dropped components it couldn't place (global value sets) into `foundation/` | Same fix. The foundation holds the RPDemo key fields and nothing else |
| A full Admin profile (system permissions, login IP ranges, field access) got committed | `trim-profile.js` runs in every capture and again on the staged copy in every install |
| The org spells some file names differently from the repo (`(RPDemo)` comes back as `%28RPDemo%29`; global value sets come back without `__gvs`) | `capture-merge.js` puts each retrieved file over the demo folder's existing file for the same component |
| The CLI reported failure on a retrieve that had succeeded (same as the dry-run snag above) | `capture.sh` judges by `Status: Succeeded` in the saved output, `.tmp/logs/<demo>/capture.txt` |
| Retrieving fields on standard objects also returns each object's definition file (`Account.object-meta.xml`) | `capture-merge.js` leaves those out |
| Installing a second demo type into an SDO replaced the stage list and lead sources, switching off the first demo type's values | `install.sh` reads the org's current lists and adds the demo's values to them (`merge-value-sets.js`), in the staged copy |
| Things built by hand in the org but never added to the manifest are missed by a capture | Run `org-inventory.sh` first; it lists what the org holds so the manifest can be completed |

`--validate-only` runs the installer's dry run and stops: a safe way to check a demo folder against an org.
Never run a full install into an org that has hand edits not yet captured: the install deploys the repo's version over them.

## Harvesting a prospect demo into a demo type (Nov 16)

A prospect demo keeps the prospect's name and language. Once it has been shown and captured, the demo type is made
from it by a scripted rename, not a rebuild, so hand-built pages carry over exactly.

1. Capture the prospect folder as shown (`org-inventory.sh` first, then `capture.sh`) and commit.
2. Agree the keep/cut list: the demo type's name, what replaces the prospect's divisions, product lines and systems.
3. Write the rename rules as a script under `tools/demo-builder/<type>-harvest/` and run it. It writes
   `demo-types/<type>` and fails if a prospect name survives or a renamed API name passes 40 characters.
4. Write the demo type's `README.md`, `demo.json` and `maps-setup.md` by hand. The harvest leaves those alone.
5. `bash scripts/install.sh demo-types/<type> <fresh-sdo> --validate-only`, fix what the dry run finds in the
   harvest script (not in the output), rerun the harvest, repeat until it validates. Then install.
6. From then on the demo type is curated in its own SDO and captured. Do not rerun the harvest over a curated folder.

Things the rename has to handle, learned on Manufacturing: list view labels stop at 40 characters; API names stop
at 40; a formula that joined one-word names breaks on a two-word name; reports that filter on the record key
prefix; component names inside Lightning pages; hand-built fields that never got the `RPDemo` ending.


## Restoring an archive so it looks like the day it was shown (Nov 16)

An archive that restores as a thin sample is not worth keeping. Proven on Max Trans; Camosy's restorable still
has the thin-data gap and should get the same treatment.

1. **Reference screenshots first.** Before anything changes in the source org, screenshot the dashboard, the hero
   lead, account, opportunity and quote, and the main list view. Save them in `archive/<demo>/screens`.
2. **Capture by dependency.** Anything a page, app or report uses goes in, whoever built it. Pages the demo edited
   in place (the SDO's default account, lead and Home pages) are copied under the demo's own name and assigned in
   the demo's app only.
3. **Restore all the data, with dates moved to demo day.** The loader shifts every date by (today - demo day), and
   report date filters move with it. Created-date windows are left open-ended.
4. **Restore into an org that has never held the demo**, open each screenshot next to the same screen, and fix
   every difference that is not on the README's known list. Check the org first:
   `sf org display --target-org <alias>` shows the username and Org Id. A faithful restore looks like the original,
   so the look of the org proves nothing.
5. **An archive is done when it has restored into a fresh SDO.** Same bar as a demo type's acceptance test.

| Snag | Fix |
|---|---|
| A picklist value that was switched off after the data existed (10 leads carried "RFP Pending") | Stage it: deploy the value explicitly active for the load, then redeploy it as built. Leaving `isActive` out does not switch a value back on |
| A duplicate rule blocked rows that were duplicates in the original | Switch the rule off for the load, then put it back |
| A partly failed bulk job printed "0 failed" | The CLI returns an error, not a result, when rows fail. Read the count from its message and end the load with COMPLETE or NOT COMPLETE |
| The restore worked in one org and failed in the next with 8 errors, all from one cause | Spot quotes need Quote Settings > Create Quotes Without a Related Opportunity; with it off the Account for Quote field (`Quote.QuoteAccountId`) does not exist. Switch it on before the dry run |
| The setting was on and the field still was not there | The org hid the field from users. Deploy and assign a small permission set for it, then wait: the field took longer than a few seconds to appear |
| The script reported the field missing when it was there | `sf ... --json \| grep -q` under `set -o pipefail`: grep stops at the first match, the CLI fails on the closed pipe, and the pipeline counts as failed. Read the output into a variable and test that |
| A query typed on the command line returned nothing on Windows | `sf` is a `.cmd` file there and mangles the query. Write it to a file and use `--file`, as the loaders do |
| `git pull` opened a text editor in the middle of a one-line command | Local and remote had both changed. Use `git pull --no-edit` in instructions; to leave the editor, Esc, `:wq`, Enter |
| Restoring into an org that holds another demo changed that demo (Opportunity relabel, lead conversion mapping, quote line layout, duplicate rule) | `restore.sh <org> --shared` skips the org-wide parts and puts the duplicate rule back as that org had it. `data/unload.js` takes the records out again |
| Permission dependencies stopped the deploy one at a time | Read on Account needs Read on Contact. View All or Modify All on a detail object needs the same on its master |
| `!` inside a pasted command in Git Bash | History expansion. Run `set +H` first, or keep `!` out of commands |

## Org preparation and add-only picklists (Nov 16)

Two things a demo folder can now ask the installer for, both first used by Logistics:

| In the demo folder | What the installer does |
|---|---|
| `prereq/<n>-<name>/` folders, plus `prerequisitePermissionSets` and `requiresFields` in `demo.json` | If a required field is missing, deploys each prereq package in order, assigns the permission sets, and waits up to 3 minutes for the field. Skipped when the org already has the field, and in `--validate-only` (which warns instead) |
| Nothing: every demo type's standard value sets are merged | Before the dry run the folder's stages, lead sources and statuses are merged into the org's own lists (`scripts/merge-value-sets.js`): nothing is removed or reordered, an added value is never the default, and a value the demo needs that the org switched off is switched back on (written as `<isActive>true</isActive>`). New open stages go ahead of the closed ones |

Why add-only: a demo folder that ships a whole stage or status list replaces the org's list, and takes away values
another demo type's record types depend on. Two sessions built this the same night (Nov 16, Logistics and the
Manufacturing install); they were combined into one script that runs for every demo type, so `"valueSets"` in
`demo.json` is no longer needed.

The loader also takes `OwnerId@Queue` (a queue's developer name) so leads can load straight into a queue.

## Harvesting an archive into a demo type (Nov 16)

Logistics was harvested from the restorable Max Trans archive, not from a prospect folder
(`tools/demo-builder/logistics-harvest`). Same idea as the prospect harvest above, with three differences: the
archive is in Metadata API layout, so the script splits each object file into one file per field, record type and
list view; nothing in it has the RPDemo ending yet, so every name is mapped explicitly; and the data is a slice of
the archive's export, re-keyed, with dates relative to demo day. The script stops and says what it expected when
the archive no longer matches a rule, so a change to the archive cannot slip through silently.

## Logistics first install (Nov 17)

Installed into build-sdo, an SDO already holding Construction, Fuel and Manufacturing. The dry run passed first time
and every record loaded. Three things the first look found, all fixed in the scripts:

| What happened | Cause | Fix |
|---|---|---|
| Logistics accounts opened on the SDO's generic page, laid out straight from the page layout (no sections, duplicate and territory cards) | The harvest kept only the app-default page assignment and dropped the record-type one | Every demo type now assigns its pages both ways in its app: as the app default, and to its own record types for System Administrator (`profileActionOverrides`). Check this on any new demo type before the first install |
| The load ended "MISMATCH" with every record loaded | Customers and their locations load in two steps, both counted against all 24 accounts | `scripts/load.js` checks steps that count the same records together |
| A Fuel account opened in the Logistics app showed the Logistics page | The app default applies to every record opened in that app, whatever demo it belongs to | Not changed. Open a demo's records from its own app and its own list views |
| `git pull` stopped with "MERGING" and the install never ran | Two sessions wrote the same script the same night, one committed only on Marc's PC | Combined into one. Push what is committed on the PC before starting work in another session |

Acceptance test done: installed in the fresh-SDO test (Nov 2026).


## List views for every object a demo loads (Nov 18)

Every demo type, prospect demo and archive restorable ships at least one list view per object it loads, filtered to
that demo's records: by record type, or `RPDemo_Key__c` starts with the demo's key prefix where the object has no
demo record type (quotes, products). It is how a demo's records are found and opened without going through the
org's pages or wading through other demos' records. A demo's own `RPDemo__c` objects can use a plain "All" view.

- Label them `<Demo> – <what>` (for example `Honc – Quoted (Proposal Sent)`), API name `<Demo>_<What>`, 40
  characters at most.
- `node scripts/check-list-views.js <demo-folder>` checks it against `data/load-plan.json`. Build scripts run it and
  fail without them; `install.sh` prints the result as a warning. Tasks, events, contact roles, price book entries
  and quote lines are exempt (no list view of their own).
- A custom object also needs a tab, or its list views can't be opened; the check fails without one. The tab can stay
  off the app's navigation bar (App Launcher finds it).
- Nov 19: every demo passes. Gaps closed: Manufacturing and MFG Chemical (Purchase History view and tab), the MFG Maps
  kit (Account, Lead, Opportunity, filtered on the `mfg-` keys), Camosy's restorable (Camosy Accounts; it has no load
  plan, so it is checked by hand), and a Project tab for the Honc restorable.

**Lookup relationship names must be specific to the demo (Nov 19).** Two demos in one org can't both name a child
relationship "Projects" on Account: Camosy's Awarded Bidder lookup and the Honc Project's Account lookup did, and
Camosy's dry run failed in an org that already held Honc. Camosy's is now `Awarded_Projects`; the Residential demo
type uses `Residential_Projects` and `Residential_Jobs`. Name new ones after the demo.


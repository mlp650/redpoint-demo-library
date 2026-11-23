# Camosy: restorable version

The as-built Camosy archive (`archive/camosy/force-app`) is the untouched record. This folder is a copy that
deploys cleanly into a fresh SDO. Restored and verified in a fresh SDO on Oct 29, 2026. One command restores configuration, app and sample records.

    bash archive/camosy/restorable/restore.sh <org-alias>

## What was changed to make it deploy

- Folder shares to the Camosy-org user removed (they blocked both folders and all 12 reports).
- Win/Loss Ratio report filtered on the Camosy record type instead of Kubota's.
- Kubota fields removed from the Camosey Construction layout; Kubota page assignments removed from the Sales app.
- Contact record types: person-profile picklists from the old SDO template removed (Gender and similar).
- Easy Gantt component removed from the Opportunity record page; Team Schedule tab removed from the Sales app.
- Contractor related list removed from the Opportunity layout (that object isn't in the archive).
- Shortlisted/Interview removed from the sales process, Path and report filters.
- Left out: IET Home page (its dashboard never retrieved), Team Schedule page (needs Easy Gantt),
  Projects with Accounts report type (unused, full of old-org fields), stage and Lead Source lists (they would
  deactivate the SDO's own stages).
- Added: Camosy Archive Access permission set and System Administrator layout assignments, so the fields and
  record types are visible.

- Added: a **Camosy** app (App Launcher > Camosy) and a **Camosy Opportunities** list view.
- Added (Nov 23, 2026): the **Camosy Pipeline Review** dashboard, rebuilt from screenshots of it (the original sits in a
  private folder and can't be retrieved), on a **Camosy Home** page in the Camosy app. Its Win/Loss report counts
  Closed Lost (it filtered on a "Lost" stage the process doesn't have). Built by `tools/demo-builder/camosy-dashboard/build.py`.
- Added: the pursuit data, loaded by `data/load-sample.js`: 94 accounts and 193 opportunities, dates as exported.
  Left out: 13 pursuits at Shortlisted/Interview (not in the restored process), and every contact, contact role,
  activity and person field (real Camosy staff names).

## Not included

Contacts and activities (real names), Easy Gantt, Maps layers.

**Nov 19:** the Awarded Bidder lookup's relationship name changed from "Projects" to "Awarded_Projects", so it can
share an org with the Honc archive (whose Project object also names its Account relationship "Projects"). Added the
Camosy Accounts list view.


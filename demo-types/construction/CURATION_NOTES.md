# Curation notes - observed source behavior, not redesigned in this build

The report names and required API references are updated for Construction. Source
scopes, filtering and dates are otherwise retained. The following items need
review during the already-planned build-SDO curation; they do not establish new
requirements and have not been silently corrected:

1. New Projects: Last 30 Days uses Created Date greater than 9/5/2026 and Stage
   Identified in the archived report. It does not currently implement a rolling
   30-day window. The original conditions are retained.
2. Upcoming Bid: Next 30 Days has fixed dates 2026-09-14 through 2026-10-23.
   Those dates are retained, and will yield no future bid window on 2026-10-28.
   The excluded Kantiv column is removed, as required by the approved cut list.
3. No Activity 30+ Days uses `1 AND 2 AND 3 AND 4`, combining LAST_ACTIVITY
   before LAST_N_DAYS:30 with LAST_ACTIVITY blank. It also uses the source
   INTERVAL_CURRENT Close Date filter. Both are retained for later review.
4. Win/Loss Ratio came from unfiled$public and referenced Kubota_Opportunity.
   Its record-type filter is mapped to Construction_RPDemo as part of making
   the kit Construction-specific. Its source stage filter `Awarded,Lost` and
   probability parameter `>0` are retained. The Construction lost stage is
   `Closed Lost`; this report therefore requires review before demo use.
5. Open Tasks is an organization-wide activity report with no construction
   record-type filter in the source. That source scope is retained.
6. PM Workload and Superintendent Schedule use user scope in the source.
   Those scopes are retained, not silently widened to all users.
7. Pipeline - Wisconsin vs Illinois groups on the standard ADDRESS1_STATE
   report column, not the compound Project Address field. It retains IL,WI.
8. Several source reports have Amount columns without explicit Sum aggregation.
   This build preserves them rather than redesigning dashboard measures.

The Procore Status field remains the archived stage-driven display formula. It
is NOT a live integration or evidence that data has actually reached Procore.
Assignment Status preserves the existing Committed/Proposed behavior, with the
approved removal of the Schedule_Status helper dependency. It does not enforce
resource availability or scheduling constraints.

The report folder's archived share targeted marc@sdo.iet. That source-user share
is not deployed. The new folder is created without hardcoded source-user sharing;
review access for any additional demo users during curation.

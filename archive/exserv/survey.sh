#!/usr/bin/env bash
# ExServ survey, round 1. Read-only: it only asks orgs for lists and counts. Nothing in any org or the repo changes.
# Run after scripts/org-inventory.sh; this adds what the shared inventory does not cover for a Field Service org.
#
#   bash archive/exserv/survey.sh <exserv-org> [demo-org] [target-org ...]
#
#   <exserv-org>   the Field Service org holding ExServ and Anchor
#   [demo-org]     the SDO holding the ExServ Maps enclave (use - to skip)
#   [target-org]   orgs that might receive the Commercial Services demo type, checked for Field Service
#
# Output: .tmp/exserv-survey.tgz (one file to send).
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
SRC="${1:-}"; ENCLAVE="${2:--}"; shift $(( $# > 2 ? 2 : $# )); TARGETS=("$@")
[[ -n "$SRC" ]] || { echo "Usage: bash archive/exserv/survey.sh <exserv-org> [demo-org|-] [target-org ...]"; exit 2; }
OUT=.tmp/exserv-survey; rm -rf "$OUT"; mkdir -p "$OUT"

# Judged by the output, not the exit code (sf on Windows can return non-zero after a good answer).
connected() { mkdir -p "$OUT/$1"; sf org display --target-org "$1" --json > "$OUT/$1.display.json" 2>&1; grep -q '"connectedStatus": *"Connected"' "$OUT/$1.display.json"; }
q() { # q <org> <name> <soql>   query through a file (Windows mangles queries typed on the command line)
  local F="$OUT/$1/$2"; mkdir -p "$OUT/$1"; printf '%s\n' "$3" > "$F.soql"
  sf data query --target-org "$1" --file "$F.soql" --result-format csv > "$F.csv" 2> "$F.log"
  local R=$(( $(wc -l < "$F.csv") - 1 ))
  if [[ $R -ge 1 ]]; then printf '   OK     %-34s %s rows\n' "$2" "$R"; rm -f "$F.log"
  elif grep -qiE "error|invalid|not supported|doesn't exist|does not exist" "$F.log"; then printf '   --     %-34s %s\n' "$2" "$(grep -m1 -oiE "sObject type '[^']*' is not supported|No such column[^.]*|INVALID_TYPE|[^:]*does not exist" "$F.log" | head -1)"
  else printf '   OK     %-34s 0 rows\n' "$2"; fi
}
byMonth() { echo "SELECT CALENDAR_YEAR(CreatedDate) y, CALENDAR_MONTH(CreatedDate) m, COUNT(Id) n FROM $1 GROUP BY CALENDAR_YEAR(CreatedDate), CALENDAR_MONTH(CreatedDate) ORDER BY CALENDAR_YEAR(CreatedDate), CALENDAR_MONTH(CreatedDate)"; }

# ---------- 1. The ExServ org ----------
echo "1) ExServ org: $SRC"
connected "$SRC" || { echo "STOPPED: '$SRC' is not connected or no longer exists. Send a screenshot of: sf org list"; exit 1; }
grep -oE '"(username|instanceUrl|id)": *"[^"]*"' "$OUT/$SRC.display.json" | sed 's/^/   /'
sf package installed list --target-org "$SRC" --json > "$OUT/$SRC/packages.json" 2>/dev/null || true
echo "   installed packages: $(grep -o '"SubscriberPackageName": *"[^"]*"' "$OUT/$SRC/packages.json" 2>/dev/null | cut -d'"' -f4 | paste -sd ',' -)"

q "$SRC" org          "SELECT Name, OrganizationType, IsSandbox, TrialExpirationDate, CreatedDate FROM Organization"
q "$SRC" record_types "SELECT SobjectType, DeveloperName, Name, IsActive, CreatedDate, LastModifiedDate FROM RecordType ORDER BY SobjectType, CreatedDate"
q "$SRC" licenses     "SELECT MasterLabel, DeveloperName, TotalLicenses, UsedLicenses, ExpirationDate FROM PermissionSetLicense ORDER BY MasterLabel"
q "$SRC" users        "SELECT Name, Username, Profile.Name, UserRole.Name, IsActive, CreatedDate FROM User WHERE UserType = 'Standard' ORDER BY CreatedDate"
q "$SRC" psl_assigned "SELECT PermissionSetLicense.MasterLabel lic, Assignee.Name who FROM PermissionSetLicenseAssign WHERE Assignee.IsActive = true ORDER BY PermissionSetLicense.MasterLabel"
q "$SRC" notification_types "SELECT DeveloperName, MasterLabel, CreatedDate FROM CustomNotificationType"

# Records per object per month created: separates the trial org's own sample data from ExServ (Jun-Jul) and Anchor (Aug).
for O in Account Contact Lead Opportunity OpportunityLineItem Quote QuoteLineItem Product2 Asset AccountContactRelation \
         WorkOrder WorkOrderLineItem ServiceAppointment AssignedResource ServiceResource ServiceTerritory \
         ServiceTerritoryMember OperatingHours WorkType WorkPlan WorkStep WorkPlanTemplate WorkStepTemplate \
         WorkPlanTemplateEntry WorkPlanSelectionRule ServiceReport Location Task Event ContentDocument Job_Item__c; do
  q "$SRC" "months_$O" "$(byMonth "$O")"
done
q "$SRC" acr_roles    "SELECT Roles, COUNT(Id) n FROM AccountContactRelation WHERE IsDirect = false GROUP BY Roles"
q "$SRC" opp_stages   "SELECT RecordType.DeveloperName rt, StageName, COUNT(Id) n FROM Opportunity GROUP BY RecordType.DeveloperName, StageName"
q "$SRC" maps_folders "SELECT Id, Name, CreatedDate FROM maps__Folder__c ORDER BY CreatedDate"
q "$SRC" maps_layers  "SELECT Id, Name, maps__Folder__r.Name, CreatedDate, LastModifiedDate FROM maps__MarkerLayer__c ORDER BY CreatedDate"
# Reports and dashboards made since June, wherever they are saved (private folders do not show in the inventory).
q "$SRC" reports_since_june    "SELECT Name, DeveloperName, FolderName, Owner.Name, CreatedDate, LastModifiedDate, LastRunDate FROM Report WHERE CreatedDate >= 2026-06-01T00:00:00Z ORDER BY CreatedDate"
q "$SRC" dashboards_since_june "SELECT Title, DeveloperName, FolderName, CreatedDate, LastModifiedDate, LastViewedDate FROM Dashboard WHERE CreatedDate >= 2026-06-01T00:00:00Z ORDER BY CreatedDate"
q "$SRC" files_since_june      "SELECT Id, Title, FileExtension, ContentSize, CreatedDate FROM ContentDocument WHERE CreatedDate >= 2026-06-01T00:00:00Z ORDER BY CreatedDate"
q "$SRC" work_types            "SELECT Name, EstimatedDuration, DurationType, CreatedDate FROM WorkType ORDER BY CreatedDate"
q "$SRC" work_plan_templates   "SELECT Name, Description, IsActive, CreatedDate FROM WorkPlanTemplate ORDER BY CreatedDate"
q "$SRC" service_appointments  "SELECT AppointmentNumber, Status, SchedStartTime, SchedEndTime, ParentRecordId, Street, City, CreatedDate FROM ServiceAppointment ORDER BY CreatedDate"
q "$SRC" flows        "SELECT ApiName, Label, ProcessType, TriggerType, IsActive, LastModifiedDate FROM FlowDefinitionView WHERE IsTemplate = false AND NamespacePrefix = null ORDER BY LastModifiedDate"

# Standard picklists the demo relabeled or trimmed (Work Step "Needs Escalation", stages, completion outcome).
mkdir -p "$OUT/$SRC/describe"
for O in Account Opportunity WorkOrder WorkStep ServiceAppointment AccountContactRelation; do
  sf sobject describe --sobject "$O" --target-org "$SRC" --json > "$OUT/$SRC/describe/$O.json" 2>/dev/null \
    && printf '   OK     %-34s\n' "describe $O" || printf '   --     %-34s\n' "describe $O"
done

# ---------- 2. The Maps enclave in demo-org ----------
if [[ "$ENCLAVE" != "-" ]]; then
  echo "2) Maps enclave: $ENCLAVE"
  if connected "$ENCLAVE"; then
    q "$ENCLAVE" enclave_record_types "SELECT SobjectType, DeveloperName, Name, CreatedDate FROM RecordType WHERE Name LIKE '%ExServ%' OR Name LIKE '%Building%' OR DeveloperName LIKE '%ExServ%'"
    q "$ENCLAVE" enclave_buildings "SELECT Id, Name, RecordType.DeveloperName, BillingCity, CreatedDate FROM Account WHERE RecordType.DeveloperName LIKE '%Building%'"
    q "$ENCLAVE" enclave_opps "SELECT Id, Name, RecordType.DeveloperName, Account.Name, StageName, CreatedDate FROM Opportunity WHERE RecordType.Name LIKE '%ExServ%'"
    q "$ENCLAVE" enclave_maps_layers "SELECT Id, Name, maps__Folder__r.Name, CreatedDate FROM maps__MarkerLayer__c WHERE Name LIKE '%ExServ%' OR maps__Folder__r.Name LIKE '%ExServ%'"
  else echo "   --     $ENCLAVE is not connected (skipped)"; fi
fi

# ---------- 3. Candidate orgs for the Commercial Services demo type ----------
for T in "${TARGETS[@]}"; do
  echo "3) Field Service check: $T"
  if ! connected "$T"; then echo "   --     $T is not connected (skipped)"; continue; fi
  sf package installed list --target-org "$T" --json > "$OUT/$T.packages.json" 2>/dev/null || true
  echo "   installed packages: $(grep -o '"SubscriberPackageName": *"[^"]*"' "$OUT/$T.packages.json" 2>/dev/null | cut -d'"' -f4 | paste -sd ',' -)"
  q "$T" licenses "SELECT MasterLabel, TotalLicenses, UsedLicenses FROM PermissionSetLicense WHERE MasterLabel LIKE '%Field Service%' OR MasterLabel LIKE '%Maps%' OR MasterLabel LIKE '%Scheduling%'"
  for O in WorkPlan WorkStep ServiceAppointment ServiceResource ServiceTerritory; do q "$T" "count_$O" "SELECT COUNT(Id) n FROM $O"; done
done

tar -czf .tmp/exserv-survey.tgz -C .tmp exserv-survey && echo && echo "Done. Send this file:  $(pwd)/.tmp/exserv-survey.tgz"

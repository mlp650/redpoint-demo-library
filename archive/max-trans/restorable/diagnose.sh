#!/usr/bin/env bash
# Gathers the facts about spot-quote support (the Account for Quote field) in one or more orgs, into one text file.
# Read-only: it queries and retrieves, and changes nothing in any org.
#   bash archive/max-trans/restorable/diagnose.sh [org-alias ...]      (default: demo-org test-sdo build-sdo mfg-sdo)
ORGS=("$@"); [[ ${#ORGS[@]} -eq 0 ]] && ORGS=(demo-org test-sdo build-sdo mfg-sdo)
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd -- "$DIR/../../.." && pwd)"; cd "$ROOT"
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
OUT="$HOME/max-trans-diagnose.txt"; WORK="$ROOT/.tmp/diagnose"; mkdir -p "$WORK"
SHOW='let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{let j;try{j=JSON.parse(d)}catch(e){console.log("   (unreadable) "+d.slice(0,300));return}
const strip=o=>{if(o&&typeof o==="object"){delete o.attributes;Object.values(o).forEach(strip)}return o};
const r=j.result&&j.result.records;if(!r){console.log("   ERROR: "+(j.message||JSON.stringify(j).slice(0,300)));return}
if(!r.length)console.log("   (no rows)");r.forEach(x=>console.log("   "+JSON.stringify(strip(x))))})'
# A query typed on the command line gets mangled on Windows (sf is a .cmd file), so it goes through a file, as load.js does.
q() { printf '%s' "$2" > "$WORK/q.soql"; sf data query --file "$WORK/q.soql" --target-org "$1" $3 --json 2>/dev/null | "$NODE" -e "$SHOW"; }
{
echo "Max Trans spot-quote diagnosis  $(date)"
for o in "${ORGS[@]}"; do
  echo; echo "================ $o"
  INFO="$(sf org display --target-org "$o" --json 2>/dev/null)"
  U="$(echo "$INFO" | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{const r=JSON.parse(d).result;console.log(r.username+"|"+r.id+"|"+r.instanceUrl)}catch(e){console.log("||")}})')"
  USERNAME="${U%%|*}"; echo "username|org id|url: $U"
  [[ -n "$USERNAME" ]] || { echo "   NOT CONNECTED"; continue; }
  echo "-- Quote fields the API shows this user, with Account or Opportunity in the name"
  sf sobject describe --sobject Quote --target-org "$o" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{const f=JSON.parse(d).result.fields.filter(f=>/account|opportunity/i.test(f.name));if(!f.length)console.log("   (none)");f.forEach(f=>console.log("   "+f.name+" | "+f.label+" | createable="+f.createable+" | nillable="+f.nillable))}catch(e){console.log("   ERROR reading describe")}})'
  echo "-- Field definitions (setup view)"
  q "$o" "SELECT QualifiedApiName, Label FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName = 'Quote' AND QualifiedApiName LIKE '%Account%'" --use-tooling-api
  echo "-- Who is granted the Account for Quote field"
  q "$o" "SELECT Parent.Label, Parent.IsOwnedByProfile, Parent.Profile.Name, PermissionsRead, PermissionsEdit FROM FieldPermissions WHERE SobjectType = 'Quote' AND Field = 'Quote.QuoteAccountId'"
  echo "-- Quote settings"
  rm -rf "$WORK/$o"; sf project retrieve start --metadata Settings:Quote --target-org "$o" --output-dir "$WORK/$o" > "$WORK/$o.txt" 2>&1
  F="$(find "$WORK/$o" -name 'Quote.settings*' 2>/dev/null | head -1)"; [[ -n "$F" ]] && grep -E "enable" "$F" | sed 's/^ */   /' || echo "   could not retrieve"
  echo "-- This user: profile, Max Trans permission sets, permission set licenses"
  q "$o" "SELECT Profile.Name FROM User WHERE Username = '$USERNAME'"
  q "$o" "SELECT PermissionSet.Name FROM PermissionSetAssignment WHERE Assignee.Username = '$USERNAME' AND PermissionSet.Name LIKE 'Max_Trans%'"
  q "$o" "SELECT PermissionSetLicense.MasterLabel FROM PermissionSetLicenseAssign WHERE Assignee.Username = '$USERNAME'"
  echo "-- Quotes with no opportunity / Max Trans apps"
  q "$o" "SELECT COUNT(Id) n FROM Quote WHERE OpportunityId = null"
  q "$o" "SELECT DeveloperName, Label FROM AppDefinition WHERE DeveloperName LIKE 'Max_Trans%'"
done
echo; echo "================ last restore attempt (local files)"
for f in quote-setting quote-access quote-access-assign validate deploy; do
  p="$ROOT/.tmp/restore/max-trans/$f.txt"; [[ -f "$p" ]] || continue
  echo "-- $f.txt"; grep -E "Status: (Succeeded|Failed)|rror|Problem|Unchanged|Changed|Created|ssigned|not found|nvalid" "$p" | sort -u | head -25 | cut -c1-260
done
} 2>&1 | tee "$OUT"
echo; echo "Saved to $OUT  -- attach that file in the chat."

#!/usr/bin/env bash
# Lists what exists in an org, so it can be compared with a demo folder's manifest before a capture.
# Read-only: it only asks the org for lists of component names. Nothing in the org or the repo is changed.
#
#   bash scripts/org-inventory.sh <demo-folder> [org-alias]     (default org: buildOrg in demo.json)
#
# Output: .tmp/inventory-<demo>.tgz (one file to send), built from .tmp/inventory/<demo>/.
set -uo pipefail
DEMO="${1:-}"; DEMO="${DEMO%/}"
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
[[ -n "$DEMO" && -f "$DEMO/demo.json" ]] || { echo "Usage: bash scripts/org-inventory.sh <demo-folder> [org-alias]"; exit 2; }
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
[[ -n "$NODE" ]] || { echo "Node.js not found."; exit 1; }
ORG="${2:-$("$NODE" -e 'console.log(require(process.argv[1]).buildOrg||"")' "$REPO_ROOT/$DEMO/demo.json")}"
[[ -n "$ORG" ]] || { echo "No org given and no buildOrg in demo.json."; exit 2; }
USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || { echo "INVENTORY STOPPED: org '$ORG' is not connected. Run: sf org login web --alias $ORG"; exit 1; }

NAME="$(basename "$DEMO")"
OUT=".tmp/inventory/$NAME"
mkdir -p "$OUT"
echo "Listing components in $ORG ($USERNAME). Read-only; this takes a few minutes."
printf 'org alias: %s\nusername: %s\ndemo folder: %s\n' "$ORG" "$USERNAME" "$DEMO" > "$OUT/org.txt"
cp "$DEMO/manifest/package.xml" "$OUT/manifest.xml"

list() { # list <metadata type> [folder]
  local T="$1" F="${2:-}" FILE="$OUT/$1.json"
  if [[ -n "$F" ]]; then
    FILE="$OUT/$T--$(printf '%s' "$F" | tr -c 'A-Za-z0-9_-' '_').json"
    sf org list metadata --metadata-type "$T" --folder "$F" --target-org "$ORG" --json > "$FILE" 2>/dev/null
  else
    sf org list metadata --metadata-type "$T" --target-org "$ORG" --json > "$FILE" 2>/dev/null
  fi
  printf '   %-28s %s\n' "$T${F:+ / $F}" "$("$NODE" -e 'try{const r=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));console.log(Array.isArray(r.result)?r.result.length+" found":"error: "+(r.message||"no result"))}catch(e){console.log("error: unreadable")}' "$FILE")"
}

for T in CustomObject CustomField RecordType BusinessProcess CompactLayout ListView Layout FlexiPage PathAssistant \
         CustomApplication CustomTab LightningComponentBundle PermissionSet ReportType GlobalValueSet QuickAction \
         WebLink ValidationRule Flow ReportFolder DashboardFolder; do
  list "$T"
done
# Reports and dashboards are listed per folder: every folder named in the manifest, plus the public (unfiled) reports.
while IFS= read -r LINE; do
  [[ -z "$LINE" ]] && continue
  list "${LINE%%|*}" "${LINE#*|}"
done < <("$NODE" -e '
const t=require("fs").readFileSync(process.argv[1],"utf8");
for(const m of t.matchAll(/<types>([\s\S]*?)<\/types>/g)){
  const n=(m[1].match(/<name>([^<]*)</)||[])[1];
  if(n!=="Report"&&n!=="Dashboard")continue;
  for(const x of m[1].matchAll(/<members>([^<]*)</g)) if(!x[1].includes("/")) console.log(n+"|"+x[1]);
}' "$DEMO/manifest/package.xml")
list Report 'unfiled$public'

# From the repo (not the org): the history of this demo's Admin profile file, and its last trimmed version.
# A trimmed profile has no system permissions; that version still holds the entries hiding the SDO's own record types.
P="$DEMO/main/default/profiles/Admin.profile-meta.xml"
if [[ -f "$P" ]] && git rev-parse --git-dir >/dev/null 2>&1; then
  : > "$OUT/profile-history.txt"; GOOD=""
  for C in $(git log --format=%h -- "$P"); do
    N="$(git show "$C:$P" 2>/dev/null | grep -c '<userPermissions>')"
    echo "$C  systemPermissions=$N  $(git log -1 --format='%ad  %s' --date=short "$C")" >> "$OUT/profile-history.txt"
    [[ -z "$GOOD" && "$N" == "0" ]] && GOOD="$C"
  done
  [[ -n "$GOOD" ]] && git show "$GOOD:$P" > "$OUT/profile-last-trimmed.xml" && echo "last trimmed version: $GOOD" >> "$OUT/profile-history.txt"
  printf '   %-28s %s\n' "Admin profile history" "$(grep -c systemPermissions "$OUT/profile-history.txt") commits${GOOD:+, last trimmed in $GOOD}"
fi

rm -f ".tmp/inventory-$NAME.tgz"
tar -czf ".tmp/inventory-$NAME.tgz" -C .tmp/inventory "$NAME" || { echo "Could not pack the results. Zip the folder $OUT by hand instead."; exit 1; }
echo
echo "Done. Send this file:  $REPO_ROOT/.tmp/inventory-$NAME.tgz"

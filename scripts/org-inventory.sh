#!/usr/bin/env bash
# Lists what exists in an org, so it can be compared with a demo folder's manifest before a capture.
# Read-only: it only asks the org for lists of component names. Nothing in the org or the repo is changed.
#
#   bash scripts/org-inventory.sh <demo-folder> [org-alias]     (default org: buildOrg in demo.json)
#   bash scripts/org-inventory.sh archive/<demo> <org-alias>      (an archive not captured yet: no demo.json needed)
#
# With no manifest, or one that names no report or dashboard folder, the reports and dashboards in every folder made
# after the org was set up are listed, so a legacy demo's reports can be found before anything is captured.
#
# Output: .tmp/inventory-<demo>.tgz (one file to send), built from .tmp/inventory/<demo>/.
set -uo pipefail
DEMO="${1:-}"; DEMO="${DEMO%/}"
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
[[ -n "$DEMO" && -d "$DEMO" ]] || { echo "Usage: bash scripts/org-inventory.sh <demo-folder> [org-alias]"; exit 2; }
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
[[ -n "$NODE" ]] || { echo "Node.js not found."; exit 1; }
ORG="${2:-}"
[[ -z "$ORG" && -f "$DEMO/demo.json" ]] && ORG="$("$NODE" -e 'console.log(require(process.argv[1]).buildOrg||"")' "$REPO_ROOT/$DEMO/demo.json")"
[[ -n "$ORG" ]] || { echo "Name the org: bash scripts/org-inventory.sh $DEMO <org-alias>"; exit 2; }
USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || { echo "INVENTORY STOPPED: org '$ORG' is not connected. Run: sf org login web --alias $ORG"; exit 1; }

NAME="$(basename "$DEMO")"
OUT=".tmp/inventory/$NAME"
mkdir -p "$OUT"
echo "Listing components in $ORG ($USERNAME). Read-only; this takes a few minutes."
printf 'org alias: %s\nusername: %s\ndemo folder: %s\n' "$ORG" "$USERNAME" "$DEMO" > "$OUT/org.txt"
MANIFEST="$DEMO/manifest/package.xml"
if [[ -f "$MANIFEST" ]]; then cp "$MANIFEST" "$OUT/manifest.xml"; else MANIFEST=""; fi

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
         WebLink ValidationRule Flow ReportFolder DashboardFolder FieldSet Queue BrandingSet LightningExperienceTheme \
         EmailTemplate StaticResource; do
  list "$T"
done
# Reports and dashboards are listed per folder. A manifest that names folders: those. Otherwise every folder made
# more than two days after the oldest folder in the org (the SDO's own folders all date from the day it was made).
FOLDERS="$("$NODE" -e '
const fs=require("fs"),[man,out]=process.argv.slice(1);
const named=[];
if(man&&fs.existsSync(man)){
  const t=fs.readFileSync(man,"utf8");
  for(const m of t.matchAll(/<types>([\s\S]*?)<\/types>/g)){
    const n=(m[1].match(/<name>([^<]*)</)||[])[1];
    if(n!=="Report"&&n!=="Dashboard")continue;
    for(const x of m[1].matchAll(/<members>([^<]*)</g)) if(!x[1].includes("/")) named.push(n+"|"+x[1]);
  }
}
if(named.length){console.log(named.join("\n"));process.exit(0);}
const read=f=>{try{const r=JSON.parse(fs.readFileSync(out+"/"+f,"utf8")).result;return Array.isArray(r)?r:[]}catch(e){return[]}};
for(const [file,type] of [["ReportFolder.json","Report"],["DashboardFolder.json","Dashboard"]]){
  const rows=read(file).filter(r=>!r.namespacePrefix&&r.createdDate);
  if(!rows.length)continue;
  const first=Math.min(...rows.map(r=>Date.parse(r.createdDate)));
  for(const r of rows) if(Date.parse(r.createdDate)>first+2*86400000) console.log(type+"|"+r.fullName);
}' "$MANIFEST" "$OUT")"
[[ -z "$MANIFEST" && -n "$FOLDERS" ]] && echo "   listing reports and dashboards in $(printf '%s\n' "$FOLDERS" | grep -c .) folders made after the org was set up"
while IFS= read -r LINE; do
  [[ -z "$LINE" ]] && continue
  list "${LINE%%|*}" "${LINE#*|}"
done <<< "$FOLDERS"
list Report 'unfiled$public'

# Record counts, so the data that belongs to each demo can be sized before an export: the main standard objects by
# record type, and every custom object made after the org was set up. Queries go through files (Windows mangles them
# on the command line).
mkdir -p "$OUT/counts"
"$NODE" -e '
const fs=require("fs"),out=process.argv[1];
let objs=[];
try{const r=JSON.parse(fs.readFileSync(out+"/CustomObject.json","utf8")).result||[];
  const rows=r.filter(x=>!x.namespacePrefix&&/__c$/.test(x.fullName)&&x.createdDate);
  if(rows.length){const first=Math.min(...rows.map(x=>Date.parse(x.createdDate)));
    objs=rows.filter(x=>Date.parse(x.createdDate)>first+2*86400000).map(x=>x.fullName);}}catch(e){}
const std=["Account","Contact","Lead","Opportunity","Quote","QuoteLineItem","Product2","PricebookEntry","Task","Event","WorkOrder","ServiceAppointment","Asset"];
for(const o of [...std,...objs]){
  fs.writeFileSync(out+"/counts/"+o+".rt.soql","SELECT RecordType.DeveloperName rt, COUNT(Id) n FROM "+o+" GROUP BY RecordType.DeveloperName");
  fs.writeFileSync(out+"/counts/"+o+".all.soql","SELECT COUNT(Id) n FROM "+o);
}' "$OUT"
for Q in "$OUT"/counts/*.all.soql; do
  O="$(basename "$Q" .all.soql)"
  sf data query --file "$OUT/counts/$O.rt.soql" --target-org "$ORG" --json > "$OUT/counts/$O.json" 2>/dev/null
  grep -q '"status": *0' "$OUT/counts/$O.json" || sf data query --file "$Q" --target-org "$ORG" --json > "$OUT/counts/$O.json" 2>/dev/null
done
printf '   %-28s %s\n' "Record counts" "$(ls "$OUT"/counts/*.json 2>/dev/null | wc -l | tr -d ' ') objects"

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

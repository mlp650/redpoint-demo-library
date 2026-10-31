#!/usr/bin/env bash
# Captures curated changes from an org back into a demo folder.
#   bash scripts/capture.sh <demo-folder> [org-alias]     (default org: buildOrg in demo.json)
# Only components listed in the folder's manifest/package.xml are captured. Add anything new to the manifest first.
set -uo pipefail
DEMO="${1:-}"; DEMO="${DEMO%/}"
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
[[ -n "$DEMO" && -f "$DEMO/demo.json" ]] || { echo "Usage: bash scripts/capture.sh <demo-folder> [org-alias]"; exit 2; }
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
ORG="${2:-$("$NODE" -e 'console.log(require(process.argv[1]).buildOrg||"")' "$REPO_ROOT/$DEMO/demo.json")}"
[[ -n "$ORG" ]] || { echo "No org given and no buildOrg in demo.json."; exit 2; }
echo "Capturing $DEMO from $ORG"
PROFILE="$DEMO/main/default/profiles/Admin.profile-meta.xml"
mkdir -p "$REPO_ROOT/.tmp"
# Keep the profile as it was: entries that hide the SDO's own record types aren't in the manifest, so a retrieve drops them.
[[ -f "$PROFILE" ]] && cp "$PROFILE" "$REPO_ROOT/.tmp/capture-profile-before.xml"
sf project retrieve start --manifest "$DEMO/manifest/package.xml" --target-org "$ORG" || { echo "CAPTURE FAILED"; exit 1; }
# A retrieved profile carries the org's whole Admin permission set (system permissions, login IP ranges).
# The kit only ships layout assignments and record type visibility, so trim it back every time.
if [[ -f "$PROFILE" ]]; then
"$NODE" -e '
const fs=require("fs"),p=process.argv[1];let t=fs.readFileSync(p,"utf8");
const keep=[...t.matchAll(/    <(layoutAssignments|recordTypeVisibilities)>[\s\S]*?<\/\1>\n/g)].map(m=>m[0]).join("");
let extra="";const b=process.argv[2];
if(fs.existsSync(b)){const old=fs.readFileSync(b,"utf8");
  for(const m of old.matchAll(/    <recordTypeVisibilities>[\s\S]*?<\/recordTypeVisibilities>\n/g)){
    const r=(m[0].match(/<recordType>([^<]*)</)||[])[1];
    if(/<visible>false<\/visible>/.test(m[0])&&!keep.includes("<recordType>"+r+"</recordType>"))extra+=m[0];}}
fs.writeFileSync(p,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<Profile xmlns=\"http://soap.sforce.com/2006/04/metadata\">\n"+keep+extra+"</Profile>\n");
console.log("Admin profile trimmed to layout assignments and record type visibility"+(extra?"; hidden SDO record types kept.":"."));' "$PROFILE" "$REPO_ROOT/.tmp/capture-profile-before.xml"
fi
echo "Captured from $ORG. Review with: git status"

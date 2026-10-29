#!/usr/bin/env bash
# Captures curated changes from the build org back into the kit.
#   bash demo-types/construction/scripts/capture.sh [org-alias]     (default: build-sdo)
# Only components listed in manifest/package.xml are captured. Add anything new to the manifest first.
set -uo pipefail
ORG="${1:-build-sdo}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../../.."
KIT="demo-types/construction"
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
sf project retrieve start --manifest "$KIT/manifest/package.xml" --target-org "$ORG" || { echo "CAPTURE FAILED"; exit 1; }
# A retrieved profile carries the org's whole Admin permission set (system permissions, login IP ranges).
# The kit only ships layout assignments and record type defaults, so trim it back every time.
"$NODE" -e '
const fs=require("fs"),p=process.argv[1];let t=fs.readFileSync(p,"utf8");
const keep=[...t.matchAll(/    <(layoutAssignments|recordTypeVisibilities)>[\s\S]*?<\/\1>\n/g)].map(m=>m[0]).join("");
fs.writeFileSync(p,"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<Profile xmlns=\"http://soap.sforce.com/2006/04/metadata\">\n"+keep+"</Profile>\n");
console.log("Admin profile trimmed to layout assignments and record type defaults.");' "$KIT/main/default/profiles/Admin.profile-meta.xml"
echo "Captured from $ORG. Review with: git status"

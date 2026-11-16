#!/usr/bin/env bash
# Captures curated changes from an org back into a demo folder.
#   bash scripts/capture.sh <demo-folder> [org-alias]     (default org: buildOrg in demo.json)
# Only components listed in the folder's manifest/package.xml are captured. Add anything new to the manifest first.
#
# The retrieve goes into a scratch folder (.tmp/capture/<demo>) and is then copied into this demo folder only.
# Retrieving straight into the repo let the CLI write this org's stage list, Lead Source and Admin profile over
# other demo folders' copies, and dropped new components into the foundation folder.
set -uo pipefail
DEMO="${1:-}"; DEMO="${DEMO%/}"
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
[[ -n "$DEMO" && -f "$DEMO/demo.json" ]] || { echo "Usage: bash scripts/capture.sh <demo-folder> [org-alias]"; exit 2; }
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
[[ -n "$NODE" ]] || { echo "Node.js not found. Install the LTS version from nodejs.org, reopen Git Bash, and rerun."; exit 1; }
ORG="${2:-$("$NODE" -e 'console.log(require(process.argv[1]).buildOrg||"")' "$REPO_ROOT/$DEMO/demo.json")}"
[[ -n "$ORG" ]] || { echo "No org given and no buildOrg in demo.json."; exit 2; }
USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || { echo "CAPTURE STOPPED: org '$ORG' is not connected. Run: sf org login web --alias $ORG"; exit 1; }
echo "Capturing $DEMO from $ORG ($USERNAME)"

NAME="$(basename "$DEMO")"
SCRATCH=".tmp/capture/$NAME"
DEST="$DEMO/main/default"
PROFILE="$DEST/profiles/Admin.profile-meta.xml"
BEFORE="$REPO_ROOT/.tmp/capture-profile-before-$NAME.xml"
rm -rf "$SCRATCH"; mkdir -p "$SCRATCH" "$DEST"
# Keep the profile as it was: entries that hide the SDO's own record types aren't in the manifest, so a retrieve drops them.
rm -f "$BEFORE"; [[ -f "$PROFILE" ]] && cp "$PROFILE" "$BEFORE"

sf project retrieve start --manifest "$DEMO/manifest/package.xml" --target-org "$ORG" --output-dir "$SCRATCH" || { echo "CAPTURE FAILED: nothing in the repo was changed."; exit 1; }
SRC="$SCRATCH"; [[ -d "$SCRATCH/main/default" ]] && SRC="$SCRATCH/main/default"
[[ -n "$(find "$SRC" -type f 2>/dev/null | head -1)" ]] || { echo "CAPTURE FAILED: the retrieve returned no files. Nothing in the repo was changed."; exit 1; }

# Global value sets come back without the __gvs ending the manifest uses: keep this folder's file names.
if [[ -d "$SRC/globalValueSets" ]]; then
  for f in "$SRC"/globalValueSets/*.globalValueSet-meta.xml; do
    [[ -f "$f" ]] || continue
    B="$(basename "$f" .globalValueSet-meta.xml)"
    [[ "$B" != *__gvs && -f "$DEST/globalValueSets/${B}__gvs.globalValueSet-meta.xml" ]] && mv "$f" "$SRC/globalValueSets/${B}__gvs.globalValueSet-meta.xml"
  done
fi
# The foundation's files (the RPDemo key fields) are in every manifest but live in foundation/, not in the demo folder.
while IFS= read -r f; do rm -f "$SRC/${f#foundation/main/default/}"; done < <(find foundation/main/default -type f)

COUNT="$(find "$SRC" -type f | wc -l | tr -d ' ')"
cp -r "$SRC"/. "$DEST"/
# A retrieved profile carries the org's whole Admin profile (system permissions, login IP ranges).
# The demo only ships layout assignments and record type visibility, so trim it back every time.
if [[ -f "$PROFILE" ]]; then
  "$NODE" "$REPO_ROOT/scripts/trim-profile.js" "$PROFILE" "$BEFORE" || { echo "CAPTURE STOPPED: could not trim the Admin profile. Do not commit $PROFILE."; exit 1; }
fi
echo "Captured $COUNT files from $ORG into $DEMO. No other folder was touched."
echo "Review with: git status --short -- $DEMO"

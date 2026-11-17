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
LOG="$REPO_ROOT/.tmp/logs/$NAME"
OK_MARK="$REPO_ROOT/.tmp/capture/$NAME.ok"
rm -rf "$SCRATCH" "$OK_MARK"; mkdir -p "$SCRATCH" "$DEST" "$LOG"
# Keep the profile as it was: entries that hide the SDO's own record types aren't in the manifest, so a retrieve drops them.
rm -f "$BEFORE"; [[ -f "$PROFILE" ]] && cp "$PROFILE" "$BEFORE"

echo "Retrieving from the org (about a minute). Full output goes to .tmp/logs/$NAME/capture.txt"
sf project retrieve start --manifest "$DEMO/manifest/package.xml" --target-org "$ORG" --output-dir "$SCRATCH" > "$LOG/capture.txt" 2>&1
# Judge success by the status line, not the exit code: the CLI has reported failure on successful runs (see docs/process.md).
grep -q "Status: Succeeded" "$LOG/capture.txt" || { echo "CAPTURE FAILED: the retrieve did not succeed. Nothing in the repo was changed. Send .tmp/logs/$NAME/capture.txt"; exit 1; }
SRC="$SCRATCH"; [[ -d "$SCRATCH/main/default" ]] && SRC="$SCRATCH/main/default"
[[ -n "$(find "$SRC" -type f 2>/dev/null | head -1)" ]] || { echo "CAPTURE FAILED: the retrieve returned no files. Nothing in the repo was changed. Send .tmp/logs/$NAME/capture.txt"; exit 1; }

# Copy into this demo folder only. capture-merge.js puts each file over the folder's existing file for the same
# component (the org spells some file names differently), and leaves the foundation's key fields out.
"$NODE" "$REPO_ROOT/scripts/capture-merge.js" "$SRC" "$DEST" "$REPO_ROOT/foundation/main/default" "$DEMO/manifest/package.xml" || { echo "CAPTURE STOPPED while copying. Review with: git status --short -- $DEMO"; exit 1; }
# A retrieved profile carries the org's whole Admin profile (system permissions, login IP ranges).
# The demo only ships layout assignments and record type visibility, so trim it back every time.
if [[ -f "$PROFILE" ]]; then
  "$NODE" "$REPO_ROOT/scripts/trim-profile.js" "$PROFILE" "$BEFORE" || { echo "CAPTURE STOPPED: could not trim the Admin profile. Do not commit $PROFILE."; exit 1; }
fi
: > "$OK_MARK"
echo "CAPTURE OK: $ORG into $DEMO. No other folder was touched."
echo "Review with: git status --short -- $DEMO"

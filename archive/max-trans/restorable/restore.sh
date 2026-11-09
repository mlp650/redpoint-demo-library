#!/usr/bin/env bash
# Restores the Max Trans demo into an SDO: configuration, the Max Trans Sales app, and sample records.
#   bash archive/max-trans/restorable/restore.sh <org-alias>
# Changes org-wide lists add-only (Lead Source, Opportunity Stage, Quote Status): nothing in the org is deactivated.
set -uo pipefail
ORG="${1:-}"; [[ -n "$ORG" ]] || { echo "Usage: bash archive/max-trans/restorable/restore.sh <org-alias>"; exit 2; }
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd -- "$DIR/../../.." && pwd)"; cd "$ROOT"
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
WORK="$ROOT/.tmp/restore/max-trans"; rm -rf "$WORK/package" "$WORK/target"; mkdir -p "$WORK"
cp -r "$DIR/package" "$WORK/package"

USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || { echo "Org '$ORG' is not connected. Run: sf org login web --alias $ORG"; exit 1; }
echo "Restoring Max Trans into $ORG as $USERNAME"

echo "1/5  Pointing the dashboards at this org's user"
for f in "$WORK"/package/dashboards/*/*.dashboard; do
  "$NODE" -e 'const fs=require("fs");const[f,u]=process.argv.slice(1);let t=fs.readFileSync(f,"utf8");t=t.replace(/<runningUser>[^<]*<\/runningUser>/g,"<runningUser>"+u+"</runningUser>").replace(/<owner>[^<]*<\/owner>/g,"<owner>"+u+"</owner>");fs.writeFileSync(f,t)' "$f" "$USERNAME"
done

echo "2/5  Merging picklists with this org's current lists (add-only)"
sf project retrieve start --metadata StandardValueSet:LeadSource --metadata StandardValueSet:OpportunityStage --metadata StandardValueSet:QuoteStatus --target-org "$ORG" --output-dir "$WORK/target" > "$WORK/retrieve-values.txt" 2>&1
"$NODE" "$DIR/merge-values.js" "$WORK/package" "$WORK/target"

echo "3/5  Validating (dry run, changes nothing)"
sf project deploy start --metadata-dir "$WORK/package" --target-org "$ORG" --dry-run --wait 30 2>&1 | tee "$WORK/validate.txt"
grep -q "Status: Succeeded" "$WORK/validate.txt" || { echo; echo "VALIDATION FAILED. Nothing was deployed. Send $WORK/validate.txt"; exit 1; }

echo "4/5  Deploying"
sf project deploy start --metadata-dir "$WORK/package" --target-org "$ORG" --wait 30 2>&1 | tee "$WORK/deploy.txt"
grep -q "Status: Succeeded" "$WORK/deploy.txt" || { echo "DEPLOY FAILED. Send $WORK/deploy.txt"; exit 1; }
out="$(sf org assign permset --target-org "$ORG" --name Max_Trans_Archive_Access 2>&1)"
echo "$out" | grep -qiE "success|duplicate|assigned" && echo "     access assigned" || { echo "$out"; echo "     check the permission set assignment above"; }

echo "5/5  Sample records"
"$NODE" "$DIR/data/load-sample.js" "$ORG"
echo
echo "Max Trans restored into $ORG. App Launcher > Max Trans Sales. List views: Max Trans Accounts, Max Trans Leads, Prospect Pool, Max Trans RFPs."

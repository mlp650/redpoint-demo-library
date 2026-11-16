#!/usr/bin/env bash
# Restores the Max Trans demo into an SDO: configuration, the Max Trans Sales app, and sample records.
#   bash archive/max-trans/restorable/restore.sh <org-alias>
# Loads the full data set with dates shifted so today plays demo day (Oct 14, 2026).
# Org-wide lists change add-only (Lead Source, Opportunity Stage, Quote Status): nothing in the org is deactivated.
# Also relabels Opportunity as "Request for Proposal" org-wide, as Max Trans did; add --keep-labels to skip that.
# --shared: for an org that holds another live demo. Skips the relabel and the lead conversion mapping, leaves the
#   Quote Line Item layout alone, and puts the lead duplicate rule back the way THIS org had it. Saves the org's
#   current Quote layout, lists and rule to .tmp/restore/max-trans/before first.
#   To take the Max Trans records out again: node archive/max-trans/restorable/data/unload.js <org-alias>
set -uo pipefail
ORG="${1:-}"; [[ -n "$ORG" ]] || { echo "Usage: bash archive/max-trans/restorable/restore.sh <org-alias> [--keep-labels | --shared]"; exit 2; }
KEEP_LABELS=""; SHARED=""
for a in "${@:2}"; do case "$a" in --keep-labels) KEEP_LABELS="--keep-labels";; --shared) SHARED=1; KEEP_LABELS="--keep-labels";; *) echo "Unknown option: $a"; exit 2;; esac; done
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd -- "$DIR/../../.." && pwd)"; cd "$ROOT"
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
WORK="$ROOT/.tmp/restore/max-trans"; rm -rf "$WORK/package" "$WORK/target"; mkdir -p "$WORK"
cp -r "$DIR/package" "$WORK/package"

USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || { echo "Org '$ORG' is not connected. Run: sf org login web --alias $ORG"; exit 1; }
echo "Restoring Max Trans into $ORG as $USERNAME${SHARED:+ (shared-org mode)}"
# Spot quotes hang off the account with no opportunity (Quote.QuoteAccountId, "Account for Quote"). The field exists
# only when Quote Settings allow "Create Quotes Without a Related Opportunity", and an org can still hide it from the
# user. Both are put right here, before anything else, because the dry run needs the field.
has_quote_account() { sf sobject describe --sobject Quote --target-org "$ORG" --json 2>/dev/null | grep -q '"QuoteAccountId"'; }
if ! has_quote_account; then
  echo "0/6  Getting this org ready for spot quotes (quotes that attach to an account, with no opportunity)"
  sf project deploy start --metadata-dir "$DIR/prereq/setting" --target-org "$ORG" --wait 15 > "$WORK/quote-setting.txt" 2>&1
  grep -q "Status: Succeeded" "$WORK/quote-setting.txt" && echo "     Quote Settings > Create Quotes Without a Related Opportunity: on" || echo "     could not switch the quote setting on (see $WORK/quote-setting.txt)"
  sleep 5
  if ! has_quote_account; then
    sf project deploy start --metadata-dir "$DIR/prereq/access" --target-org "$ORG" --wait 15 > "$WORK/quote-access.txt" 2>&1
    grep -q "Status: Succeeded" "$WORK/quote-access.txt" && echo "     Account for Quote field: was hidden from users, access granted" || echo "     could not grant access to the Account for Quote field (see $WORK/quote-access.txt)"
    sf org assign permset --target-org "$ORG" --name Max_Trans_Quote_Account > "$WORK/quote-access-assign.txt" 2>&1
    sleep 5
  fi
  if ! has_quote_account; then
    echo; echo "STOPPED. Nothing else was changed."
    echo "The Account for Quote field (Quote.QuoteAccountId) is still not available in this org, and the account page,"
    echo "Quote layout, Quotes report type, 3 reports and the Sales Overview dashboard depend on it."
    sf data query --use-tooling-api --query "SELECT QualifiedApiName FROM FieldDefinition WHERE EntityDefinition.QualifiedApiName = 'Quote' AND QualifiedApiName = 'QuoteAccountId'" --target-org "$ORG" --json 2>/dev/null | grep -q '"QuoteAccountId"' \
      && echo "What was found: the field EXISTS in this org but stays hidden from $USERNAME." \
      || echo "What was found: the field does NOT exist in this org, even with the quote setting on."
    echo "--- quote setting"; grep -E "Status: (Succeeded|Failed)|rror|Unchanged|Changed" "$WORK/quote-setting.txt" | head -5
    echo "--- field access"; grep -E "Status: (Succeeded|Failed)|rror|Problem|Unchanged|Changed|Created" "$WORK/quote-access.txt" 2>/dev/null | head -8; head -5 "$WORK/quote-access-assign.txt" 2>/dev/null
    echo "For the full picture:  bash archive/max-trans/restorable/diagnose.sh"
    exit 1
  fi
  echo "     ready."
fi

echo "1/6  Pointing the dashboards at this org's user, moving report dates to match the data"
for f in "$WORK"/package/dashboards/*/*.dashboard; do
  "$NODE" -e 'const fs=require("fs");const[f,u]=process.argv.slice(1);let t=fs.readFileSync(f,"utf8");t=t.replace(/<runningUser>[^<]*<\/runningUser>/g,"<runningUser>"+u+"</runningUser>").replace(/<owner>[^<]*<\/owner>/g,"<owner>"+u+"</owner>");fs.writeFileSync(f,t)' "$f" "$USERNAME"
done
"$NODE" "$DIR/shift-reports.js" "$WORK/package"
rm -rf "$WORK/final"; "$NODE" "$DIR/stage.js" "$WORK/package" "$WORK/final"

echo "2/6  Merging picklists with this org's current lists (add-only)"
sf project retrieve start --metadata StandardValueSet:LeadSource --metadata StandardValueSet:OpportunityStage --metadata StandardValueSet:QuoteStatus --target-org "$ORG" --output-dir "$WORK/target" > "$WORK/retrieve-values.txt" 2>&1
"$NODE" "$DIR/merge-values.js" "$WORK/package" "$WORK/target"
if [[ -n "$SHARED" ]]; then
  sf project retrieve start --metadata "DuplicateRule:Lead.Standard_Lead_Duplicate_Rule" --metadata "Layout:Quote-Quote Layout" --target-org "$ORG" --output-dir "$WORK/target" > "$WORK/retrieve-shared.txt" 2>&1
  [[ -d "$WORK/before" ]] || cp -r "$WORK/target" "$WORK/before"
  echo "     shared-org mode: this org's current Quote layout, lists and duplicate rule saved to .tmp/restore/max-trans/before"
  "$NODE" "$DIR/shared.js" "$WORK/package" "$WORK/final" "$WORK/target" || exit 1
fi

echo "3/6  Validating (dry run, changes nothing)"
sf project deploy start --metadata-dir "$WORK/package" --target-org "$ORG" --dry-run --wait 30 2>&1 | tee "$WORK/validate.txt"
grep -q "Status: Succeeded" "$WORK/validate.txt" || { echo; echo "VALIDATION FAILED. Nothing was deployed. Send $WORK/validate.txt"; exit 1; }

echo "4/6  Deploying"
sf project deploy start --metadata-dir "$WORK/package" --target-org "$ORG" --wait 30 2>&1 | tee "$WORK/deploy.txt"
grep -q "Status: Succeeded" "$WORK/deploy.txt" || { echo "DEPLOY FAILED. Send $WORK/deploy.txt"; exit 1; }
out="$(sf org assign permset --target-org "$ORG" --name Max_Trans_Archive_Access 2>&1)"
echo "$out" | grep -qiE "success|duplicate|assigned" && echo "     access assigned" || { echo "$out"; echo "     check the permission set assignment above"; }

echo "5/6  Opportunity label"
LBL="$DIR/../labels"
if [[ "$KEEP_LABELS" == "--keep-labels" ]]; then echo "     skipped (--keep-labels)"
elif [[ -d "$LBL" ]] && grep -rqi "request" "$LBL"; then
  rm -rf "$WORK/labels"
  sf project convert source --root-dir "$LBL" --output-dir "$WORK/labels" > /dev/null 2>&1
  sf project deploy start --metadata-dir "$WORK/labels" --target-org "$ORG" --wait 15 > "$WORK/labels.txt" 2>&1
  grep -q "Status: Succeeded" "$WORK/labels.txt" && echo "     Opportunity relabeled: Request for Proposal" || echo "     relabel did not deploy (see $WORK/labels.txt). By hand: Setup > Rename Tabs and Labels > Opportunities"
else echo "     not captured. By hand: Setup > Rename Tabs and Labels > Opportunities > Request for Proposal / Requests for Proposal"; fi

echo "6/6  Data"
"$NODE" "$DIR/data/load.js" "$ORG"
[[ -n "$SHARED" ]] && echo "     putting RFP Pending back as built and the lead duplicate rule back as this org had it" || echo "     putting RFP Pending and the lead duplicate rule back as built"
sf project deploy start --metadata-dir "$WORK/final" --target-org "$ORG" --wait 15 > "$WORK/final.txt" 2>&1
grep -q "Status: Succeeded" "$WORK/final.txt" && echo "     done" || echo "     did not deploy (see $WORK/final.txt)"
echo
echo "Max Trans restored into $ORG. App Launcher > Max Trans Sales."
echo "Open it:  sf org open --target-org $ORG --path lightning/app/c__Max_Trans_Sales"
if [[ -n "$SHARED" ]]; then
  echo "Shared-org mode: Opportunity keeps this org's label, and the MaxTrans theme was NOT activated (it would restyle the whole org)."
  echo "To take the Max Trans records out again:  node archive/max-trans/restorable/data/unload.js $ORG"
else
  echo "To match the demo's colors and logo: Setup > Themes and Branding > MaxTrans > Activate (org-wide)."
fi

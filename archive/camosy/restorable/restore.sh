#!/usr/bin/env bash
# Restores the Camosy demo into an SDO: configuration, the Camosy app with its Home dashboard, and the pursuit data
# (accounts and opportunities; no contacts or activities). No Easy Gantt, no Maps.
#   bash archive/camosy/restorable/restore.sh <org-alias>
set -uo pipefail
ORG="${1:-}"; [[ -n "$ORG" ]] || { echo "Usage: bash archive/camosy/restorable/restore.sh <org-alias>"; exit 2; }
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
echo "1/4  Validating (dry run)"
sf project deploy start --metadata-dir "$DIR/package" --target-org "$ORG" --dry-run --wait 30 2>&1 | tee "$DIR/restore-validate.txt"
grep -q "Status: Succeeded" "$DIR/restore-validate.txt" || { echo "Validation failed. Nothing was deployed."; exit 1; }
rm -f "$DIR/restore-validate.txt"
echo "2/4  Deploying"
# Judge the deploy by what it prints, not its exit code: on Windows the CLI can exit non-zero after a deploy that
# succeeded (an update notice is enough), which used to stop the restore here with no message.
sf project deploy start --metadata-dir "$DIR/package" --target-org "$ORG" --wait 30 2>&1 | tee "$DIR/restore-deploy.txt"
grep -q "Status: Succeeded" "$DIR/restore-deploy.txt" || { echo "DEPLOY FAILED. See the table above (saved to $DIR/restore-deploy.txt)."; exit 1; }
rm -f "$DIR/restore-deploy.txt"
echo "3/4  Access"
sf org assign permset --target-org "$ORG" --name Camosy_Archive_Access >/dev/null 2>&1 && echo "     assigned" || echo "     already assigned"
echo "4/4  Accounts and pursuits"
"$NODE" "$DIR/data/load-sample.js" "$ORG" || { echo "SAMPLE RECORDS DID NOT LOAD. See the message above."; exit 1; }
echo
echo "Camosy restored into $ORG. App Launcher > Camosy > Opportunities > 'Camosy Opportunities' list view."

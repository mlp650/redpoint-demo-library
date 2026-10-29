#!/usr/bin/env bash
# Installs the Construction demo type into any connected org, start to finish:
# validate -> deploy -> permission set -> demo data.
#
#   bash demo-types/construction/scripts/install.sh <org-alias>              full install
#   bash demo-types/construction/scripts/install.sh <org-alias> --skip-data  configuration only
#
# Connect the org first:  sf org login web --alias <org-alias>
set -uo pipefail

ORG="${1:-}"
OPTION="${2:-}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../../.." && pwd)"
cd "$REPO_ROOT"

KIT="demo-types/construction"
MANIFEST="$KIT/manifest/package.xml"
LOGS="$KIT/logs"
DASH_DIR="$KIT/main/default/dashboards"
BACKUP="$REPO_ROOT/.install-backup"
mkdir -p "$LOGS"

fail() { echo; echo "INSTALL STOPPED: $1"; exit 1; }
[[ -n "$ORG" && "$ORG" != --* ]] || { echo "Usage: bash $KIT/scripts/install.sh <org-alias> [--skip-data]"; exit 2; }
[[ -f sfdx-project.json ]] || fail "run this from the redpoint-demo-library folder."
command -v sf >/dev/null 2>&1 || fail "Salesforce CLI (sf) not found."

# Node: use the installed one, or the copy bundled with the Salesforce CLI.
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
[[ -n "$NODE" ]] || fail "Node.js not found. Install the LTS version from nodejs.org, reopen Git Bash, and rerun."

START=$SECONDS

echo "1/5  Checking the connection to $ORG"
USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || fail "org '$ORG' is not connected. Run: sf org login web --alias $ORG"
echo "     installing as $USERNAME"

echo "2/5  Pointing the dashboard at this org's user"
# Dashboards store the running user's login. Swap it for this org's user while deploying,
# then put the files back exactly as they were.
rm -rf "$BACKUP"; cp -r "$DASH_DIR" "$BACKUP"
restore() { if [[ -d "$BACKUP" ]]; then rm -rf "$DASH_DIR"; mv "$BACKUP" "$DASH_DIR"; fi; }
trap restore EXIT
while IFS= read -r f; do
  "$NODE" -e 'const fs=require("fs");const [f,u]=process.argv.slice(1);let t=fs.readFileSync(f,"utf8");t=t.replace(/<runningUser>[^<]*<\/runningUser>/g,"<runningUser>"+u+"</runningUser>").replace(/<owner>[^<]*<\/owner>/g,"<owner>"+u+"</owner>");fs.writeFileSync(f,t)' "$f" "$USERNAME"
done < <(find "$DASH_DIR" -name '*.dashboard-meta.xml')

echo "3/5  Validating (dry run, changes nothing)"
sf project deploy start --target-org "$ORG" --manifest "$MANIFEST" --dry-run --wait 30 2>&1 | tee "$LOGS/install-validate.txt"
grep -q "Status: Succeeded" "$LOGS/install-validate.txt" || fail "validation failed. See the Component Failures table above (also saved to $LOGS/install-validate.txt)."

echo "4/5  Deploying"
sf project deploy start --target-org "$ORG" --manifest "$MANIFEST" --wait 30 2>&1 | tee "$LOGS/install-deploy.txt"
grep -q "Status: Succeeded" "$LOGS/install-deploy.txt" || fail "deployment failed. See $LOGS/install-deploy.txt."
restore; trap - EXIT
sf org assign permset --target-org "$ORG" --name Construction_Access_RPDemo >/dev/null 2>&1 \
  && echo "     permission set assigned" || echo "     permission set already assigned"

if [[ "$OPTION" == "--skip-data" ]]; then
  echo "5/5  Demo data skipped (--skip-data)"
else
  echo "5/5  Loading demo data"
  "$NODE" "$KIT/data/load.js" "$ORG" || fail "data load failed. Fix the issue and rerun just the load: node $KIT/data/load.js $ORG"
fi

ELAPSED=$(( SECONDS - START ))
echo
echo "Construction demo installed in $ORG in $(( ELAPSED / 60 ))m $(( ELAPSED % 60 ))s."
echo "Remaining one-time clicks:"
echo "  - Opportunities tab: switch to 'Construction Opportunities' and pin it."
echo "  - Maps (optional): follow $KIT/maps-setup.md."

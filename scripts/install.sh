#!/usr/bin/env bash
# Installs a demo into any connected org, start to finish:
# check connection -> point dashboards at this org's user -> dry run -> deploy -> permission sets -> data.
#
#   bash scripts/install.sh <demo-folder> <org-alias>              full install
#   bash scripts/install.sh <demo-folder> <org-alias> --skip-data  configuration only
#
#   e.g.  bash scripts/install.sh demo-types/construction build-sdo
#
# The demo folder needs demo.json, manifest/package.xml and (for data) data/load-plan.json.
set -uo pipefail

DEMO="${1:-}"; DEMO="${DEMO%/}"
ORG="${2:-}"
OPTION="${3:-}"
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

fail() { echo; echo "INSTALL STOPPED: $1"; exit 1; }
[[ -n "$DEMO" && -n "$ORG" && "$ORG" != --* ]] || { echo "Usage: bash scripts/install.sh <demo-folder> <org-alias> [--skip-data]"; exit 2; }
[[ -f "$DEMO/demo.json" ]] || fail "no demo.json in '$DEMO'. Check the folder name (e.g. demo-types/construction)."
command -v sf >/dev/null 2>&1 || fail "Salesforce CLI (sf) not found."

# Node: use the installed one, or the copy bundled with the Salesforce CLI.
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
[[ -n "$NODE" ]] || fail "Node.js not found. Install the LTS version from nodejs.org, reopen Git Bash, and rerun."

cfg() { "$NODE" -e 'const c=require(process.argv[1]);const v=c[process.argv[2]];console.log(Array.isArray(v)?v.join("\n"):(v??""))' "$REPO_ROOT/$DEMO/demo.json" "$1"; }
NAME="$(cfg name)"
MANIFEST="$DEMO/manifest/package.xml"
LOGS="$REPO_ROOT/.tmp/logs/$(basename "$DEMO")"
DASH_DIR="$DEMO/main/default/dashboards"
BACKUP="$REPO_ROOT/.tmp/install-backup/$(basename "$DEMO")"
mkdir -p "$LOGS"
[[ -f "$MANIFEST" ]] || fail "no manifest at $MANIFEST."

START=$SECONDS

echo "1/5  Checking the connection to $ORG"
USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || fail "org '$ORG' is not connected. Run: sf org login web --alias $ORG"
echo "     installing $NAME as $USERNAME"

echo "2/5  Pointing dashboards at this org's user"
# Dashboards store the running user's login. Swap in this org's user while deploying,
# then put the files back exactly as they were. The backup lives outside the package folders.
restore() { if [[ -d "$BACKUP" ]]; then rm -rf "$DASH_DIR"; mkdir -p "$(dirname "$DASH_DIR")"; mv "$BACKUP" "$DASH_DIR"; fi; }
if [[ -d "$DASH_DIR" ]]; then
  rm -rf "$BACKUP"; mkdir -p "$(dirname "$BACKUP")"; cp -r "$DASH_DIR" "$BACKUP"
  trap restore EXIT
  while IFS= read -r f; do
    "$NODE" -e 'const fs=require("fs");const [f,u]=process.argv.slice(1);let t=fs.readFileSync(f,"utf8");t=t.replace(/<runningUser>[^<]*<\/runningUser>/g,"<runningUser>"+u+"</runningUser>").replace(/<owner>[^<]*<\/owner>/g,"<owner>"+u+"</owner>");fs.writeFileSync(f,t)' "$f" "$USERNAME"
  done < <(find "$DASH_DIR" -name '*.dashboard-meta.xml')
else
  echo "     (no dashboards)"
fi

echo "3/5  Validating (dry run, changes nothing)"
sf project deploy start --target-org "$ORG" --manifest "$MANIFEST" --dry-run --wait 30 2>&1 | tee "$LOGS/install-validate.txt"
grep -q "Status: Succeeded" "$LOGS/install-validate.txt" || fail "validation failed. See the Component Failures table above (also saved to $LOGS/install-validate.txt)."

echo "4/5  Deploying"
sf project deploy start --target-org "$ORG" --manifest "$MANIFEST" --wait 30 2>&1 | tee "$LOGS/install-deploy.txt"
grep -q "Status: Succeeded" "$LOGS/install-deploy.txt" || fail "deployment failed. See $LOGS/install-deploy.txt."
restore; trap - EXIT
while IFS= read -r PS; do
  [[ -z "$PS" ]] && continue
  OUT="$(sf org assign permset --target-org "$ORG" --name "$PS" 2>&1)"
  # Judge by the message, not the exit code: CLI update notices can change the exit code on a successful assignment.
  if grep -q "Duplicate PermissionSetAssignment" <<< "$OUT"; then echo "     permission set $PS already assigned"
  elif grep -qiE "error|failures" <<< "$OUT"; then echo "     ! permission set $PS NOT assigned:"; echo "$OUT" | tail -5 | sed 's/^/       /'
  else echo "     permission set $PS assigned"; fi
done < <(cfg permissionSets)

if [[ "$OPTION" == "--skip-data" ]]; then
  echo "5/5  Demo data skipped (--skip-data)"
elif [[ -f "$DEMO/data/load-plan.json" ]]; then
  echo "5/5  Loading demo data"
  "$NODE" scripts/load.js "$DEMO" "$ORG" || fail "data load failed. Fix the issue and rerun just the load: node scripts/load.js $DEMO $ORG"
else
  echo "5/5  No demo data for this folder"
fi

ELAPSED=$(( SECONDS - START ))
echo
echo "$NAME installed in $ORG in $(( ELAPSED / 60 ))m $(( ELAPSED % 60 ))s."
POST="$(cfg postInstall)"
if [[ -n "$POST" ]]; then
  echo "Remaining one-time clicks:"
  while IFS= read -r L; do echo "  - $L"; done <<< "$POST"
fi

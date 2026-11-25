#!/usr/bin/env bash
# Installs a demo into any connected org, start to finish:
# check connection -> point dashboards at this org's user -> dry run -> deploy -> permission sets -> data.
#
#   bash scripts/install.sh <demo-folder> <org-alias>                  full install
#   bash scripts/install.sh <demo-folder> <org-alias> --skip-data      configuration only
#   bash scripts/install.sh <demo-folder> <org-alias> --validate-only  dry run only, changes nothing
#
# The deploy runs from a staged copy (.tmp/stage/<demo>) holding only this demo folder and the foundation.
# Several demo folders ship their own copy of shared components (the stage list, Lead Source, the Admin profile).
# Deploying straight from the repo let another folder's copy win; the staged copy can only hold this demo's.
# In the staged copy the Admin profile is trimmed, and the demo's standard picklist values are added to the lists
# the org already has, so installing a second demo type into an SDO keeps the first one's stages and lead sources.
#   e.g.  bash scripts/install.sh demo-types/construction build-sdo
#
# The demo folder needs demo.json, manifest/package.xml and (for data) data/load-plan.json.
#
# One optional extra, for demos that need the org itself made ready:
#   prereq/<n>-<name>/   Small packages (package.xml + files, Metadata API layout) deployed in name order BEFORE the
#                        dry run: an org setting to switch on, then a permission set for a field the setting adds.
#                        demo.json "prerequisitePermissionSets" are assigned next, and the install waits for every
#                        "requiresFields" entry (e.g. "Quote.QuoteAccountId") to show up before it goes on.
set -uo pipefail

DEMO="${1:-}"; DEMO="${DEMO%/}"
ORG="${2:-}"
OPTION="${3:-}"
REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

fail() { echo; echo "INSTALL STOPPED: $1"; exit 1; }
[[ -n "$DEMO" && -n "$ORG" && "$ORG" != --* ]] || { echo "Usage: bash scripts/install.sh <demo-folder> <org-alias> [--skip-data | --validate-only]"; exit 2; }
[[ -z "$OPTION" || "$OPTION" == "--skip-data" || "$OPTION" == "--validate-only" ]] || { echo "Unknown option '$OPTION'. Use --skip-data or --validate-only."; exit 2; }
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
STAGE="$REPO_ROOT/.tmp/stage/$(basename "$DEMO")"
mkdir -p "$LOGS"
[[ -f "$MANIFEST" ]] || fail "no manifest at $MANIFEST."
[[ -d "$DEMO/main" ]] || fail "no main folder in $DEMO."
# Every object the demo loads needs a list view scoped to the demo's records. Warn here; builds fail on it.
"$NODE" "$REPO_ROOT/scripts/check-list-views.js" "$DEMO" | sed 's/^/     /' || true

START=$SECONDS

echo "1/5  Checking the connection to $ORG"
USERNAME="$(sf org display --target-org "$ORG" --json 2>/dev/null | "$NODE" -e 'let d="";process.stdin.on("data",c=>d+=c).on("end",()=>{try{console.log(JSON.parse(d).result.username||"")}catch(e){}})')"
[[ -n "$USERNAME" ]] || fail "org '$ORG' is not connected. Run: sf org login web --alias $ORG"
echo "     installing $NAME as $USERNAME"
# Some demos are versions of each other (same objects, fields and record types) and can't share an org. demo.json
# "notWith" lists the other demo's permission set; if the org has it, stop before anything changes.
while IFS= read -r OTHER; do
  [[ -z "$OTHER" ]] && continue
  Q="$(sf data query --target-org "$ORG" --query "SELECT Id FROM PermissionSet WHERE Name = '${OTHER%%|*}'" --json 2>/dev/null)"
  [[ "$Q" == *'"totalSize": 0'* || "$Q" != *'"totalSize"'* ]] || fail "$ORG already has the ${OTHER#*|}. The two are versions of the same demo (same objects, fields and record types) and can't share an org; Salesforce's limit of 25 roll-up fields per object stops the second one. Install $NAME in a different org."
done < <(cfg notWith)

echo "2/5  Staging this demo and pointing dashboards at this org's user"
# Build the staged copy: the foundation plus this demo folder, as its own small project. The repo's files are never changed.
rm -rf "$STAGE"; mkdir -p "$STAGE/demo"
cp -r "$REPO_ROOT/foundation" "$STAGE/foundation"
cp -r "$DEMO/main" "$STAGE/demo/main"
cp -r "$DEMO/manifest" "$STAGE/demo/manifest"
printf '{\n  "name": "stage",\n  "packageDirectories": [\n    { "path": "foundation", "default": true },\n    { "path": "demo" }\n  ]\n}\n' > "$STAGE/sfdx-project.json"
# Dashboards store the running user's login: swap in this org's user, in the staged copy only.
DASH_DIR="$STAGE/demo/main/default/dashboards"
if [[ -d "$DASH_DIR" ]]; then
  while IFS= read -r f; do
    "$NODE" -e 'const fs=require("fs");const [f,u]=process.argv.slice(1);let t=fs.readFileSync(f,"utf8");t=t.replace(/<runningUser>[^<]*<\/runningUser>/g,"<runningUser>"+u+"</runningUser>").replace(/<owner>[^<]*<\/owner>/g,"<owner>"+u+"</owner>");fs.writeFileSync(f,t)' "$f" "$USERNAME"
  done < <(find "$DASH_DIR" -name '*.dashboard-meta.xml')
else
  echo "     (no dashboards)"
fi
# Never deploy a full Admin profile: the staged copy is trimmed to layout assignments and record type visibility.
STAGED_PROFILE="$STAGE/demo/main/default/profiles/Admin.profile-meta.xml"
if [[ -f "$STAGED_PROFILE" ]]; then
  printf '     '; "$NODE" "$REPO_ROOT/scripts/trim-profile.js" "$STAGED_PROFILE" || fail "could not trim the Admin profile."
fi
# Standard picklists (Opportunity stages, Lead sources) are one list for the whole org. Deploying this demo's copy as
# it is would switch off the values other demo types added, so its values are added to the org's current list instead.
SVS_DIR="$STAGE/demo/main/default/standardValueSets"
if [[ -n "$(find "$SVS_DIR" -name '*.standardValueSet-meta.xml' 2>/dev/null | head -1)" ]]; then
  echo "     adding this demo's picklist values to the org's lists"
  ORG_LISTS=".tmp/stage/$(basename "$DEMO")-org-picklists"
  rm -rf "$REPO_ROOT/$ORG_LISTS"; mkdir -p "$REPO_ROOT/$ORG_LISTS"
  SVS_ARGS=()
  while IFS= read -r f; do SVS_ARGS+=(--metadata "StandardValueSet:$(basename "$f" .standardValueSet-meta.xml)"); done < <(find "$SVS_DIR" -name '*.standardValueSet-meta.xml' | sort)
  (cd "$REPO_ROOT" && sf project retrieve start "${SVS_ARGS[@]}" --target-org "$ORG" --output-dir "$ORG_LISTS" > "$LOGS/install-picklists.txt" 2>&1)
  # Judge by the status line, not the exit code (see docs/process.md).
  grep -q "Status: Succeeded" "$LOGS/install-picklists.txt" || fail "could not read the org's picklists, so nothing was deployed. See $LOGS/install-picklists.txt."
  "$NODE" "$REPO_ROOT/scripts/merge-value-sets.js" "$REPO_ROOT/$ORG_LISTS" "$SVS_DIR" || fail "could not merge the picklists, so nothing was deployed."
fi
cd "$STAGE"

# A field is "there" when the API shows it to this user. The answer goes into a variable first: piped straight into
# "grep -q", the sf command fails on the closed pipe and pipefail reports a miss for a field that exists.
has_field() { local d; d="$(sf sobject describe --sobject "${1%%.*}" --target-org "$ORG" --json 2>/dev/null)"; [[ "$d" == *"\"${1#*.}\""* ]]; }
missing_fields() { local f out=""; while IFS= read -r f; do [[ -z "$f" ]] && continue; has_field "$f" || out="$out $f"; done < <(cfg requiresFields); echo "$out"; }

if [[ -d "$REPO_ROOT/$DEMO/prereq" || -n "$(cfg requiresFields)" ]]; then
  MISSING="$(missing_fields)"
  if [[ -z "$MISSING" ]]; then
    echo "     this org is already set up for $NAME"
  elif [[ "$OPTION" == "--validate-only" ]]; then
    echo "     ! this org is missing:$MISSING. A full install switches that on first; --validate-only does not, so this dry run will likely fail on it."
  else
    echo "     Getting this org ready (it is missing:$MISSING)"
    for P in "$REPO_ROOT/$DEMO"/prereq/*/; do
      [[ -f "$P/package.xml" ]] || continue
      LOG="$LOGS/prereq-$(basename "$P").txt"
      sf project deploy start --metadata-dir "$P" --target-org "$ORG" --wait 15 > "$LOG" 2>&1
      grep -q "Status: Succeeded" "$LOG" && echo "       $(basename "$P"): done" || echo "       ! $(basename "$P"): did not deploy (see $LOG)"
    done
    while IFS= read -r PS; do
      [[ -z "$PS" ]] && continue
      sf org assign permset --target-org "$ORG" --name "$PS" > "$LOGS/prereq-assign-$PS.txt" 2>&1
    done < <(cfg prerequisitePermissionSets)
    echo "       waiting for the org to show the new field (up to 3 minutes)"
    for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do MISSING="$(missing_fields)"; [[ -z "$MISSING" ]] && break; sleep 15; done
    [[ -z "$MISSING" ]] || fail "this org still does not show:$MISSING. Nothing else was changed. The setting and access are in place, so wait a few minutes and run the same command again. Logs: $LOGS/prereq-*.txt"
    echo "       ready"
  fi
fi

echo "3/5  Validating (dry run, changes nothing)"
sf project deploy start --target-org "$ORG" --manifest demo/manifest/package.xml --dry-run --wait 30 2>&1 | tee "$LOGS/install-validate.txt"
grep -q "Status: Succeeded" "$LOGS/install-validate.txt" || fail "validation failed. See the Component Failures table above (also saved to $LOGS/install-validate.txt)."
if [[ "$OPTION" == "--validate-only" ]]; then
  echo
  echo "$NAME validates against $ORG ($USERNAME). Nothing was changed (--validate-only)."
  exit 0
fi

echo "4/5  Deploying"
sf project deploy start --target-org "$ORG" --manifest demo/manifest/package.xml --wait 30 2>&1 | tee "$LOGS/install-deploy.txt"
grep -q "Status: Succeeded" "$LOGS/install-deploy.txt" || fail "deployment failed. See $LOGS/install-deploy.txt."
cd "$REPO_ROOT"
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
  "$NODE" "$REPO_ROOT/scripts/load.js" "$DEMO" "$ORG" || fail "data load failed. Fix the issue and rerun just the load: node scripts/load.js $DEMO $ORG"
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

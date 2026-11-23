#!/usr/bin/env bash
# Camosy capture, part 2: the Camosy Pipeline Review dashboard. The first capture could not retrieve it because it
# sat in a private folder. Move it into the "Camosey Dashboards" folder in the Camosy org first, then run:
#   bash archive/camosy/capture-dashboard.sh [org-alias]        (default camosy-sdo; read-only, changes nothing)
set -u
ORG="${1:-camosy-sdo}"
cd "$(git rev-parse --show-toplevel)"
W=.tmp/camosy-dashboard; L=.tmp/logs/camosy
rm -rf "$W"; mkdir -p "$W" "$L"

echo "1) Finding the Camosey Dashboards folder"
cat > "$W/folder.soql" <<'Q'
SELECT Id FROM Folder WHERE Type = 'Dashboard' AND DeveloperName = 'CamoseyDashboards'
Q
sf data query --target-org "$ORG" --result-format csv --file "$W/folder.soql" > "$W/folder.csv" 2> "$L/dash-folder.txt"
FOLDER_ID=$(sed -n 2p "$W/folder.csv" | tr -d '\r"')
if [ -z "$FOLDER_ID" ]; then echo "FAILED   folder not found. Is $ORG connected? (sf org login web --alias $ORG)"; cat "$L/dash-folder.txt"; exit 1; fi
echo "OK       folder found"

echo "2) Finding the dashboards in it"
cat > "$W/dash.soql" <<Q
SELECT DeveloperName, Title FROM Dashboard WHERE FolderId = '$FOLDER_ID'
Q
sf data query --target-org "$ORG" --result-format csv --file "$W/dash.soql" > "$W/dash.csv" 2> "$L/dash-list.txt"
tail -n +2 "$W/dash.csv" | tr -d '\r"' | cut -d, -f1 | grep -v '^$' > "$W/names.txt"
if [ ! -s "$W/names.txt" ]; then
  echo "FAILED   the folder is empty. In the Camosy org: Dashboards > Camosy Pipeline Review > (arrow) > Move > Camosey Dashboards."
  exit 1
fi
tail -n +2 "$W/dash.csv" | tr -d '\r"' | sed 's/^/         /'

echo "3) Retrieving"
{
  echo '<?xml version="1.0" encoding="UTF-8"?>'
  echo '<Package xmlns="http://soap.sforce.com/2006/04/metadata">'
  echo '    <types>'
  while read -r n; do echo "        <members>CamoseyDashboards/$n</members>"; done < "$W/names.txt"
  echo '        <name>Dashboard</name>'
  echo '    </types>'
  echo '    <version>62.0</version>'
  echo '</Package>'
} > "$W/package.xml"
sf project retrieve start --manifest "$W/package.xml" --target-org "$ORG" --output-dir "$W/out" > "$L/dash-retrieve.txt" 2>&1
found=$(find "$W/out" -name '*.dashboard-meta.xml' | wc -l)
if [ "$found" -eq 0 ]; then echo "FAILED   nothing retrieved:"; cat "$L/dash-retrieve.txt"; exit 1; fi
mkdir -p archive/camosy/force-app/dashboards/CamoseyDashboards
find "$W/out" -name '*.dashboard-meta.xml' -exec cp {} archive/camosy/force-app/dashboards/CamoseyDashboards/ \;
echo "OK       $found dashboard(s) saved to archive/camosy/force-app/dashboards/CamoseyDashboards/"
echo
echo "Next: git add archive/camosy && git commit -m \"Camosy: capture the Pipeline Review dashboard\" && git push"

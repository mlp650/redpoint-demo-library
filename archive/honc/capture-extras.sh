#!/usr/bin/env bash
# Honc capture, part 2: the as-shown dashboard and the Maps saved layers.
# Usage (repo root): bash archive/honc/capture-extras.sh [org-alias]
set -u
ORG="${1:-demo-org}"
cd "$(git rev-parse --show-toplevel)"
W=.tmp/honc-extras; L=.tmp/logs/honc
rm -rf "$W"; mkdir -p "$W" "$L"

echo "1) Finding the dashboard folder"
cat > "$W/folder.soql" <<'Q'
SELECT DeveloperName FROM Folder WHERE Type = 'Dashboard' AND Name = '*Knowledge Dashboards'
Q
sf data query --target-org "$ORG" --result-format csv --file "$W/folder.soql" > "$W/folder.csv" 2> "$L/dash-folder.txt"
FOLDER=$(sed -n 2p "$W/folder.csv" | tr -d '\r"')
if [ -z "$FOLDER" ]; then echo "FAILED   folder not found:"; cat "$L/dash-folder.txt"; exit 1; fi
echo "OK       folder: $FOLDER"

echo "2) Retrieving the Honc dashboard (the copy edited Jul 9)"
cat > "$W/package.xml" <<X
<?xml version="1.0" encoding="UTF-8"?>
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types>
        <members>$FOLDER/YEjUWgkbZvJwyzCqZffLXsTzFLvGrw1</members>
        <name>Dashboard</name>
    </types>
    <version>62.0</version>
</Package>
X
sf project retrieve start --manifest "$W/package.xml" --target-org "$ORG" --output-dir "$W/out" > "$L/dash-retrieve.txt" 2>&1
if grep -q "Status: Succeeded" "$L/dash-retrieve.txt"; then
  D=$(find "$W/out" -name '*.dashboard-meta.xml' | head -1)
  if [ -n "$D" ]; then
    mkdir -p archive/honc/force-app/dashboards/HoncAsShown
    cp "$D" archive/honc/force-app/dashboards/HoncAsShown/Honc_Opportunties_and_Projects.dashboard-meta.xml
    echo "$FOLDER/YEjUWgkbZvJwyzCqZffLXsTzFLvGrw1" > archive/honc/force-app/dashboards/HoncAsShown/SOURCE.txt
    echo "OK       dashboard saved ($(grep -c '<report>' "$D") report charts)"
  else echo "CHECK    retrieve succeeded but no dashboard file came back"; fi
else echo "FAILED   retrieve - see $L/dash-retrieve.txt"; grep -m3 -iE "status|error|warning" "$L/dash-retrieve.txt"; fi

echo "3) Exporting the Maps saved layers"
cd archive/honc/data
for n in 22_maps_folders 23_maps_marker_layers; do
  sf data query --target-org "$ORG" --result-format csv --file "$n.soql" > "$n.csv" 2> "$n.log"
  rows=$(( $(wc -l < "$n.csv") - 1 ))
  if [ "$rows" -gt 0 ]; then echo "OK       $n: $rows rows"; rm -f "$n.log"; else echo "CHECK    $n: no rows"; tail -3 "$n.log"; fi
done

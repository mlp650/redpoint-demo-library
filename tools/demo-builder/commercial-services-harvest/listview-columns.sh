#!/usr/bin/env bash
# Read-only. Prints the column names an org's own Work Order and Service Appointment list views use, so the demo
# type's list views can use the same spelling.   bash tools/demo-builder/commercial-services-harvest/listview-columns.sh [org]
ORG="${1:-build-sdo}"
cd "$(git rev-parse --show-toplevel)"
W=.tmp/listview-columns; rm -rf "$W"; mkdir -p "$W"
sf org list metadata --metadata-type ListView --target-org "$ORG" --json > "$W/list.json" 2>/dev/null
NAMES=$(grep -oE '"fullName": *"(WorkOrder|ServiceAppointment)\.[^"]*"' "$W/list.json" | cut -d'"' -f4 | sort | awk -F. '{n[$1]++} n[$1]<=2' )
[ -n "$NAMES" ] || { echo "No Work Order or Service Appointment list views found in $ORG"; exit 1; }
ARGS=(); for N in $NAMES; do ARGS+=(--metadata "ListView:$N"); done
sf project retrieve start "${ARGS[@]}" --target-org "$ORG" --output-dir "$W/out" > "$W/retrieve.txt" 2>&1
for F in $(find "$W/out" -name '*.listView-meta.xml'); do
  echo "== $(basename "$(dirname "$(dirname "$F")")").$(basename "$F" .listView-meta.xml)"
  grep -oE '<(columns|field)>[^<]*' "$F" | sed 's/<columns>/  column: /;s/<field>/  filter: /'
done

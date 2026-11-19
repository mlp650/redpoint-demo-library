#!/bin/bash
# Exports the Anchor Medical records into CSVs next to each query (read-only).
# Run from the repo root:  bash archive/anchor/data/export.sh [org-alias]     (default: field-service-lightning-with-maps-demo)
# Queries that use FIELDS(CUSTOM) stop at 200 rows (a Salesforce rule); a file that comes back with exactly 200 rows
# is flagged, because it may be cut off.
ORG="${1:-field-service-lightning-with-maps-demo}"
cd "$(dirname "$0")"
for q in *.soql; do
  n="${q%.soql}"
  sf data query --target-org "$ORG" --result-format csv --file "$q" > "$n.csv" 2> "$n.log"
  lines=$(wc -l < "$n.csv")
  rows=$((lines - 1))
  if [ "$lines" -gt 1 ]; then
    if [ "$rows" -eq 200 ] && grep -q "LIMIT 200" "$q"; then echo "CHECK    $n: 200 rows, may be cut off"; else echo "OK       $n: $rows rows"; fi
    rm -f "$n.log"
  else echo "CHECK    $n: no rows - message below"; grep -v "Warning: @salesforce/cli update" "$n.log" | tail -3; echo; fi
done

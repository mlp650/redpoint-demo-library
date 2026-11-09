#!/bin/bash
# Exports the Max Trans demo records from demo-org into CSVs next to each query (read-only).
# Run from the repo root:  bash archive/max-trans/data/export.sh
cd "$(dirname "$0")"
for q in *.soql; do
  n="${q%.soql}"
  sf data query --target-org demo-org --result-format csv --file "$q" > "$n.csv" 2> "$n.log"
  lines=$(wc -l < "$n.csv")
  if [ "$lines" -gt 1 ]; then echo "OK       $n: $((lines - 1)) rows"; rm -f "$n.log"
  else echo "CHECK    $n: no rows - message below"; cat "$n.log"; echo; fi
done

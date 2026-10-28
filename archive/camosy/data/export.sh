#!/bin/bash
# Exports the Camosy demo records from camosy-sdo into CSVs next to each query.
# Run from the repo root:  bash archive/camosy/data/export.sh
cd "$(dirname "$0")"
for q in accounts accounts_on_opps contacts opportunities contact_roles tasks_on_opps tasks_on_accounts events_on_opps events_on_accounts; do
  sf data query --target-org camosy-sdo --result-format csv --file "$q.soql" > "$q.csv" 2> "$q.log"
  lines=$(wc -l < "$q.csv")
  if [ "$lines" -gt 1 ]; then
    echo "OK       $q: $((lines - 1)) rows"; rm -f "$q.log"
  else
    echo "CHECK    $q: no rows - message below"; cat "$q.log"; echo
  fi
done

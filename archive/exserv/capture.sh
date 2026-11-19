#!/usr/bin/env bash
# Captures ExServ and Anchor (the ExServ Field Service org) and the ExServ Maps area (demo-org), as built.
# Read-only against both orgs: it retrieves and queries; nothing is deployed and no record changes.
#
#   bash archive/exserv/capture.sh [exserv-org] [demo-org]
#      defaults: field-service-lightning-with-maps-demo demo-org
#
# Writes:  archive/exserv/force-app, archive/exserv/data/*.csv
#          archive/anchor/force-app,  archive/anchor/data/*.csv
#          archive/exserv/enclave/force-app, archive/exserv/enclave/data/*.csv
# Full CLI output goes to .tmp/logs/exserv/. Each step prints OK, CHECK or FAILED.
set -u
SRC="${1:-field-service-lightning-with-maps-demo}"
ENC="${2:-demo-org}"
cd "$(git rev-parse --show-toplevel)"
L=.tmp/logs/exserv; W=.tmp/exserv-capture
rm -rf "$W"; mkdir -p "$L" "$W"
NODE="$(command -v node 2>/dev/null || true)"
[[ -z "$NODE" && -x "/c/Program Files/sf/client/bin/node.exe" ]] && NODE="/c/Program Files/sf/client/bin/node.exe"
[[ -n "$NODE" ]] || { echo "FAILED   Node.js not found"; exit 1; }

connected() { sf org display --target-org "$1" --json > "$W/$1.display.json" 2>&1; grep -q '"connectedStatus": *"Connected"' "$W/$1.display.json"; }
for O in "$SRC" "$ENC"; do
  if connected "$O"; then echo "OK       connected: $O ($(grep -o '"username": *"[^"]*"' "$W/$O.display.json" | cut -d'"' -f4))"
  else echo "FAILED   $O is not connected. Run: sf org login web --alias $O"; exit 1; fi
done

retrieve() { # retrieve <label> <manifest> <org> <output-dir>
  local LOG="$L/retrieve-$1.txt"
  sf project retrieve start --manifest "$2" --target-org "$3" --output-dir "$4" > "$LOG" 2>&1
  if grep -q "Status: Succeeded" "$LOG"; then
    local N WARN; N=$(find "$4" -type f | wc -l | tr -d ' '); WARN=$(grep -ci "warning" "$LOG")
    echo "OK       $1: $N files${WARN:+ ($WARN warning lines, see $LOG)}" | sed 's/ (0 warning lines, see [^)]*)//'
  else echo "FAILED   $1: see $LOG"; grep -m5 -iE "error|status" "$LOG"; return 1; fi
}

dashboard_reports() { # dashboard_reports <label> <force-app> <org>  -- retrieves the reports the captured dashboards chart
  local D="$2" P="$W/$1-reports.xml"
  "$NODE" -e '
    const fs=require("fs"),path=require("path"),[dir,out]=process.argv.slice(1);
    const walk=d=>fs.existsSync(d)?fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name)):[path.join(d,e.name)]):[];
    const files=walk(dir), have=new Set(files.filter(f=>f.endsWith(".report-meta.xml")).map(f=>path.relative(path.join(dir,"reports"),f).replace(/\\/g,"/").replace(/\.report-meta\.xml$/,"")));
    const want=new Set();
    for(const f of files.filter(f=>f.endsWith(".dashboard-meta.xml")))
      for(const m of fs.readFileSync(f,"utf8").matchAll(/<report>([^<]+)<\/report>/g)) if(!have.has(m[1])) want.add(m[1]);
    if(!want.size){process.exit(3);}
    fs.writeFileSync(out,`<?xml version="1.0" encoding="UTF-8"?>\n<Package xmlns="http://soap.sforce.com/2006/04/metadata">\n    <types>\n${[...want].map(r=>"        <members>"+r+"</members>").join("\n")}\n        <name>Report</name>\n    </types>\n    <version>62.0</version>\n</Package>\n`);
    console.log([...want].join(", "));' "$D" "$P" > "$W/$1-reports.txt"
  case $? in
    3) echo "OK       $1 dashboard reports: all already captured";;
    0) echo "         $1 dashboard uses: $(cat "$W/$1-reports.txt")"; retrieve "$1-dashboard-reports" "$P" "$3" "$D";;
    *) echo "CHECK    $1 dashboard reports: could not read the dashboards";;
  esac
}

trim() { # trim every profile file under a force-app folder
  for F in "$1"/profiles/*.profile-meta.xml; do
    [[ -f "$F" ]] || continue
    printf '         %s: ' "$(basename "$F")"; "$NODE" scripts/trim-profile.js "$F" | tail -1
  done
}

echo "1) ExServ configuration"
rm -rf archive/exserv/force-app
retrieve exserv archive/exserv/exserv-archive.xml "$SRC" archive/exserv/force-app && dashboard_reports exserv archive/exserv/force-app "$SRC"
trim archive/exserv/force-app

echo "2) Anchor configuration"
rm -rf archive/anchor/force-app
retrieve anchor archive/anchor/anchor-archive.xml "$SRC" archive/anchor/force-app && dashboard_reports anchor archive/anchor/force-app "$SRC"
trim archive/anchor/force-app

echo "3) ExServ Maps area in $ENC"
rm -rf archive/exserv/enclave/force-app
retrieve enclave archive/exserv/enclave/enclave-archive.xml "$ENC" archive/exserv/enclave/force-app
trim archive/exserv/enclave/force-app

echo "4) ExServ data";            bash archive/exserv/data/export.sh "$SRC"
echo "5) Anchor data";            bash archive/anchor/data/export.sh "$SRC"
echo "6) ExServ Maps area data";  bash archive/exserv/enclave/data/export.sh "$ENC"

echo
echo "Done. Screenshot everything above. Then commit:"
echo "  git add archive/exserv archive/anchor && git commit -m \"ExServ and Anchor: as-built capture\" && git push"

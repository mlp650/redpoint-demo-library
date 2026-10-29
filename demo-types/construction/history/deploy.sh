#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../../.." && pwd)"
cd "$REPO_ROOT"
if [[ ! -f sfdx-project.json ]]; then
  echo "Run this from the redpoint-demo-library checkout." >&2
  exit 1
fi
if ! command -v sf >/dev/null 2>&1; then
  echo "Salesforce CLI (sf) was not found." >&2
  exit 1
fi
mkdir -p demo-types/construction/logs
MANIFEST="demo-types/construction/manifest/package.xml"
if [[ "${1:-}" != "--apply" ]]; then
  echo "This script applies the approved Construction metadata to build-sdo."
  echo "Run only after a successful validation and review:"
  echo "bash demo-types/construction/scripts/deploy.sh --apply"
  exit 2
fi
sf project deploy start --target-org build-sdo --manifest "$MANIFEST" --wait 20
sf org assign permset --target-org build-sdo --name Construction_Access_RPDemo

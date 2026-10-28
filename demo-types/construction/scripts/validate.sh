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
echo "VALIDATE ONLY: Construction metadata against build-sdo."
echo "No Salesforce metadata or data changes are applied by this dry run."
set +e
sf project deploy start --target-org build-sdo --manifest "$MANIFEST" --dry-run --wait 20 2>&1 | tee demo-types/construction/logs/validation.txt
status=${PIPESTATUS[0]}
set -e
if [[ $status -ne 0 ]]; then
  echo "Validation did not finish successfully. Review the output above. Do not deploy."
  echo "If the CLI reports an in-progress job, check that job rather than submitting another."
  exit "$status"
fi
echo "Review the Salesforce result: success requires Status: Succeeded and no component errors."
echo "Log: demo-types/construction/logs/validation.txt"

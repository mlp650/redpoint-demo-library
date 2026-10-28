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
sf project retrieve start --target-org build-sdo --manifest "$MANIFEST" --target-metadata-dir ../construction-curated-retrieval --zip-file-name construction-curated.zip --wait 20
echo "Retrieved to ../construction-curated-retrieval."
echo "Review and reconcile this snapshot before replacing kit files; never commit a full retrieved Admin profile."
echo "The dashboard is not yet in this manifest; add its exact API name after rebuilding it."

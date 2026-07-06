#!/usr/bin/env bash
# READ-ONLY probe — does the Cloud Run runtime SA already hold a role that can call Vertex?
# Touches NOTHING (no IAM changes). Use before considering an OPTIONAL deployed-live upgrade; the
# default deployed app is CACHED and needs no Vertex access. Local-live (run-local.bat) uses YOUR ADC
# and needs none of this.
#   Usage:  bash scripts/check_vertex_access.sh
set -euo pipefail

PROJECT="${PROJECT:-your-gcp-project}"
NUM="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"
SA="${NUM}-compute@developer.gserviceaccount.com"  # Cloud Run runtime = project default compute SA

echo "Project:    $PROJECT"
echo "Runtime SA: $SA"
echo "== Vertex-relevant role bindings (read-only) =="
roles="$(gcloud projects get-iam-policy "$PROJECT" \
  --flatten='bindings[].members' \
  --filter="bindings.members:serviceAccount:${SA}" \
  --format='value(bindings.role)' | grep -iE 'aiplatform|owner|editor' || true)"

if [ -n "$roles" ]; then
  echo "$roles"
  echo "-> the runtime SA can likely call Vertex. STILL verify europe-west1 reachability through the VPC."
else
  echo "  (none found)"
  echo "-> deployed-live would need ONE grant (a project owner runs):"
  echo "     gcloud projects add-iam-policy-binding $PROJECT \\"
  echo "       --member=serviceAccount:$SA --role=roles/aiplatform.user"
fi
echo ""
echo "Before any deployed-live flip: (1) the grant above, (2) confirm cross-region egress to"
echo "europe-west1 Vertex through the VPC, and (3) set a GCP BILLING BUDGET + alert — that budget is the"
echo "real denial-of-wallet circuit-breaker (the in-process rate limit + MAX_LIVE_CALLS are per-instance"
echo "backstops only). Local-live needs none of this."

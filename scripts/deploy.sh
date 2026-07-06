#!/usr/bin/env bash
# One-command deploy to authenticated Cloud Run — the EXACT command verified live 2026-06-23
# (the deploy prints the live service URL when it finishes).
#
# Adapted to a shared GCP project (locked: no IAM/SA/VPC creation): NO IAM changes, NO service-account
# or VPC/subnet creation — reuses existing resources only. Notes:
#   - region = europe-west3: an EU region with an existing subnet (org policy
#     the platform egress policy requires VPC egress, so we need a subnet). The demo is CACHED (no live Gemini),
#     so europe-west3 not hosting the 2.5 models is irrelevant; GOOGLE_CLOUD_LOCATION points Vertex at
#     europe-west1 for any future live-mode flip.
#   - --vpc-egress all-traffic: required by the egress policy.
#   - --build-service-account: an EXISTING builder SA (cloudbuild.builds.builder + artifactregistry.writer);
#     gcloud's auto-resolution of the build SA is None here and crashes, so we name it explicitly.
#   - runtime SA = the project default compute SA (no roles) — least privilege; the cached app needs none.
# All resource names are overridable via env vars (adapt for another project).
#
# PREREQ: gcloud auth login  (you need actAs on $BUILD_SA + run.developer on the project).
# Run from the cartographer/ repo root:  bash scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PROJECT="${PROJECT:-your-gcp-project}"
REGION="${REGION:-europe-west3}"
SERVICE="${SERVICE:-cartographer}"
NETWORK="${NETWORK:-your-vpc}"
SUBNET="${SUBNET:-your-subnet}"
VERTEX_LOCATION="${VERTEX_LOCATION:-europe-west1}"
BUILD_SA="${BUILD_SA:-projects/${PROJECT}/serviceAccounts/your-builder-sa@${PROJECT}.iam.gserviceaccount.com}"

if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
  echo "ERROR: no active gcloud account. Run:  gcloud auth login" >&2
  exit 1
fi
gcloud config set project "$PROJECT"

echo "== deploy (Cloud Build builds the Dockerfile; authenticated, not public; no IAM touched) =="
gcloud run deploy "$SERVICE" --source . --region "$REGION" \
  --no-allow-unauthenticated \
  --network "$NETWORK" --subnet "$SUBNET" --vpc-egress all-traffic \
  --build-service-account "$BUILD_SA" \
  --min-instances 0 --max-instances 3 --memory 1Gi --cpu 1 \
  --set-env-vars "GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=${PROJECT},GOOGLE_CLOUD_LOCATION=${VERTEX_LOCATION},CARTOGRAPHER_LLM_MODE=cached" \
  --quiet

URL="$(gcloud run services describe "$SERVICE" --region "$REGION" --format='value(status.url)')"
echo ""
echo "Deployed (authenticated): $URL"
echo "Verify with an identity token:"
echo "  TOKEN=\$(gcloud auth print-identity-token)"
echo "  curl -H \"Authorization: Bearer \$TOKEN\" $URL/api/health"
echo "Tear down:  gcloud run services delete $SERVICE --region $REGION"
echo ""
echo "== OPTIONAL: enable deployed-live (real-time Gemini on the deployed URL) =="
echo "Default stays CACHED (denial-of-wallet, deterministic, offline-reproducible). To flip to live:"
echo "  1) bash scripts/check_vertex_access.sh   # confirm/grant roles/aiplatform.user on the runtime SA"
echo "  2) set a GCP BILLING BUDGET + alert  (the REAL wallet circuit-breaker — required before live)"
echo "  3) redeploy with CARTOGRAPHER_LLM_MODE=hybrid in --set-env-vars (caps MAX_QUESTION_CHARS /"
echo "     MAX_OUTPUT_TOKENS / LIVE_RATE_LIMIT have safe defaults; override via env if needed)"
echo "  Local-live needs NONE of this — run-local.bat uses your own ADC."

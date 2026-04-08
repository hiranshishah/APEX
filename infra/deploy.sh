#!/bin/bash
# ── APEX Cloud Run Deployment Script ────────────────────────────
# Usage: bash infra/deploy.sh YOUR_PROJECT_ID
#
# Prerequisites:
#   1. Install gcloud CLI: https://cloud.google.com/sdk/docs/install
#   2. Run: gcloud auth login
#   3. Run: gcloud config set project YOUR_PROJECT_ID

set -e  # Exit on any error

PROJECT_ID=${1:-"your-project-id"}
REGION="us-central1"
SERVICE_NAME="apex-backend"
IMAGE="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo " APEX — Deploying to Cloud Run"
echo " Project: ${PROJECT_ID}"
echo " Region:  ${REGION}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Enable required Google Cloud APIs
echo "[1/5] Enabling Cloud APIs..."
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  containerregistry.googleapis.com \
  firestore.googleapis.com \
  secretmanager.googleapis.com \
  --project="${PROJECT_ID}"

# Build the Docker image
echo "[2/5] Building Docker image..."
gcloud builds submit ./backend \
  --tag "${IMAGE}:latest" \
  --project="${PROJECT_ID}"

# Deploy to Cloud Run
echo "[3/5] Deploying to Cloud Run..."
gcloud run deploy "${SERVICE_NAME}" \
  --image="${IMAGE}:latest" \
  --region="${REGION}" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=512Mi \
  --cpu=1 \
  --min-instances=0 \
  --max-instances=10 \
  --port=8080 \
  --set-env-vars="GOOGLE_PROJECT_ID=${PROJECT_ID}" \
  --project="${PROJECT_ID}"

# Get the service URL
echo "[4/5] Getting service URL..."
SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
  --region="${REGION}" \
  --format="value(status.url)" \
  --project="${PROJECT_ID}")

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo " ✓ Deployment complete!"
echo " Backend URL: ${SERVICE_URL}"
echo " Health check: ${SERVICE_URL}/health"
echo " API docs:     ${SERVICE_URL}/docs"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Deploy frontend to Firebase Hosting
echo "[5/5] Deploying frontend to Firebase Hosting..."
cd frontend
npm run build
npx firebase deploy --only hosting --project="${PROJECT_ID}"
cd ..

echo " ✓ Frontend deployed to Firebase Hosting"

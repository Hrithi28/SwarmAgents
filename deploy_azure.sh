#!/bin/bash
# ═══════════════════════════════════════════════════════════════════
#  SwarmIQ — Azure Container Apps Deployment Script
#  Run: chmod +x deploy_azure.sh && ./deploy_azure.sh
# ═══════════════════════════════════════════════════════════════════

set -e  # Exit on any error

# ── CONFIG — edit these ────────────────────────────────────────────
RESOURCE_GROUP="swarmiq-rg"
LOCATION="eastus"
ACR_NAME="swarmiqa$(shuf -i 1000-9999 -n 1)"   # unique ACR name
APP_NAME="swarmiq"
ENV_NAME="swarmiq-env"
IMAGE_NAME="swarmiq:latest"

# ── COLORS ────────────────────────────────────────────────────────
CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo ""
echo -e "${CYAN}  ⬡ SwarmIQ — Azure Container Apps Deployment${NC}"
echo -e "${CYAN}  ────────────────────────────────────────────${NC}"
echo ""

# ── STEP 0: Check prerequisites ──────────────────────────────────
echo -e "${YELLOW}[0/7] Checking prerequisites...${NC}"

if ! command -v az &> /dev/null; then
    echo -e "${RED}✗ Azure CLI not found. Install from: https://aka.ms/installazurecliwindows${NC}"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker not found. Install from: https://docker.com${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Azure CLI and Docker found${NC}"

# ── STEP 1: Azure Login ───────────────────────────────────────────
echo ""
echo -e "${YELLOW}[1/7] Logging into Azure...${NC}"
az login --only-show-errors
az account show --query "{Subscription:name, ID:id}" -o table
echo -e "${GREEN}✓ Logged in${NC}"

# ── STEP 2: Create Resource Group ────────────────────────────────
echo ""
echo -e "${YELLOW}[2/7] Creating Resource Group: ${RESOURCE_GROUP}...${NC}"
az group create \
    --name $RESOURCE_GROUP \
    --location $LOCATION \
    --only-show-errors
echo -e "${GREEN}✓ Resource group created${NC}"

# ── STEP 3: Create Azure Container Registry ───────────────────────
echo ""
echo -e "${YELLOW}[3/7] Creating Azure Container Registry: ${ACR_NAME}...${NC}"
az acr create \
    --resource-group $RESOURCE_GROUP \
    --name $ACR_NAME \
    --sku Basic \
    --admin-enabled true \
    --only-show-errors

ACR_LOGIN_SERVER=$(az acr show --name $ACR_NAME --query loginServer -o tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv)
echo -e "${GREEN}✓ ACR created: ${ACR_LOGIN_SERVER}${NC}"

# ── STEP 4: Build & Push Docker Image ────────────────────────────
echo ""
echo -e "${YELLOW}[4/7] Building and pushing Docker image...${NC}"

# Login to ACR
echo $ACR_PASSWORD | docker login $ACR_LOGIN_SERVER \
    --username $ACR_NAME \
    --password-stdin 2>/dev/null

# Build image
docker build -t $IMAGE_NAME .
docker tag $IMAGE_NAME $ACR_LOGIN_SERVER/$IMAGE_NAME
docker push $ACR_LOGIN_SERVER/$IMAGE_NAME

echo -e "${GREEN}✓ Image pushed: ${ACR_LOGIN_SERVER}/${IMAGE_NAME}${NC}"

# ── STEP 5: Create Container Apps Environment ─────────────────────
echo ""
echo -e "${YELLOW}[5/7] Creating Container Apps Environment...${NC}"
az containerapp env create \
    --name $ENV_NAME \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --only-show-errors
echo -e "${GREEN}✓ Environment created${NC}"

# ── STEP 6: Deploy Container App ─────────────────────────────────
echo ""
echo -e "${YELLOW}[6/7] Deploying SwarmIQ to Azure Container Apps...${NC}"

# Load env vars from .env if it exists
AZURE_KEY=""
AZURE_ENDPOINT=""
if [ -f ".env" ]; then
    AZURE_KEY=$(grep AZURE_OPENAI_API_KEY .env | cut -d '=' -f2)
    AZURE_ENDPOINT=$(grep AZURE_OPENAI_ENDPOINT .env | cut -d '=' -f2)
fi

az containerapp create \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --environment $ENV_NAME \
    --image $ACR_LOGIN_SERVER/$IMAGE_NAME \
    --registry-server $ACR_LOGIN_SERVER \
    --registry-username $ACR_NAME \
    --registry-password $ACR_PASSWORD \
    --target-port 8000 \
    --ingress external \
    --min-replicas 1 \
    --max-replicas 3 \
    --cpu 0.5 \
    --memory 1.0Gi \
    --env-vars \
        "AZURE_OPENAI_API_KEY=${AZURE_KEY}" \
        "AZURE_OPENAI_ENDPOINT=${AZURE_ENDPOINT}" \
        "AZURE_OPENAI_API_VERSION=2024-02-01" \
        "APP_ENV=production" \
    --only-show-errors

echo -e "${GREEN}✓ Container App deployed${NC}"

# ── STEP 7: Get Live URL ──────────────────────────────────────────
echo ""
echo -e "${YELLOW}[7/7] Fetching live URL...${NC}"
APP_URL=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.configuration.ingress.fqdn" \
    -o tsv)

echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✓ SwarmIQ is LIVE!${NC}"
echo ""
echo -e "${CYAN}  🌐 Demo URL:   https://${APP_URL}${NC}"
echo -e "${CYAN}  📡 API Docs:   https://${APP_URL}/api/docs${NC}"
echo -e "${CYAN}  ❤️  Health:    https://${APP_URL}/api/health${NC}"
echo -e "${CYAN}  🔌 WebSocket:  wss://${APP_URL}/ws/research${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════${NC}"
echo ""
echo -e "  Resource Group : ${RESOURCE_GROUP}"
echo -e "  Container ACR  : ${ACR_LOGIN_SERVER}"
echo -e "  App Name       : ${APP_NAME}"
echo ""
echo -e "${YELLOW}  Save your demo URL for hackathon submission!${NC}"
echo ""

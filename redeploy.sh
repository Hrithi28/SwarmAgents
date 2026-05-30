#!/bin/bash
# ═══════════════════════════════════════════════════════════════════
#  SwarmIQ — Quick Redeploy Script (after code changes)
#  Run: ./redeploy.sh
# ═══════════════════════════════════════════════════════════════════

RESOURCE_GROUP="swarmiq-rg"
APP_NAME="swarmiq"

# Get ACR name from existing app
ACR_LOGIN_SERVER=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.template.containers[0].image" -o tsv | cut -d'/' -f1)

ACR_NAME=$(echo $ACR_LOGIN_SERVER | cut -d'.' -f1)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv)

echo "🔨 Rebuilding image..."
echo $ACR_PASSWORD | docker login $ACR_LOGIN_SERVER --username $ACR_NAME --password-stdin 2>/dev/null
docker build -t $ACR_LOGIN_SERVER/swarmiq:latest .
docker push $ACR_LOGIN_SERVER/swarmiq:latest

echo "🚀 Updating Container App..."
az containerapp update \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --image $ACR_LOGIN_SERVER/swarmiq:latest \
    --only-show-errors

APP_URL=$(az containerapp show \
    --name $APP_NAME \
    --resource-group $RESOURCE_GROUP \
    --query "properties.configuration.ingress.fqdn" -o tsv)

echo ""
echo "✓ Redeployed! Live at: https://$APP_URL"

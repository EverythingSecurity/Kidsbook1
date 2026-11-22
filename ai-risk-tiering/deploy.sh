#!/usr/bin/env bash
# Usage: ./deploy.sh <app-name> [resource-group] [location]
set -euo pipefail
APP=${1:?usage: deploy.sh <globally-unique-app-name> [rg] [location]}
RG=${2:-rg-ai-risk-tiering}
LOC=${3:-eastus}
cd "$(dirname "$0")"

az group create -n "$RG" -l "$LOC" -o none
az deployment group create -g "$RG" -f infra/main.bicep -p appName="$APP" -o none

rm -f /tmp/airisk.zip
zip -qr /tmp/airisk.zip app requirements.txt -x '*/__pycache__/*'
az webapp deploy -g "$RG" -n "$APP" --src-path /tmp/airisk.zip --type zip

echo "Deployed: https://$APP.azurewebsites.net"
echo "Next: enable Entra ID sign-in (see README 'Secure access')."

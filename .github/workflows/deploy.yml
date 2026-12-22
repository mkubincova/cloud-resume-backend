name: Deploy backend

on:
  push:
    branches: [main]
  workflow_dispatch: # allows manual run from the Actions tab

permissions:
  id-token: write # needed for OIDC login
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: azure/login@v2
        with:
          client-id: ${{ secrets.AZURE_CLIENT_ID }}
          tenant-id: ${{ secrets.AZURE_TENANT_ID }}
          subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}

      - name: Deploy to Azure Functions
        uses: Azure/functions-action@v1
        with:
          app-name: mkubincova-resume-api
          package: .
          remote-build: true
# Remote state bootstrap

The backend example is a template only. Creating the state resource group/storage account costs money and is not automated here. After cost and ownership approval, bootstrap a dedicated private storage account, enable blob versioning/soft delete, restrict network access and initialize with Azure Entra authentication. Keep project states in separate blob keys. Never store backend keys in this repository.

# Azure Developer CLI schema snapshot

The [project schema](schemas/v1.0/azure.yaml.json) points to eight AI extension schemas. The Foundry service schema reaches seven additional documents. Every reference resolves locally at [the same Azure/azure-dev revision](https://github.com/Azure/azure-dev/tree/e8318ba38e3a91411f6af0091c351f2e5e9787bf). The [index](index.json) records each original path and Git blob hash, including the [MIT license](LICENSE).

These are reference contracts for offline validation. The 41 earlier reference repositories and 16 application source pins are unchanged. The additional publisher contributes only these schema files and the license. No extension was installed.

Start with the [Learn project reference](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/azd-schema). Identify the service host before selecting its schema. Local tools must resolve upstream URLs against this snapshot and hold unknown references. On a refresh, review the complete transitive set and validate the same application configurations before changing the pin.

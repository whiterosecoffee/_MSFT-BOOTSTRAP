# Microsoft Learn application index

[Microsoft Learn AI app templates](https://learn.microsoft.com/en-us/azure/developer/ai/intelligent-app-templates) · [Machine-readable index](index.json) · [Twin 01](../compatibility/twin-01)

This snapshot follows the building blocks and end-to-end solutions on the Learn page across its language sections. The page was updated on 24 August 2026. Repository revisions were checked on 28 December 2026. The broader gallery and the separate [reference catalog](../reference) are outside these counts.

## Building blocks

Learn lists six entries for five tasks. B01 and B03 use one Container Apps load balancer with different host applications. The guide links preserve the Learn destinations. The code links open the implementation at the recorded revision.

| ID | Language | Learn guide | Implementation | Host | Guide status |
|---|---|---|---|---|---|
| B01 | .NET | [Container Apps load balancing](https://learn.microsoft.com/en-us/dotnet/ai/get-started-app-chat-scaling-with-azure-container-apps) | [Program.cs](originals/openai-aca-lb/src/Program.cs) | A01 | Redirect · archived source |
| B02 | Python | [Filter documents by user permissions](https://learn.microsoft.com/en-us/azure/developer/python/get-started-app-chat-document-security-trim) | [manageacl.py](originals/azure-search-openai-demo/scripts/manageacl.py) | A04 | Direct |
| B03 | Python | [Container Apps load balancing](https://learn.microsoft.com/en-us/azure/developer/python/get-started-app-chat-scaling-with-azure-container-apps) | [Program.cs](originals/openai-aca-lb/src/Program.cs) · [setup](originals/azure-search-openai-demo/scripts/load-balance-aca-setup.sh) | A04 | Redirect · archived source |
| B04 | Python | [Exercise chat requests with Locust](https://learn.microsoft.com/en-us/azure/developer/python/get-started-app-chat-app-load-test-locust) | [locustfile.py](originals/azure-search-openai-demo/locustfile.py) | A04 | Direct |
| B05 | Python | [Use the Responses API with Entra ID](https://learn.microsoft.com/en-us/azure/developer/ai/get-started-azure-openai-starter-kit?pivots=python) | [responses_example_entra.py](https://github.com/Azure-Samples/azure-openai-starter/blob/b2da5ff262369c01c389c6d29cf7cd989c72c537/src/python/responses_example_entra.py) | Standalone | Direct |
| B06 | JavaScript | [API Management load balancing](https://learn.microsoft.com/en-us/azure/developer/javascript/ai/get-started-app-chat-scaling-with-azure-api-management) | [apim-policy.xml](originals/openai-apim-lb/apim-policy.xml) | A11 | Redirect · archived source |

Three guide URLs now lead to overview pages. [The historical .NET tutorial](https://github.com/dotnet/docs/blob/96153cdc749eb4f491d126e8d6c099590c355fb6/docs/ai/get-started-app-chat-scaling-with-azure-container-apps.md) identifies both A01 and the shared load balancer. The A04 setup script names the same balancer. B06 is a historical match to the API Management scenario. Its archived gateway policy is separate from the JavaScript client. The current redirect does not establish that they still work together.

| Additional source at the pinned commit | Paths | Used by | Repository status |
|---|---:|---|---|
| [openai-aca-lb](https://github.com/Azure-Samples/openai-aca-lb/tree/dd7831a93cc2474e15af38f6cbec834bfb7b8ff8) | [78](paths/openai-aca-lb.jsonl) | B01, B03 | Archived · MIT |
| [azure-openai-starter](https://github.com/Azure-Samples/azure-openai-starter/tree/b2da5ff262369c01c389c6d29cf7cd989c72c537) | [69](paths/azure-openai-starter.jsonl) | B05 | No license detected · source link only |
| [openai-apim-lb](https://github.com/Azure-Samples/openai-apim-lb/tree/8e19727b795e19cf27453a34c9e7a83f6c089276) | [45](paths/openai-apim-lb.jsonl) | B06 | Archived · MIT |

B02 and B04 come from A04 itself. The Python [authorization code](originals/azure-search-openai-demo/app/backend/core/authentication.py) and [ACL verification script](originals/azure-search-openai-demo/scripts/verify_search_index_acls.py) are included alongside the management script.

## Application templates

The task link opens unedited application code in this repository. Each project name opens the complete upstream tree at its pinned commit. The path counts link to the inventory for that revision. Archived samples remain available as historical examples. An unarchived repository has no implied support or compatibility guarantee.

| ID | Language | Task | Full project | Paths | Status |
|---|---|---|---|---:|---|
| A01 | .NET | [Search and chat over documents](originals/azure-search-openai-demo-csharp/app/backend/Program.cs) | [azure-search-openai-demo-csharp](https://github.com/Azure-Samples/azure-search-openai-demo-csharp/tree/3aaa94555e5273791274d2af10e991874276905e) | [289](paths/azure-search-openai-demo-csharp.jsonl) | Unarchived |
| A02 | .NET | [Contoso retail assistant](originals/contoso-chat-csharp-prompty/src/ContosoChatAPI/ContosoChatAPI/Program.cs) | [contoso-chat-csharp-prompty](https://github.com/Azure-Samples/contoso-chat-csharp-prompty/tree/e391028e8f149657bfc5ee1757a69e09777dd039) | [85](paths/contoso-chat-csharp-prompty.jsonl) | Archived |
| A03 | .NET | [Transcribe and summarize incident reports](originals/summarization-openai-csharp-prompty/src/SummarizationAPI/SummarizationAPI/Program.cs) | [summarization-openai-csharp-prompty](https://github.com/Azure-Samples/summarization-openai-csharp-prompty/tree/8cf3c29a465832ea8650a04ffa1198766083e78a) | [85](paths/summarization-openai-csharp-prompty.jsonl) | Archived |
| A04 | Python | [Search and chat over documents](originals/azure-search-openai-demo/app/backend/app.py) | [azure-search-openai-demo](https://github.com/Azure-Samples/azure-search-openai-demo/tree/9e8fe4299478c9d9512028e8483581bc79ab577d) | [663](paths/azure-search-openai-demo.jsonl) | Unarchived |
| A05 | Python | [Contoso creative writer](originals/contoso-creative-writer/src/api/main.py) | [contoso-creative-writer](https://github.com/Azure-Samples/contoso-creative-writer/tree/cf6387c349f100f8fd7ba6a48ba86f3b3952ccf8) | [187](paths/contoso-creative-writer.jsonl) | Renamed |
| A06 | Python | [Contoso retail assistant](originals/contoso-chat/src/api/main.py) | [contoso-chat](https://github.com/Azure-Samples/contoso-chat/tree/028921fe3209db3216075d34ced6c109de132533) | [203](paths/contoso-chat.jsonl) | Archived |
| A07 | Python | [Transcribe and summarize incident reports](originals/summarization-openai-python-promptflow/src/app.py) | [summarization-openai-python-promptflow](https://github.com/Azure-Samples/summarization-openai-python-promptflow/tree/2ae116a2fab5ee830d7fd31aa5c229f8a108a7af) | [68](paths/summarization-openai-python-promptflow.jsonl) | Archived |
| A08 | Python | [Analyze orders with an assistant](originals/assistant-data-openai-python-promptflow/src/copilot_sdk_flow/entry.py) | [assistant-data-openai-python-promptflow](https://github.com/Azure-Samples/assistant-data-openai-python-promptflow/tree/74419084b6a9e394d30dd5f097324e5f4f054886) | [67](paths/assistant-data-openai-python-promptflow.jsonl) | Archived |
| A09 | Java | [Search and chat over documents](originals/azure-search-openai-demo-java/app/backend/src/main/java/com/microsoft/openai/samples/rag/Application.java) | [azure-search-openai-demo-java](https://github.com/Azure-Samples/azure-search-openai-demo-java/tree/c803990ba638447e7630b26f19a9d7a74cd0b423) | [436](paths/azure-search-openai-demo-java.jsonl) | Unarchived |
| A10 | Java | [Multi-agent banking assistant](originals/agent-openai-java-banking-assistant/app/copilot/copilot-backend/src/main/java/com/microsoft/openai/samples/assistant/CopilotApplication.java) | [agent-openai-java-banking-assistant](https://github.com/Azure-Samples/agent-openai-java-banking-assistant/tree/deb8fa669ec1a88caf5b1c9d5558a9f6330867b3) | [259](paths/agent-openai-java-banking-assistant.jsonl) | Unarchived |
| A11 | JavaScript | [Search and chat over documents](originals/azure-search-openai-javascript/packages/search/src/app.ts) | [azure-search-openai-javascript](https://github.com/Azure-Samples/azure-search-openai-javascript/tree/a3cd81f2f2e9e02d65d1940f59f075ed14d4a88c) | [253](paths/azure-search-openai-javascript.jsonl) | Unarchived |
| A12 | JavaScript | [Azure OpenAI chat frontend](originals/azure-openai-chat-frontend/index.html) | [azure-openai-chat-frontend](https://github.com/Azure-Samples/azure-openai-chat-frontend/tree/617e50fd4928402c7d803311dc0545ec70b7ef0b) | [88](paths/azure-openai-chat-frontend.jsonl) | Twin 01 |
| A13 | JavaScript | [Serverless chat with LangChain.js](originals/serverless-chat-langchainjs/packages/api/src/functions/chats-post.ts) | [serverless-chat-langchainjs](https://github.com/Azure-Samples/serverless-chat-langchainjs/tree/263977144b2304fefb5a9740f85e110bfafe3c59) | [115](paths/serverless-chat-langchainjs.jsonl) | Unarchived |

A05 was listed as [agent-openai-python-prompty](https://github.com/Azure-Samples/agent-openai-python-prompty). GitHub resolves it to contoso-creative-writer. The index retains the original name. A12 is the smallest tracked tree by bytes, 358,163 across 88 files. Its browser client was built and tested locally.

## What a clone includes

- [templates](templates) contains 13 pinned Git submodules. [blocks](blocks) holds the three additional pinned sources. A normal clone includes the pins. Initializing a submodule retrieves its complete tracked source tree separately.
- [originals](originals) contains 185 unchanged files. These include the full A12 tree, selected code and original license files from the other 12 templates, and the two archived load balancers. This is the local reading copy. Use complete checkouts for builds. Relative links in partial copies can refer to files available only upstream.
- [paths](paths) indexes 2,798 application paths and 192 additional paths. Each JSON line holds the relative path, Git object ID, mode and byte length. The index records the origin, commit, tree, archive state, selected entry points and exact local file set.
- The keyless starter has no detected license in its tree. B05 retains the source pin and full path inventory. Its source files can be checked out from the publisher. The other 15 sources report MIT. Preserve the original notices and review any additional terms for individual assets.

## Inspect or retrieve one example

Run from the repository root with Python 3.12 and Git. The first command reconstructs each tree and verifies all local originals. In a Git checkout it also checks all 16 pins and any initialized working copies.

```sh
python3 -B bootstrap/catalog.py
python3 -B bootstrap/catalog.py B03
python3 -B bootstrap/catalog.py A04 --find manageacl
git submodule update --init --depth 1 -- bootstrap/templates/azure-search-openai-demo
python3 -B bootstrap/catalog.py
```

To fetch the entire Learn set without the broader reference collection, use `git submodule update --init --depth 1 -- bootstrap/templates bootstrap/blocks`. Inspect setup scripts before running them. Deployment and load generation may incur charges.

## Refresh one application

Use `python3 -B bootstrap/catalog.py A12 --drift` to compare the pinned revision with the live default branch. The command reads remote metadata only. Exit codes are 0 for unchanged, 1 for drift and 2 for an unavailable lookup. Check Learn separately for changes to its listings.

Review the candidate in a separate checkout. Update the affected source record, path inventory, Git link and selected originals together. Preserve notices and previous versions in Git. Recompute tree identity, run the unchanged example first and compare the twin before accepting the update. See [review criteria](../review.md).

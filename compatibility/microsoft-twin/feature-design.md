# How a component fits the Microsoft application twin

**Question.** Can a new capability preserve the observable behavior of a pinned Microsoft application and return enough evidence to improve its design?

The smallest working control is the [A12 browser client](../../bootstrap/originals/azure-openai-chat-frontend). The second control uses selected chat handlers from the [A04 Python application](../../bootstrap/originals/azure-search-openai-demo/app/backend). The host, adapter and evaluator are local test code. The originals have their own revision, inventory and byte checks.

## What Learn supplies

[Microsoft Learn](https://learn.microsoft.com/en-us/azure/developer/ai/intelligent-app-templates) names 13 end-to-end applications and links five starter tutorials. Our choice of A04 follows the [Python tutorial](https://learn.microsoft.com/en-us/azure/developer/python/get-started-app-chat-template) and its related permissions and load-test examples. The other tutorials cover [.NET](https://learn.microsoft.com/en-us/dotnet/ai/get-started-app-chat-template), [Java](https://learn.microsoft.com/en-us/azure/developer/java/ai/get-started-app-chat-template), [JavaScript](https://learn.microsoft.com/en-us/azure/developer/javascript/ai/get-started-app-chat-template) and [LangChain.js](https://learn.microsoft.com/en-us/azure/developer/javascript/ai/get-started-app-chat-template-langchainjs). The page supplies no compatibility ranking.

The [catalog](../../bootstrap/README.md) identifies the originals, archived templates and redirected guides. The [second check](learn-observation.json) found all 16 recorded source revisions, trees, default branches and archive flags unchanged. Five applications are archived. A match establishes a stable control at that revision. Service availability, cost, throughput, model quality and ongoing maintenance remain unmeasured.

## Which parts can be shared?

| Desired outcome | Application objects and code anchors | Candidate functions |
|---|---|---|
| Answer from documents | A01 `ReplyAsync`, A04 `ChatReadRetrieveReadApproach`, A09 `chatStream`, A11 `/chat` | Capture, retrieve, generate, display |
| Answer for a customer | A02 `GetResponseAsync`, A06 `get_response` | Capture, customer context, retrieve, generate |
| Summarize an incident | A03 `GetResponseAsync`, A07 `flow_entry` | Obtain audio, transcribe, summarize |
| Draft an article | A05 `create_article` | Research, compose, revise |
| Analyze orders | A08 `flow_entry_copilot_assistants` | Capture, select a tool, generate |
| Select a banking specialist | A10 `openAIAsk` | Capture, route, select a tool, generate |
| Maintain a conversation | A12 `ChatComponent` | Capture, history, transport, display |
| Chat through a function | A13 `postChats` | Capture, history, retrieve, generate, display |

The functional groupings are our interpretation. [Build](build.py) checks that every named code anchor occurs in an indexed original. An anchor can identify an import or entry point. It does not prove execution. B01 and B03 share the Container Apps load balancer in different hosts. B02 and B04 add document filtering and load testing to A04. B05 is a standalone keyless access example. B06 points to the archived API Management example. Keep each host relationship separate.

## How a design becomes a test

```mermaid
flowchart TD
    G["Goal and constraints"] --> F["Reusable capabilities"]
    F --> O["Operations and fields"]
    P["Microsoft source pins"] --> O
    P --> C["Original controls"]
    O --> M["Assembled twin"]
    C --> E["Compare requests and visible replies"]
    M --> E
    E --> V{"Evidence valid for this run?"}
    V -->|No| H["Hold for review"]
    V -->|Yes| D{"Behavior preserved?"}
    D -->|Yes| K["Keep the specific result"]
    D -->|No| R["Reopen affected requirement"]
    R --> O
```

Each [object](objects.json) has one identity, a revision, a purpose, a source pointer and typed links. The three scopes inherit from `system`. An application maps to a goal and its functions. An operation specifies input, output, acceptance, counterexample and field dependencies. Each field identifies the implementation that uses it and the declaration where known. The same field is referenced throughout the graph.

| Boundary | Operations | What a replacement must preserve |
|---|---|---|
| Draft to ordered history | `intake`, `history` | Empty input, suggestions, roles, previous messages and two trailing line breaks on the previous answer. [History builder](../../bootstrap/originals/azure-openai-chat-frontend/src/utils/index.ts) |
| History to outgoing message | `request` | A12 uses POST, ordered messages, a flat context and the stream flag. [Defaults](../../bootstrap/originals/azure-openai-chat-frontend/index.html) · [Client request](../../bootstrap/originals/azure-openai-chat-frontend/src/core/http/index.ts) |
| Client request to Python request | `select`, `nest` | Route streaming traffic to `/chat/stream` and pass only the five supported options under `context.overrides`. [Mapping](adapter.py) |
| Python request to typed frames | `serve` | Preserve message order, host identity and expected settings. [Routes](../../bootstrap/originals/azure-search-openai-demo/app/backend/app.py) · [Response logic](../../bootstrap/originals/azure-search-openai-demo/app/backend/approaches/chatreadretrieveread.py) |
| Typed frames to visible answer | `translate`, `stream`, `format` | Map `response.output_text.delta` into `choices[0].delta.content`. Keep private diagnostics server-side. Hold unsupported output before data loss. [Original parser](../../bootstrap/originals/azure-openai-chat-frontend/src/core/parser/index.ts) |
| Partial answer to recovery | `failure`, `reset` | Report the error separately and clear prior context on reset. [Client](../../bootstrap/originals/azure-openai-chat-frontend/src/components/chat-component.ts) |

The client assembly describes seven operations and requires an external responder. The four-operation join fills that boundary. The combined lifecycle has 11 operations and ten handoffs. [assemble.py](assemble.py) checks order, field ownership, dependencies and port compatibility. The data model describes how to compose the behavior. The [test driver](exercise.py) executes a bounded comparison.

## What the test established

| Comparison | Observation | Consequence |
|---|---|---|
| [Original vs. independent client](../twin-01/results.json) | 27 matching checkpoints. Removing two line breaks changed the follow-up request despite the same display. | Compare requests as well as the screen. |
| Direct A12 to A04 | The `/chat` handler returned HTTP 200 with JSON, no overrides and no stream. A12 displayed an error. | Reopen the direct connection. |
| Local adapter | A04 received `retrieval_mode`, `top`, `semantic_ranker`, `semantic_captions` and `suggest_followup_questions`. The original and twin sent identical requests and displayed the same replies. Message counts were 1, 3, 1 across the three sends. | Keep the tested plain-text case. |
| Single-field variant | Set only `field-request-context-top` to two. Both the browser and the Python handler reported two for all three sends. All other request and result fields matched. | Reuse the same adapter and server for this variation. The fixed provider cannot measure retrieval quality. |
| [Recorded A04 reply](fixtures/README.md) | Mapping only the envelope into one frame lost the answer, citation and next question. Replacing the digit in the citation filename with a letter restored the answer and citation count. The question remained absent. | The A12 parser treats a digit in a chunk as a step marker. The real adapter holds rich replies. The one-character probe is diagnostic only. |
| [Return to the existing model](exchange.json) | The typed workflow and local interpreter kept two checks and reopened two. A stale run was held. | Request revision without closing the case. |

[control.py](control.py) verifies the Python blobs and mounts only the selected original declarations and methods. Identity, session and the final provider are fixtures. The test inspects the options received by that provider and buffers the resulting records locally. It does not exercise cloud retrieval, authorization, network streaming latency or live inference.

## Return contract and next change

The catalog in [model.json](model.json) uses typed methods, ports and assemblies. The [case](case.json) preserves purpose, methods, handoffs, alternatives, evidence and open obligations. The [exchange](exchange.py) binds the existing recovery model to a request with a run identifier, required checks and supported checks. A typed final result must match the run, sender, type and content. The existing model returned `revise` with no external effects. The adapter is the intervention. The interoperability problem remains addressable independently.

The [handoff](handoff.json) maps each object to a classed intent record and its source pointer. Follow `intent-msft-<key>.json#/id` back to the matching object. In an isolated index, the writer creates operations before the fields they own, then attaches the field dependencies using the current revisions. Writer revisions represent index edits. The graph's revision identifies the modeled behavior. The [rehearsal](rehearsal.json) verifies all relationships and the reconstructed model. It supplies no live registration receipt.

**Next test.** Preserve the exact original citation name and the suggested question. Compare both renderers, then click the suggestion and compare the next request. Hold output if any text, reference or next action is lost. Keep this variant separate until it passes.

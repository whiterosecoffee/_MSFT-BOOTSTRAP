# Microsoft Bootstrap

Start with an unchanged Microsoft Learn application, reconstruct a small part of its behavior, and compare what each client displays and sends. This independent repository keeps source material separate from experiments.

| Scope | What lives here |
|---|---|
| **[Microsoft Bootstrap](bootstrap/README.md)** | Six building-block listings covering five tasks and all 13 end-to-end solutions from [Microsoft Learn](https://learn.microsoft.com/en-us/azure/developer/ai/intelligent-app-templates). |
| **[Microsoft Reference](reference/README.md)** | The earlier 41 source repositories, skill examples, documentation and comparison projects. |
| **[Compatibility Testing](compatibility/README.md)** | Independent twins, local test services, the earlier skill tests and observed results. |

## Find a Microsoft component

[Source guide](compatibility/microsoft-twin/components/guide.md) · [Reusable classes and examples](compatibility/microsoft-twin/components/README.md) · [Contract comparison](compatibility/microsoft-twin/components/feature-design.md)

The component index links the Learn samples to 74 code locations. It covers 49 AgentSchema types, the Azure Developer CLI project and AI extension schemas, and documented agent and workflow capabilities. Treat each schema as specific to its consumer.

## Microsoft application twin

[Start with the component map](compatibility/microsoft-twin/README.md) · [Architecture](compatibility/microsoft-twin/feature-design.md) · [Case and evidence](compatibility/microsoft-twin/case.json)

The [second Learn check](compatibility/microsoft-twin/learn-observation.json) matched all 16 source pins. The [intent graph](compatibility/microsoft-twin/objects.json) connects 225 objects through 604 links. A local comparison joined A12 to selected A04 Python handlers. Plain chat passed through an adapter. Direct requests and rich responses still need work.

Trace a setting from its intent identifier to its Microsoft source and affected tests.

```sh
python3 -B compatibility/microsoft-twin/audit.py --trace field-request-context-top
```

## First working comparison

[Twin 01](compatibility/twin-01/README.md) reconstructs the client behavior of the [Azure OpenAI chat frontend](bootstrap/originals/azure-openai-chat-frontend). Both clients matched at **27 checkpoints** in Chromium. Dropping two line breaks produced an identical display but changed the next request. The comparison caught it.

[![The unmodified sample and Twin 01 completing the same two-turn refund conversation](compatibility/twin-01/comparison.png)](compatibility/twin-01/README.md)

Run the side-by-side demo from a normal clone using Python 3.12 and Node.js 24 with npm. The command verifies the originals, installs locked dependencies in a temporary copy, builds the original, and starts a local server. Open the loopback URL it prints. Stop with Ctrl+C.

```sh
python3 -B compatibility/twin-01/demo.py
```

No Azure account or model is required. The demo uses synthetic replies and two recorded responses from Microsoft's own test data. [Review results](compatibility/twin-01/results.json) · [Reproduce checks](compatibility/twin-01/README.md) · [Review scope](review.md)

## Source coverage

As of 28 December 2026, the Learn snapshot contains 16 commit-pinned Git submodules and indexes 2,990 paths. It includes 185 unchanged source files in a normal clone, including all 88 files of the first application. The other complete repositories are available through their pins. Five of the 13 templates are archived. [The index](bootstrap/README.md) identifies these, one rename and three redirected guide links.

Inspect a template by identifier, then initialize only the submodule you need. A recursive clone also retrieves the much larger reference collection.

```sh
python3 -B bootstrap/catalog.py
python3 -B bootstrap/catalog.py A04
```

[Source metadata](bootstrap/index.json) · [Project state](state.json) · [Contribution guidance](AGENTS.md)

# Microsoft application twin

**The pinned sources are reproducible. The two applications need translation to exchange a plain chat message.** A direct request returned HTTP 200 while the browser showed an error. A local adapter preserved the settings and message history for a question, a follow-up and a reset. A recorded reply containing a citation still needs a richer presentation contract.

[Architecture and component map](feature-design.md) · [Model](model.json) · [Case and handoffs](case.json) · [Browser evidence](results.json) · [Feedback](exchange.json) · [Audit](audit.json)

## Find a reusable Microsoft element

The [component guide](components/guide.md) links all 13 applications and six building-block listings to code, then maps agent types and deployment schemas. [Compare consumer requirements](components/feature-design.md) before copying an agent definition.

The [original handoff](handoff.json) and [rehearsal](rehearsal.json) are historical evidence for the recorded writer version. A stricter reader can reject its relationship types and scalar pointers. Validate a fresh projection against the receiving index before admission.

## Start with the decision

| To answer | Start here | What to follow |
|---|---|---|
| What outcome are we trying to deliver? | [Object graph](objects.json) | Follow `parent` to the system, then `maps_to` or `implements` for reusable capabilities. |
| What should I change and retest? | [Reverse index](reverse.json) | Follow `incoming` for consumers and `sources` for code anchors. Only `depends_on` triggers the automatic recheck list. |
| How can I reuse the pieces? | [Three assemblies](objects.json) and [assembler](assemble.py) | Select `recipe-client`, `recipe-join` or `recipe-conversation` in the graph. Inspect the bound operations in [model.json](model.json). |
| Which decisions are supported? | [Case](case.json) and [return](exchange.json) | Keep the verified client and bounded adapter comparison. Reopen direct interoperability and preservation of rich responses. |
| Can the intent system read the result? | [Handoff](handoff.json) and [writer rehearsal](rehearsal.json) | Check each typed record, source pointer and link. The rehearsal used an empty disposable index. Live registration is outstanding. |

The graph contains **225 objects and 604 directed links**. All objects reach one root. The index covers 13 application templates, six building-block entries for five capabilities, five tutorials, 16 Learn source pins and 41 separate reference pins. The 93,315 tracked paths remain in their existing inventories. A path can identify its repository and revision even where no deeper behavior has been modeled. Only the A12 client and selected A04 handlers have been exercised together.

## Follow a field in both directions

The sample page sets the retrieval count to three. The request operation sends it, and the Python handler consumes it under `context.overrides.top`. A test changed just this field to two in memory. The rebuilt browser client sent two on all three requests and the Python handler received two each time. Every other observed request field and rendered reply matched the control. The adapter, server pin and original-source check stayed unchanged. The affected checks cover the client, direct request, adapted request and return to the model.

Run from the repository root with Python 3.12. The first four commands use the standard library and the checked-in indexes. The audit compares the [saved Learn check](learn-observation.json) with the inventory. It does not poll the network.

```sh
python3 -B compatibility/microsoft-twin/audit.py
python3 -B compatibility/microsoft-twin/audit.py --trace 'intent-msft-field-request-context-top.json#/id'
python3 -B compatibility/microsoft-twin/audit.py --trace Azure-Samples/azure-openai-chat-frontend/index.html
python3 -B compatibility/microsoft-twin/audit.py --trace Azure-Samples/azure-search-openai-demo/app/backend/app.py
```

## Reproduce the local experiment

Use Node.js 24 with npm. Dependency installation requires a package registry or populated caches. Builds use disposable copies. The test intercepts local browser requests and runs selected Python handlers inside Quart with a fixed provider. No Azure resources or API keys are required.

```sh
python3 -m venv .venv-msft
.venv-msft/bin/python -m pip install -r compatibility/microsoft-twin/requirements.txt
.venv-msft/bin/python -m playwright install chromium
.venv-msft/bin/python -B compatibility/twin-01/compare.py
.venv-msft/bin/python -B compatibility/microsoft-twin/exercise.py
```

Use `--chromium /path/to/chromium` to select an installed browser. The direct failure and nine refusals are expected observations. An unexpected result stops the test. A green run confirms those observations, including the known failures.

## Reassemble and verify the return

From this directory, compare each generated output with its committed counterpart before replacing it. Only `build.py` rewrites [objects.json](objects.json) and [reverse.json](reverse.json) directly.

```sh
python3 -B build.py
python3 -IB assemble.py objects.json | cmp - model.json
python3 -B case.py | cmp - case.json
python3 -B project.py | cmp - handoff.json
python3 -B audit.py | cmp - audit.json
```

With access to the existing digital twin definitions, set `CAPSULE_DIRECTORY` to the directory with the model, schema, contract and scenarios. Set `TWIN_TEMPLATE` to the template file and `OWNER_DIRECTORY` to the directory holding the reviewed Linux writer and its schemas. These are optional external inputs for interoperability checks. Do not copy private records into this repository.

```sh
python3 -m venv .venv-return
.venv-return/bin/python -m pip install -r ../skills-lab/requirements-1.29.txt
.venv-return/bin/python -B exchange.py "${CAPSULE_DIRECTORY:?}" | cmp - exchange.json
.venv-return/bin/python -B case.py "${TWIN_TEMPLATE:?}" | cmp - case.json
.venv-return/bin/python -B project.py --owner "${OWNER_DIRECTORY:?}" | cmp - rehearsal.json
```

Repeat the exchange in a separate environment using [1.26](../skills-lab/requirements-1.26.txt). Both versions produced the same return and matched ten existing scenarios. The interpreter uses the supplied data model and a local typed workflow. The project script copies only the verified writer and two schemas to a temporary directory. It reads the staged records back there and reassembles the same twin from the returned links and the referenced public objects. It cannot update the supplied index.

# Microsoft component catalog

[Find a code boundary or class](guide.md) · [Compare contracts](feature-design.md) · [Look up an ID](index.json) · [Inspect results](checks.json)

Start with the intended output. Locate the sample that produces it. Check the contract of the component that will read it before reusing a field.

**One example matters immediately.** A prompt with a name, kind and instructions passed the pinned Foundry project agent schema but failed the Azure AI agent service schema. Adding a model string reversed those two results. A legacy manifest also passed validation while the prompt inside it lacked its required model. These checks use local schema fragments. No service was provisioned.

## What is included

| Layer | Measured coverage | Source |
|---|---|---|
| Learn templates | 13 applications and six building-block listings. Five blocks are distinct. 37 labels describe example hosting, technologies and models. | [Profiles](profiles.json) · [Microsoft Learn](https://learn.microsoft.com/en-us/azure/developer/ai/intelligent-app-templates) |
| Code | 74 selected behavior anchors, 42 distinct entry files and 659 named declarations in 72 files across five languages. This includes 40 classes and 17 interfaces. | [Source guide](guide.md) · [Symbol locations](code.json) |
| Agent definitions | All 49 types at the pin, 143 directly declared properties and 176 property paths including nested shapes. 70 references include 23 inheritance links. | [Types](types.json) · [Examples](examples.json) |
| Deployment | 16 schemas, 97 named definitions, 948 property paths and 172 resolved references. All 16 sample project files passed structural validation. | [CLI schemas](../../../reference/contracts/azure-dev/README.md) · [Lookup](deployment.json) |
| Skills | 1,422 indexed paths in the Microsoft ecosystem sources, including the separately identified comparison material. Checked the 207 bundled headers and bodies for basic structure. Three contain extra keys. | [Skill metadata](skills.json) · [Earlier consumer tests](../../skills-lab/README.md) |
| Reusable patterns | 77 local mappings for agents, workflows, skills, project configuration and optional twin representations. Each records an input, output, control and Microsoft source. | [Patterns](patterns.json) · [Source URLs](profiles.json) |

The index has **344 addresses**. Nineteen reuse the existing application and building-block IDs. The other 325 extend the [original object graph](../objects.json). Field names, symbols and inventory paths are addressable inside these records. They are not counted again as goals.

## Try a lookup

Use Python 3.12 from this directory. The verifier reads local files, resolves schema references offline and checks that all generated outputs match. Installing packages requires a populated cache or registry access.

```sh
python3 -m venv .venv-components
.venv-components/bin/python -m pip install -r requirements.txt
.venv-components/bin/python -B components.py
.venv-components/bin/python -B components.py --trace listing/a04
.venv-components/bin/python -B components.py --trace symbol/ChatController
.venv-components/bin/python -B components.py --trace type/PromptAgent
.venv-components/bin/python -B components.py --trace azd/Agent.json/PromptAgent
.venv-components/bin/python -B components.py --trace pattern/handoff
.venv-components/bin/python -B components.py --trace skill/azure-active-directory-b2c
```

For a reverse lookup try `label/search`, `type/AgentDefinition` or `object/fn-retrieve`. A source name can have several occurrences. For example, the two Java controllers and the TypeScript chat controller remain distinct because their repository, file and line differ.

The keyless example B05 has no detected license in its tree. This repository retains the [structural extract](keyless.json) and source hashes. Supply `--starter /path/to/pinned/azure-openai-starter` to reparse the published files at their recorded revision. Without that input, the audit compares the recorded hashes to the inventory. `--write` regenerates the derived files after a reviewed change.

The source scanner covers all bundled application files and the three B05 entry files. It parses declarations in C#, Java, JavaScript, TypeScript and Python. It also reads deployment and Prompty keys, selected Bicep declarations and API Management tag names. The larger source inventories remain searchable by path. Eleven applications have source evidence only. This review ran no cloud deployments, package scripts from the samples, live skill activations or load tests.

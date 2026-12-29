# Choosing a Microsoft contract

An application designer needs to know which shape the next consumer accepts. A matching class name or HTTP status alone can hide a lost setting or an unusable result.

## Select by destination

| Intended use | Contract to inspect | Deciding observation |
|---|---|---|
| Author a reusable agent template | [AgentManifest](../../../reference/originals/microsoft--AgentSchema/schemas/v1.0/AgentManifest.yaml) | This parameterized envelope is a legacy format for current CLI initialization. Validate the inner definition independently. |
| Describe a direct agent | [AgentDefinition](../../../reference/originals/microsoft--AgentSchema/schemas/v1.0/AgentDefinition.yaml) plus PromptAgent, ContainerAgent or Workflow | Read the discriminator first. Inheritance adds base requirements to those declared on the subtype. A sample can pass the base without satisfying the concrete type. |
| Initialize a current CLI project | [Project schema](../../../reference/contracts/azure-dev/schemas/v1.0/azure.yaml.json) and the chosen service host | Resolve an inline definition or the direct definition at an explicit file reference. Preserve the host and schema identity through the handoff. |
| Compare a Microsoft Learn app | [Learn catalog](../../../bootstrap/README.md) and [source anchors](guide.md) | Verify what the pinned implementation actually sends, receives and displays. Some Learn examples are archived. Model labels describe the listed samples. |
| Compose work | [Agent capabilities](https://learn.microsoft.com/en-us/agent-framework/agents/) and [workflow capabilities](https://learn.microsoft.com/en-us/agent-framework/workflows/) | Prefer the simplest method meeting the requirement. Introduce more agents only when coordination adds a measurable benefit. |
| Package reusable instructions | [Agent Skills](https://learn.microsoft.com/en-us/agent-framework/agents/skills) | Validate the name, description and instruction body. Treat optional resources and scripts separately. Test the exact loader. |
| Exchange a twin graph | [DTDL model](https://learn.microsoft.com/en-us/azure/digital-twins/concepts-models) and [instance graph](https://learn.microsoft.com/en-us/azure/digital-twins/concepts-twins-graph) | A read-only representation can map interfaces, properties, components and relationships. The application twin has its own behavior and does not require the Azure Digital Twins service. |

See Microsoft's [agent YAML guidance](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-yaml-reference), [CLI development guide](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/cli-agent-development) and [orchestration guidance](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns/). These are separate provider and product contracts. The source assignments and acceptance tests in this catalog are local analysis.

## A change that reverses the result

| Local fragment | AgentSchema PromptAgent | CLI azure.ai.agent service fragment | Foundry project Agent.json item |
|---|---|---|---|
| Name, prompt kind and instructions | Fails without model | Fails without model | Passes |
| Add a nonempty model string | Passes | Passes | Fails on the additional field |

The [two CLI fragments](deployment.json) use different schemas. This result concerns these two small inputs and pinned revisions. It does not imply service readiness. The application should retain a shared intent and select a consumer-specific projection. If a required field has no permitted destination, record the missing binding and stop that projection. Do not silently drop the field.

## Reconstruct a review

1. Select a key in [index.json](index.json). Resolve its anchor in [the parent graph](../objects.json). Follow the declared source, version and expected result.
2. For a class, follow all inherited declarations and referenced schemas. Start with the corresponding [example](examples.json). It proves shape only. Never use placeholders as secrets, endpoint names or defaults.
3. Compare one change at a time. Check the selected subtype, the recipient's schema and an unaffected sibling. Record rejected shapes and do not turn unsupported values into permission.
4. Trace the result to both consumers. The [original case](../case.json) still holds direct chat and rich responses. No new evidence here closes those claims.

## Reading the records

- The [source index](code.json) stores symbols as kind, qualified name, first line, last line and recognized parameter names. Follow the source's repository and commit. Symbols describe declarations, not a runtime call graph. The source guide links each selected role to a specific line.
- The [agent type index](types.json) uses property pointers relative to each source schema. Nested required flags are relative to their containing object. Inherited fields identify the declaring type. Each example is independently checked at its named type.
- The deployment index preserves each named definition in its document namespace. Conditional and alternative requirements remain at their original locations. Resolve unknown references only after reviewing new source bytes.
- The [pattern index](patterns.json) keeps each applicability check next to its ports. Its source keys resolve through [profiles.json](profiles.json). Reverse links suggest what to review. They do not establish behavioral equivalence.
- The skill index records field names and structural findings. Inspect the original only when needed. Syntax checks do not establish whether a given runtime accepts an extension or whether a skill behaves correctly.

**Reopen** when an upstream revision, input, required field, binding or comparison result changes. Preserve the current control and create a separate candidate before a change to the original.

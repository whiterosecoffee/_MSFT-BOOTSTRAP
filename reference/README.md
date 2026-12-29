# Microsoft Reference

This is the earlier collection of 39 Microsoft ecosystem sources and two GitHub comparison projects. [The application set](../bootstrap/README.md) has its own index. The API Management archive refers to the [AI Gateway project](upstream/Azure-Samples/AI-Gateway) in this collection.

[Catalog](CATALOG.md) · [Learn skills](originals/MicrosoftDocs--Agent-Skills/skills) · [Skill creator](originals/MicrosoftDocs--mcp/skills/microsoft-skill-creator/SKILL.md) · [Licenses](ORIGINS.md) · [Maintenance](review.md)

[Azure Developer CLI contracts](contracts/azure-dev/README.md) add the project schema and all fifteen referenced AI schema files as a separate, pinned reading copy.

## Contents

| Location | Contents |
|---|---|
| [upstream](upstream) | 39 pinned Git submodules under [Microsoft](upstream/microsoft), [MicrosoftDocs](upstream/MicrosoftDocs), [Azure](upstream/Azure), [Azure-Samples](upstream/Azure-Samples) and [OfficeDev](upstream/OfficeDev). Two archived repositories are labeled historical in the catalog. |
| [comparisons](comparisons/github) | Two separate GitHub projects for comparison, Spec Kit and Awesome Copilot. |
| [reference](originals) | 315 verified files from six projects, including licenses and notices. Available in an ordinary clone. |
| [corpus](corpus) | A searchable inventory of 90,325 Git paths with object IDs and modes. |
| [skills](../compatibility/skills-lab/skills) and [evals](../compatibility/skills-lab/evals) | The lab's own example and evaluation fixtures. |

## Get one upstream project

Run these Git commands from the repository root. Start with a normal clone. The local checks use the included reference files. If you need a whole upstream repository, initialize only the relevant path. For example, the first command checks out the Learn skill creator at the recorded commit. The second lists all pins.

```sh
git submodule update --init --depth 1 -- reference/upstream/MicrosoftDocs/mcp
git submodule status --cached
```

Submodules keep ownership and history separate. A recursive clone could download several very large repositories. The Azure SDK source link covers its entire repository, while its local path index covers only two folders.

## Find a starting point

| Task | Starting source | Useful output |
|---|---|---|
| Create a skill from Microsoft Learn | [Microsoft Skill Creator](https://github.com/MicrosoftDocs/mcp/tree/main/skills/microsoft-skill-creator) · [Learn MCP](https://learn.microsoft.com/en-us/training/support/mcp-get-started) | A small local procedure with references to current documentation |
| Reuse a service skill | [Azure Agent Skills](https://learn.microsoft.com/en-us/training/support/agent-skills) · [source](https://github.com/MicrosoftDocs/Agent-Skills) | 201 packages at the selected revision |
| Scaffold and validate | [Skill creator scripts](https://github.com/microsoft/skills/tree/main/.github/skills/skill-creator/scripts) · [test harness](https://github.com/microsoft/skills/tree/main/tests) | A folder, metadata checks and test patterns |
| Build a workflow | [Builder guidance](https://learn.microsoft.com/en-us/agent-framework/get-started/build-with-coding-agents) · [runtime skills](https://learn.microsoft.com/en-us/agent-framework/agents/skills) | Builder instructions for the coding agent and separate executable SDK examples |
| Check a contract | [AgentSchema](https://github.com/microsoft/AgentSchema/tree/main/schemas/v1.0) | A base manifest check plus validation of the concrete agent type |
| Compare outcomes | [Waza](https://github.com/microsoft/waza) · [Agent Framework examples](https://github.com/microsoft/Agent-Framework-Samples) | Scenario, evaluation criteria and evidence |
| Extend to another host | [Microsoft 365 templates](https://github.com/microsoft/m365-agent-templates) · [Azure starter](https://github.com/Azure-Samples/azd-ai-starter-basic) | Optional deployment targets with separate prerequisites |

The links above track upstream. [The catalog](CATALOG.md) links to exact commits. [Source pins](sources.lock.json) and [file checksums](baseline.lock.json) define this snapshot.

## Search the collection

Run these commands from the repository root.

```sh
python3 -B reference/inventory.py --verify
python3 -B reference/inventory.py --repo microsoft/agent-framework workflows
python3 -B reference/sources.py verify
```

## Snapshot coverage

- 41 repositories, including auxiliary GitHub projects, archived sources and community submissions. The 90,325 indexed paths cover 40 complete Git trees plus two selected subtrees in the Azure Python SDK. A tree entry can be a file, a symbolic link or a Git link. The inventory stops at nested Git links and records Git LFS pointers as tracked.
- 1,930 occurrences of `SKILL.md` correspond to 1,833 different Git blobs. Translations, fixtures, repeated paths and example files are included. File counts do not establish a count of distinct capabilities.
- The 315 materialized files include the entire `skills/` subtree of MicrosoftDocs/Agent-Skills, the Learn skill creator, selected SDK samples and builder references, skill-authoring scripts, AgentSchema v1.0 definitions, two Waza schemas and upstream license files. Preserve each upstream license and origin. This snapshot omits the full contents of unrelated repositories.
- The observed default branch, Python release tags and reviewed files have separate identities. Six Python sample files were byte-identical at both recorded releases and the catalog revision. An SDK version does not identify a moving default branch.
- No live agent, remote tools or Azure resources are started. Run the checks in an isolated local environment. Keep extracted source folders outside automatic skill loading and do not enable the entire collection in one agent.

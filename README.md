# Microsoft bootstrap

Test a small capability against an unchanged Microsoft example, first as a function and then as a workflow. This independent project records a reproducible snapshot from 28 December 2026.

**[Browse the catalog](CATALOG.md)** · [201 Microsoft Learn skills](reference/MicrosoftDocs--Agent-Skills/skills) · [Skill creator](reference/MicrosoftDocs--mcp/skills/microsoft-skill-creator/SKILL.md) · [Agent Framework samples](reference/microsoft--agent-framework/python/samples) · [Waza evaluation example](evals/match-revisions)

## What is imported

| Location | Contents |
|---|---|
| [upstream](upstream) | 39 pinned Git submodules under [Microsoft](upstream/microsoft), [MicrosoftDocs](upstream/MicrosoftDocs), [Azure](upstream/Azure), [Azure-Samples](upstream/Azure-Samples) and [OfficeDev](upstream/OfficeDev). Two archived repositories are labeled historical in the catalog. |
| [comparisons](comparisons/github) | Two separate GitHub projects for comparison, Spec Kit and Awesome Copilot. |
| [reference](reference) | 315 verified files from six projects, including licenses and notices. Available in an ordinary clone. |
| [corpus](corpus) | A searchable inventory of 90,325 Git paths with object IDs and modes. |
| [skills](skills) and [evals](evals) | The lab's own example and evaluation fixtures. |

## Get one upstream project

Start with a normal clone. The local checks use the included reference files. If you need a whole upstream repository, initialize only the relevant path. For example, the first command checks out the Learn skill creator at the recorded commit. The second lists all pins.

```sh
git submodule update --init --depth 1 -- upstream/MicrosoftDocs/mcp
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

## Reproduce locally

Run from this directory with Python 3.12. The originals are in `reference/`. Use `python3 sources.py fetch --to .local/frozen` for a separate copy. Fetch reads public files over HTTPS without executing them. Dependencies require an available Python package index or a pre-populated cache. No model, service login or cloud subscription is required for the checks.

```sh
python3 -B inventory.py --verify
python3 -B inventory.py --repo microsoft/agent-framework workflows
python3 -B sources.py verify
python3 -m venv .venv29
.venv29/bin/python -m pip install -r requirements-1.29.txt
.venv29/bin/python -B verify.py --repeats 50
.venv29/bin/python -B scan_learn.py
```

For the comparison environment use a separate `.venv26` with `requirements-1.26.txt`. On Windows use the equivalent interpreter under `Scripts`. The unfilled upstream template produces an expected warning about its placeholder description. See [review criteria](review.md) for the exact meanings of pass, disagreement and failure.

## How to interpret results

The Python SDK can load skills that the quick validator rejects over the `compatibility` field. Preserve the original file and record each consumer’s result separately. The workflow test also checks whether the agent wrapper mixes progress into the final text. The lab uses a typed final result from a designated executor. A successful local check does not establish live model performance.

## Snapshot coverage

- 41 repositories, including auxiliary GitHub projects, archived sources and community submissions. The 90,325 indexed paths cover 40 complete Git trees plus two selected subtrees in the Azure Python SDK. A tree entry can be a file, a symbolic link or a Git link. The inventory stops at nested Git links and records Git LFS pointers as tracked.
- 1,930 occurrences of `SKILL.md` correspond to 1,833 different Git blobs. Translations, fixtures, repeated paths and example files are included. File counts do not establish a count of distinct capabilities.
- The 315 materialized files include the entire `skills/` subtree of MicrosoftDocs/Agent-Skills, the Learn skill creator, selected SDK samples and builder references, skill-authoring scripts, AgentSchema v1.0 definitions, two Waza schemas and upstream license files. Preserve each upstream license and origin. This snapshot omits the full contents of unrelated repositories.
- The observed default branch, Python release tags and reviewed files have separate identities. Six Python sample files were byte-identical at both recorded releases and the catalog revision. An SDK version does not identify a moving default branch.
- No live agent, remote tools or Azure resources are started. Run the checks in an isolated local environment. Keep extracted source folders outside automatic skill loading and do not enable the entire collection in one agent.

[Design](feature-design.md) · [Maintenance and review](review.md) · [Scope and next steps](state.json) · [Licenses and origins](ORIGINS.md)

"""Render navigation from the checked machine-readable records. No repository writes."""


def render(graph, profiles, payload):
    output = [
        "# Microsoft source guide",
        "",
        "Look up a sample, a concrete agent type or a deployment schema. Links in the sample table open the exact pinned source line. The tests are proposed checks unless the [comparison](../results.json) records an observation.",
        "",
        "[Application inventory](../../../bootstrap/README.md) · [Lookup commands](README.md) · [Class and field index](types.json) · [Test results](checks.json)",
        "",
        "## Application and building-block boundaries",
        "",
        "Each sample anchors several local roles. These links identify places to inspect and do not imply execution order. A shared role can have several implementations.",
        "",
        "| Sample | Roles and source anchors | What to check |",
        "|---|---|---|",
    ]
    code = payload["code.json"]
    for k, row in profiles["listings"].items():
        anchors = []
        for role, _, file, line in code["entrypoints"][k]["locations"]:
            repo, path = file.split("/", 1)
            meta = code["sources"][repo]
            label = role.removeprefix("fn-").removeprefix("block-").replace("-", " ")
            url = f"https://github.com/{meta['repo']}/blob/{meta['revision']}/{path}#L{line}"
            anchors.append(f"[{label}]({url})")
        output.append(
            f"| **{k.upper()}** {graph[k]['purpose']} | {' · '.join(anchors)} | {row['check']} |"
        )
    output += [
        "",
        "## AgentSchema v1.0",
        "",
        "The required column combines local and inherited fields for each type. A dash means there is no required named property. Constraints on values and alternative shapes still apply. [Minimal examples](examples.json) are inert validation fixtures.",
        "",
        "| Type | Extends | Required fields |",
        "|---|---|---|",
    ]
    for k, r in payload["types.json"]["types"].items():
        base = ", ".join(r["parents"]) or "—"
        props = ", ".join(r["required"]) or "—"
        output.append(
            f"| [{k}](../../../reference/originals/microsoft--AgentSchema/{r['source']}) | {base} | {props} |"
        )
    output += [
        "",
        "## Project and service contracts",
        "",
        "Choose the actual service host before copying a field. A repeated class name in another schema can have a different contract. [Field paths and references](deployment.json)",
        "",
        "| Schema | Named definitions | Property paths |",
        "|---|---:|---:|",
    ]
    for k, r in sorted(payload["deployment.json"]["schemas"].items()):
        output.append(
            f"| [{k}](../../../reference/contracts/azure-dev/{r['source']}) | {len(r['definitions'])} | {len(r['fields'])} |"
        )
    return "\n".join(output) + "\n"

"""Build, check or trace a Microsoft component. No installs, cloud calls or service bindings."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from deployment import contracts
from guide import render
from schema import (
    AGENT_PIN,
    HERE,
    blob,
    encode,
    need,
    read,
    shapes,
    token,
)
from skills import inspect_skills
from source import AZD, source_index


def build(starter):
    graph = read("../objects.json")
    skills, skill_tests = inspect_skills(graph)
    spec = read("profiles.json")
    patterns = read("patterns.json")
    expected = {k for k, r in graph.items() if r["kind"] in ("application", "building-block")}
    need(expected == set(spec["listings"]) and len(expected) == 19, "listing mismatch")
    pin = graph["ref-microsoft-agentschema"]
    need(pin["commit"] == AGENT_PIN, "AgentSchema mismatch")
    types, examples, tests = shapes()
    deploy, dt = contracts()
    code, keyless, stats = source_index(starter)
    if (HERE / "keyless.json").is_file():
        need(read("keyless.json") == keyless, "B05 drift")
    nodes = {}
    reverse = defaultdict(list)

    def add(key, kind, src, anchor, related=()):
        need(key not in nodes and anchor in graph, "unresolved or duplicate component " + key)
        nodes[key] = dict(kind=kind, anchor=anchor, source=src)
        reverse["object/" + anchor].append(key)
        for ref in sorted(set(related)):
            reverse[ref].append(key)

    for k, r in spec["listings"].items():
        deps = []
        for field in ("hosts", "technologies", "modelColumn"):
            deps.extend("label/" + n for n in r.get(field, []))
        deps.extend("object/" + a for a, _ in r["anchors"])
        add("listing/" + k, graph[k]["kind"], "profiles.json#/listings/" + k, k, deps)
    for k in spec["labels"]:
        add("label/" + k, "learn-label", "profiles.json#/labels/" + k, "bootstrap")
    for k, p in patterns.items():
        need(
            p["source"] in spec["sources"] and all(p.get(x) for x in ("input", "output", "check")),
            "missing contract",
        )
        add("pattern/" + k, "pattern", "patterns.json#/" + k, p["anchor"])
    for k, r in types["types"].items():
        add(
            "type/" + k,
            "schema",
            "types.json#/types/" + k,
            r["anchor"],
            ["type/" + n for n in r["refs"].values()] + ["object/ref-microsoft-agentschema"],
        )
        add("example/" + k, "example", "examples.json#/" + k, r["anchor"], ["type/" + k])
    for k, r in deploy["schemas"].items():
        add(
            "azd/" + k,
            "deployment",
            "deployment.json#/schemas/" + k,
            "bootstrap",
            [
                "azd/" + ref.partition("#")[0]
                for ref in r["references"].values()
                if not ref.startswith(k + "#")
            ],
        )
        for n in r["definitions"]:
            add(
                "azd/" + k + "/" + n,
                "definition",
                "../../../reference/contracts/azure-dev/" + r["source"] + "#/definitions/" + token(n),
                "bootstrap",
                ["azd/" + k],
            )
    props = deploy["schemas"]["azure.yaml.json"]["fields"]
    need(
        {n.rsplit("/", 1)[1] for n in props if n.count("/") == 2} == set(AZD), "review top-level elements"
    )
    for f, row in code["files"].items():
        source = f.split("/")[0]
        subjects = [key for key, value in code["entrypoints"].items() if f in value["files"]]
        if not subjects:
            by_source = code["sources"][source]["listings"]
            subjects = [k for k in by_source if k.startswith("a")] or by_source
        for key in subjects:
            if f.endswith("/azure.yaml"):
                reverse["azd/azure.yaml.json"].append("listing/" + key)
        for label, name, *_ in row.get("symbols", []):
            if label in ("class", "interface", "record"):
                for key in subjects:
                    reverse["symbol/" + name].append("listing/" + key)
    for key, row in nodes.items():
        file, ptr = row["source"].split("#")
        data = {
            "profiles.json": spec,
            "patterns.json": patterns,
            "types.json": types,
            "examples.json": examples,
            "deployment.json": deploy,
        }.get(file)
        if data is None:
            data = read(file)
        for step in ptr[1:].split("/"):
            data = data[step.replace("~1", "/").replace("~0", "~")]
        need(data is not None, "unresolved reference " + key)
    for dest, consumers in reverse.items():
        need(
            dest in nodes
            or dest.startswith("symbol/")
            or (dest.startswith("object/") and dest[7:] in graph),
            dest,
        )
        need(set(consumers) <= nodes.keys(), "unknown consumer " + dest)
    checksum = {
        p: blob((HERE / p).read_bytes())
        for p in (
            "../objects.json",
            "../reverse.json",
            "../model.json",
            "profiles.json",
            "patterns.json",
            "keyless.json",
        )
    }
    index = dict(
        version=1,
        scope="Design review only",
        inputs=checksum,
        entries=nodes,
        reverse={k: sorted(set(v)) for k, v in sorted(reverse.items())},
    )
    need(len(set(nodes)) == len(nodes), "duplicate ID")
    return {
        "types.json": types,
        "examples.json": examples,
        "deployment.json": deploy,
        "code.json": code,
        "skills.json": skills,
        "index.json": index,
        "checks.json": {
            "types": tests,
            "deployment": dt,
            "code": stats,
            "skills": skill_tests,
            "entries": len(nodes),
            "kinds": dict(Counter(r["kind"] for r in nodes.values())),
            "original_objects": len(graph),
            "original_links": sum(len(v["links"]) for v in graph.values()),
            "live_execution": False,
            "source_only_apps": 11,
        },
    }


def trace(key):
    index = read("index.json")
    nodes, rev = index["entries"], index["reverse"]
    graph = read("../objects.json")
    if key in graph:
        key = "object/" + key
    out = {"key": key, "consumers": rev.get(key, [])}
    if key.startswith("object/") and key[7:] in graph:
        out.update(intent="intent-msft-" + key[7:], record=graph[key[7:]])
    elif key.startswith("skill/"):
        packages = read("skills.json")["packages"]
        out["occurrences"] = [
            dict(address=ref, **r) for ref, r in packages.items() if r["name"] == key[6:]
        ]
        need(out["occurrences"], "no bundled skill with this name")
        out.update(anchor="skills", structure="pattern/skill-file")
    elif key.startswith("symbol/"):
        out["declarations"] = [
            dict(file=f, symbol=x)
            for f, r in read("code.json")["files"].items()
            for x in r.get("symbols", [])
            if x[1] == key[7:]
        ]
        need(out["declarations"], "unresolved symbol")
        for hit in out["declarations"]:
            code = read("code.json")
            hit["entries"] = [
                name for name, value in code["entrypoints"].items() if hit["file"] in value["files"]
            ]
            hit["source"] = code["sources"][hit["file"].split("/")[0]]
    elif key in nodes:
        row = nodes[key]
        out.update(row, intent="intent-msft-" + row["anchor"])
        file, parts = row["source"].split("#/")
        data = read(file)
        for part in parts.split("/"):
            data = data[part.replace("~1", "/").replace("~0", "~")]
        out["record"] = data
        prefix, name = key.split("/", 1)
        if prefix == "type":
            out["example"] = read("examples.json")[name]
            out["original"] = str("reference/originals/microsoft--AgentSchema/" + data["source"])
        if prefix == "listing":
            code = read("code.json")
            out["evidence"] = code["entrypoints"][name]
            out["documents"] = {k: v for k, v in code["sources"].items() if name in v["listings"]}
            labels = read("profiles.json")["labels"]
            out["features"] = {
                k: [labels[a] for a in data[k]]
                for k in ("hosts", "technologies", "modelColumn")
                if k in data
            }
        if prefix == "pattern":
            out["guidance"] = read("profiles.json")["sources"][data["source"]]
    else:
        raise ValueError("unresolved component " + key)
    return out


def layout(name, value):
    if name in ("checks.json", "examples.json"):
        return encode(value, True)
    sections = []
    for section, entries in value.items():
        if isinstance(entries, dict):
            rows = [json.dumps(k) + ": " + encode(v).strip() for k, v in entries.items()]
            part = "{\n    " + ",\n    ".join(rows) + "\n  }"
        else:
            part = encode(entries).strip()
        sections.append(json.dumps(section) + ": " + part)
    return "{\n  " + ",\n  ".join(sections) + "\n}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="regenerate versioned outputs")
    group.add_argument("--trace", help="canonical key from index.json")
    parser.add_argument("--starter", type=Path, help="optional B05 root at pinned revision")
    args = parser.parse_args()
    if args.trace:
        print(encode(trace(args.trace), True), end="")
        return
    outputs = build(args.starter)
    guide = render(read("../objects.json"), read("profiles.json"), outputs)
    if args.write:
        (HERE / "guide.md").write_text(guide, encoding="utf-8")
    need((HERE / "guide.md").read_text(encoding="utf-8") == guide, "stale source guide")
    for name, value in outputs.items():
        serialized = layout(name, value)
        path = HERE / name
        if args.write:
            path.write_text(serialized, encoding="utf-8")
        need(path.read_bytes() == serialized.encode("utf-8"), "stale " + name)
    need("listing/a04" in trace("label/search")["consumers"], "missing Learn reverse link")
    need("type/PromptAgent" in trace("type/AgentDefinition")["consumers"], "lost inheritance")
    need(trace("symbol/ChatController")["declarations"], "lost symbol")
    need(
        set(trace("object/block-aca-balance")["consumers"]) >= {"listing/b01", "listing/b03"},
        "lost shared host",
    )
    need(trace("listing/a12")["anchor"] == "a12", "wrong host")
    print(encode(outputs["checks.json"], True), end="")


if __name__ == "__main__":
    main()

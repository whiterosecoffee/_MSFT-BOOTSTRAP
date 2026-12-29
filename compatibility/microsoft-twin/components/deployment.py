"""Walk Azure Developer CLI schemas by URI and JSON Pointer. No network resolution."""

import json
from collections import Counter
from pathlib import Path
from urllib.parse import urldefrag, urljoin

import yaml
from jsonschema.validators import validator_for
from referencing import Registry, Resource

from schema import ROOT, blob, need, token

DIR = ROOT / "reference/contracts/azure-dev"
ORIGIN = "https://raw.githubusercontent.com/Azure/azure-dev/main/"


def resolve(data, fragment):
    if fragment:
        need(fragment.startswith("/"), "expected pointer")
        for token_ in fragment[1:].split("/"):
            key = token_.replace("~1", "/").replace("~0", "~")
            data = data[int(key) if isinstance(data, list) else key]
    return data


def contracts():
    index = json.loads((DIR / "index.json").read_bytes())
    docs = {}
    registry = Registry()
    for path, pin in index["files"].items():
        data = (DIR / path).read_bytes()
        need(blob(data) == pin, "changed CLI source " + path)
        if path.endswith(".json"):
            doc = json.loads(data)
            docs[path] = doc
            validator_for(doc).check_schema(doc)
            registry = registry.with_resource(ORIGIN + path, Resource.from_contents(doc))
    queue = [index["entry"]]
    out = {}
    while queue:
        path = queue.pop()
        label = Path(path).name
        if label in out:
            need(out[label]["source"] == path, "colliding schema names")
            continue
        doc = docs[path]
        item = out[label] = dict(
            source=path,
            definitions=list(doc.get("definitions", {})),
            fields={},
            requirements={},
            references={},
        )

        def visit(value, at):
            if isinstance(value, list):
                for n, x in enumerate(value):
                    visit(x, at + "/" + str(n))
            if not isinstance(value, dict):
                return
            if isinstance(value.get("required"), list):
                item["requirements"][at or "#"] = value["required"]
            if isinstance(value.get("$ref"), str):
                absolute, frag = urldefrag(urljoin(ORIGIN + path, value["$ref"]))
                need(
                    absolute.startswith(ORIGIN) and absolute[len(ORIGIN) :] in docs,
                    "unreviewed CLI reference",
                )
                dest = absolute[len(ORIGIN) :]
                resolve(docs[dest], frag)
                item["references"][at + "/$ref"] = Path(dest).name + "#" + frag
                queue.append(dest)
            fields = value.get("properties", {})
            if isinstance(fields, dict):
                for k, f in fields.items():
                    address = at + "/properties/" + token(k)
                    item["fields"][address] = (
                        {key: f[key] for key in ("type", "enum", "const", "deprecated") if key in f}
                        if isinstance(f, dict)
                        else f
                    )
            for k, child in value.items():
                visit(child, at + "/" + token(k))

        visit(doc, "")
    need({v["source"] for v in out.values()} == set(docs), "unreachable schema")

    def valid(name, example):
        path = out[name]["source"]
        data = docs[path]
        return validator_for(data)(data, registry=registry).is_valid(example)

    tests = Counter()
    for f in sorted((ROOT / "bootstrap/originals").rglob("azure.yaml")):
        spec = yaml.safe_load(f.read_bytes())
        need(valid("azure.yaml.json", spec), str(f))
        del spec["name"]
        need(not valid("azure.yaml.json", spec), "expected name to be required")
        tests["deployment_files_passed"] += 1
        tests["missing_name_rejected"] += 1
    probes = {}
    for kind in ("hosted", "prompt", "workflow", "voice", "prompt-voice"):
        probe = {"name": "example", "kind": kind}
        if kind == "prompt":
            probe["instructions"] = "Review the test result."
        probes[kind] = {
            "azure.ai.agent": valid("azure.ai.agent.json", probe),
            "foundry_agent": valid("Agent.json", probe),
        }
    definition = {
        "name": "sample",
        "kind": "prompt",
        "instructions": "Check the reply.",
        "model": "unbound",
    }
    probes["prompt_with_model"] = {
        "azure.ai.agent": valid("azure.ai.agent.json", definition),
        "foundry_agent": valid("Agent.json", definition),
    }
    need(
        not probes["prompt"]["azure.ai.agent"]
        and probes["prompt_with_model"] == {"azure.ai.agent": True, "foundry_agent": False},
        "prompt boundary changed",
    )
    need(not valid("Agent.json", {"name": "sample", "kind": "prompt"}), "missing instructions or skill")
    need(
        probes["prompt"]["foundry_agent"] and not probes["workflow"]["foundry_agent"],
        "review service contract",
    )
    for key, probe in {
        "Agent.json": {"name": "review", "kind": "prompt", "instructions": "Check the reply."},
        "Skill.json": {"name": "review"},
        "Toolbox.json": {"name": "tools", "tools": []},
        "FileRef.json": {"$ref": "local.yaml"},
    }.items():
        need(valid(key, probe), "invalid structural probe " + key)
        need(not valid(key, {}), "invalid empty probe " + key)
    return dict(source="Azure/azure-dev", revision=index["revision"], schemas=out), dict(
        schema_files=len(out),
        named_definitions=sum(len(x["definitions"]) for x in out.values()),
        property_paths=sum(len(x["fields"]) for x in out.values()),
        resolved_references=sum(len(x["references"]) for x in out.values()),
        **tests,
        small_service_fragments=probes,
        service_probe_scope="Name and kind, instructions on prompts, model only when indicated. No CLI execution.",
    )

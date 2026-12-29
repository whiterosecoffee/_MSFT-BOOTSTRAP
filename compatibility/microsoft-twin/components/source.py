"""Read source structure without importing applications, loading skills or running hooks."""

import json
import re
from collections import Counter

import tree_sitter
import tree_sitter_c_sharp
import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
import yaml

from schema import HERE, ROOT, blob, need, read, token

PARSERS = {
    k: tree_sitter.Parser(tree_sitter.Language(language()))
    for k, language in {
        ".cs": tree_sitter_c_sharp.language,
        ".py": tree_sitter_python.language,
        ".ts": tree_sitter_typescript.language_typescript,
        ".js": tree_sitter_javascript.language,
        ".java": tree_sitter_java.language,
    }.items()
}
DECL = {
    "class_declaration": "class",
    "class_definition": "class",
    "record_declaration": "record",
    "interface_declaration": "interface",
    "type_alias_declaration": "alias",
    "struct_declaration": "struct",
    "enum_declaration": "enum",
    "enum_member_declaration": "enum-item",
    "method_declaration": "method",
    "method_definition": "method",
    "constructor_declaration": "constructor",
    "function_definition": "function",
    "function_declaration": "function",
    "local_function_statement": "function",
    "property_declaration": "property",
    "property_signature": "property",
    "method_signature": "method",
    "public_field_definition": "field",
    "field_definition": "field",
    "abstract_class_declaration": "class",
    "abstract_method_signature": "method",
    "function_signature": "function",
    "annotation_type_declaration": "annotation",
}
STARTER = "azure-openai-starter"
ORIGINALS = ROOT / "bootstrap/originals"
AZD = (
    "name",
    "resourceGroup",
    "metadata",
    "infra",
    "services",
    "resources",
    "pipeline",
    "hooks",
    "requiredVersions",
    "state",
    "platform",
    "workflows",
    "cloud",
)


def declarations(path, data):
    root = PARSERS[path.suffix].parse(data).root_node
    need(not root.has_error, "incomplete parse " + str(path))
    output = []

    def visit(node, prefix="", inside=False):
        kind = DECL.get(node.type)
        name = node.child_by_field_name("name")
        if node.type == "variable_declarator":
            value = node.child_by_field_name("value")
            if value and value.type in ("arrow_function", "function_expression"):
                kind = "function"
            elif (
                node.parent.type == "variable_declaration"
                and node.parent.parent.type == "field_declaration"
            ):
                kind = "field"
            elif not inside:
                kind = "binding"
        if node.type == "assignment" and not inside:
            name = node.child_by_field_name("left")
            kind = "binding" if not prefix else "field"
        if kind and name:
            key = name.text.decode()
            if key.isidentifier() or re.fullmatch(r"[$A-Za-z_#][$\w]*", key):
                if kind == "function" and prefix and not inside:
                    kind = "method"
                qualified = prefix + key
                args = node.child_by_field_name("parameters")
                labels = []
                if args:
                    for arg in args.named_children:
                        n = arg.child_by_field_name("name") or arg.child_by_field_name("pattern")
                        if n is None and arg.type == "identifier":
                            n = arg
                        if n is None and arg.named_children and "parameter" in arg.type:
                            if arg.named_children[0].type == "identifier":
                                n = arg.named_children[0]
                        if n is not None and n.type == "identifier":
                            labels.append(n.text.decode())
                output.append([kind, qualified, node.start_point.row + 1, node.end_point.row + 1, labels])
                prefix = qualified + "."
                inside = inside or kind in ("function", "method", "constructor")
        for item in node.named_children:
            visit(item, prefix, inside)

    visit(root)
    return output


def paths(obj, where=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            child = where + "/" + token(k)
            yield child
            yield from paths(v, child)
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from paths(v, where + "/" + str(i))


def surface(p, data):
    if p.suffix in PARSERS:
        return {"symbols": declarations(p, data)}
    if p.name == "azure.yaml" or p.suffix == ".prompty":
        raw = data.decode("utf-8-sig")
        if p.suffix == ".prompty":
            raw = raw.split("---", 2)[1]
        spec = yaml.safe_load(raw)
        result = {"keys": list(paths(spec))}
        if p.name == "azure.yaml":
            need("name" in spec and not set(spec) - set(AZD), "review deployment contract")
            result["service_hosts"] = {k: v.get("host") for k, v in spec.get("services", {}).items()}
        return result
    if p.suffix == ".bicep":
        return {
            "infrastructure": [
                [k, v, i]
                for i, line in enumerate(data.decode("utf-8-sig").splitlines(), 1)
                if (
                    m := re.match(
                        r"^(?:@.*?\s+)?(param|var|output|module|type|resource|func)\s+([A-Za-z_]\w*)",
                        line,
                    )
                )
                for k, v in [m.groups()]
            ]
        }
    if p.suffix == ".xml":
        # APIM embeds quoted expressions. Read tag names only, never execute a policy.
        return {"policy_tags": sorted(set(re.findall(r"^\s*<([a-z][\w-]*)", data.decode(), re.M)))}
    return {}


def source_index(starter=None):
    learn = read("profiles.json")
    index = read("../../../bootstrap/index.json")
    graph = read("../objects.json")
    cache = read("keyless.json") if (HERE / "keyless.json").exists() else None
    by_repo = {}
    for entry in index["applications"] + index["building_blocks"]:
        by_repo.setdefault(entry["source"], []).append(entry["id"].lower())
    material = {}
    entrypoints = {}
    report = Counter()
    kinds = Counter()
    files = {}
    locators = {}
    for source, meta in index["sources"].items():
        inventory = [
            json.loads(line)
            for line in (ROOT / "bootstrap" / meta["inventory"]).read_bytes().splitlines()
        ]
        expected = {x[0]: x[1] for x in inventory}
        need(len(expected) == meta["paths"], "index drift")
        paths_for_source = (
            meta["originals"]
            if source != STARTER
            else [f.split("/", 3)[3] for f in graph["b05"]["files"]]
        )
        for f in paths_for_source:
            rel = source + "/" + f
            if source == STARTER and not starter:
                item = cache["files"][rel]
                need(item["blob"] == expected[f], "stale structural extract")
            else:
                file = (starter if source == STARTER else ORIGINALS / source) / f
                data = file.read_bytes()
                need(blob(data) == expected[f], "blob drift " + f)
                item = {"blob": expected[f], **surface(file, data)}
                if any("bootstrap/originals/" + rel in graph[k]["files"] for k in learn["listings"]):
                    material[rel] = data.decode("utf-8-sig").splitlines()
            files[rel] = item
            for label, *_ in item.get("symbols", []):
                kinds[label] += 1
            report["symbol_files"] += int("symbols" in item)
            report["deployment_files"] += int(f.endswith("azure.yaml"))
            report["prompt_files"] += int(f.endswith(".prompty"))
            report["configuration_paths"] += len(item.get("keys", []))
            report["bicep_declarations"] += len(item.get("infrastructure", []))
        locators[source] = {
            "listings": by_repo[source],
            "revision": meta["sha"],
            "repo": meta["repo"],
            "inventory": meta["inventory"],
            "indexed_paths": len(expected),
            "archived": meta["archived"],
        }
    for key, row in learn["listings"].items():
        titles = [p.split("/", 2)[2] for p in graph[key]["files"]]
        need(set(titles) <= files.keys(), "missing entrypoint " + key)
        anchors = []
        for n, (op, needle) in enumerate(row["anchors"]):
            need(op in graph, "missing operation " + op)
            if key == "b05" and not starter:
                found = cache["locations"][n]
                need(found[:2] == [op, needle] and found[2] in titles, "changed keyless source")
            else:
                hits = [
                    (f, i)
                    for f in titles
                    for i, line in enumerate(material[f], 1)
                    if needle in line and not line.lstrip().startswith(("#", "//", "*"))
                ]
                need(hits, "missing anchor " + needle)
                found = [op, needle, *hits[0]]
            anchors.append(found)
        entrypoints[key] = {"files": titles, "locations": anchors}
        report["semantic_anchors"] += len(anchors)
    keyless = dict(
        files={k: v for k, v in files.items() if k.startswith(STARTER + "/")},
        locations=entrypoints["b05"]["locations"],
    )
    report.update(
        symbols=sum(kinds.values()),
        learn_listings=len(entrypoints),
        repositories=len(by_repo),
        included_files=len(files) - len(keyless["files"]),
        structural_extract_files=len(keyless["files"]),
        distinct_entrypoints=len(set(f for r in entrypoints.values() for f in r["files"])),
    )
    return (
        dict(sources=locators, entrypoints=entrypoints, files=files),
        keyless,
        dict(report, by_kind=dict(kinds)),
    )

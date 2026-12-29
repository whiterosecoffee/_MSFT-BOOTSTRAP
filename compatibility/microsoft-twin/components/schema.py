"""Index every pinned AgentSchema type. Inspect, generate inert examples and validate locally."""

import hashlib
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCHEMA_PATH = ROOT / "reference/originals/microsoft--AgentSchema/schemas/v1.0"
AGENT_PIN = json.loads((ROOT / "reference/sources.lock.json").read_bytes())["repositories"][
    "microsoft/AgentSchema"
]["revision"]
SCHEMAS = {file.stem: yaml.safe_load(file.read_bytes()) for file in sorted(SCHEMA_PATH.glob("*.yaml"))}
REGISTRY = Registry().with_resources(
    (data["$id"], Resource.from_contents(data)) for data in SCHEMAS.values()
)
TARGETS = {"prompt": "PromptAgent", "hosted": "ContainerAgent", "workflow": "Workflow"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(p):
    return json.loads((HERE / p).read_bytes())


def encode(data, pretty=False):
    return (
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2 if pretty else None,
            separators=None if pretty else (",", ":"),
        )
        + "\n"
    )


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def token(k):
    return str(k).replace("~", "~0").replace("/", "~1")


def target(ref):
    name = ref.removesuffix(".yaml")
    need(name in SCHEMAS and SCHEMAS[name]["$id"] == ref, "unresolved reference " + ref)
    return name


def inherited(name, trail=()):
    need(name not in trail, "inheritance cycle")
    node = SCHEMAS[name]
    props = {}
    for link in node.get("allOf", []):
        props.update(inherited(target(link["$ref"]), trail + (name,)))
    for k, v in node.get("properties", {}).items():
        props[k] = (name, v, k in node.get("required", []) or props.get(k, (None, None, False))[2])
    return props


def inspect_type(name):
    data = SCHEMAS[name]
    Draft202012Validator.check_schema(data)
    need(data["$id"] == name + ".yaml", "id mismatch")
    refs = {}
    fields = {}

    def walk(node, where=""):
        if "$ref" in node:
            refs[where + "/$ref"] = target(node["$ref"])
        for key, child in node.get("properties", {}).items():
            at = where + "/properties/" + token(key)
            fields[at] = dict(
                required=key in node.get("required", []),
                **{
                    k: v
                    for k, v in child.items()
                    if k in ("type", "const", "default", "minimum", "maximum", "$ref")
                },
            )
            if "anyOf" in child:
                fields[at]["alternatives"] = [
                    v.get("const", v.get("$ref", v.get("type"))) for v in child["anyOf"]
                ]
            walk(child, at)
        for key in ("items", "unevaluatedProperties", "additionalProperties"):
            if isinstance(node.get(key), dict):
                walk(node[key], where + "/" + key)
        for key in ("anyOf", "allOf", "oneOf"):
            for index, value in enumerate(node.get(key, [])):
                walk(value, where + "/" + key + "/" + str(index))

    walk(data)
    props = inherited(name)
    route = "skills"
    if name in ("AgentDefinition", "AgentManifest", "PromptAgent", "ContainerAgent", "Workflow"):
        route = "recipe-conversation"
    elif name in (
        "Binding",
        "Property",
        "PropertySchema",
        "RecordProperty",
        "ArrayProperty",
        "ObjectProperty",
        "ModelOptions",
    ):
        route = "request"
    elif name.endswith("Tool") or name in ("ToolTypes", "RecordTool"):
        route = "fn-tools"
    elif (
        "Connection" in name
        or "Approval" in name
        or name in ("Policy", "EnvironmentVariable", "RecordEnvironmentVariable")
    ):
        route = "authority"
    elif name in ("Template", "Parser", "Format"):
        route = "format"
    return dict(
        source="schemas/v1.0/" + data["$id"],
        blob=blob((SCHEMA_PATH / data["$id"]).read_bytes()),
        anchor=route,
        parents=[target(r["$ref"]) for r in data.get("allOf", [])],
        required=[k for k, (_, _, req) in props.items() if req],
        inherited={k: owner for k, (owner, _, _) in props.items() if owner != name},
        fields=fields,
        refs=refs,
    )


def minimal(node, trail=()):
    if "$ref" in node:
        return example(target(node["$ref"]), trail)
    if "const" in node:
        return node["const"]
    if "anyOf" in node:
        return minimal(node["anyOf"][0], trail)
    if node.get("type") == "object":
        return {k: minimal(node["properties"][k], trail) for k in node.get("required", [])}
    if node.get("type") == "array":
        return []
    if node.get("type") in ("integer", "number"):
        return node.get("minimum", 0)
    if node.get("type") == "boolean":
        return False
    return "unbound"


def example(name, trail=()):
    need(name not in trail, "recursive required input " + name)
    if name == "AgentManifest":
        return dict(
            name="review",
            displayName="Local review",
            template=example("PromptAgent"),
            parameters={"properties": []},
            resources=[],
        )
    if name == "ContainerAgent":
        return dict(
            kind="hosted",
            name="local-host",
            protocols=[dict(protocol="responses", version="v1")],
            resources=dict(cpu="1", memory="2Gi"),
        )
    if name == "Workflow":
        return dict(kind="workflow", name="local-review", trigger={})
    if name == "PromptAgent":
        return dict(
            kind="prompt",
            name="local-review",
            model="unbound",
            instructions="Compare the declared fields. Preserve missing evidence.",
        )
    schema = SCHEMAS[name]
    if schema.get("type") != "object":
        return minimal(schema, trail + (name,))
    return {k: minimal(v, trail + (name,)) for k, (_, v, required) in inherited(name).items() if required}


def valid(name, value):
    return Draft202012Validator(SCHEMAS[name], registry=REGISTRY).is_valid(value)


def definition(value):
    return valid("AgentDefinition", value) and valid(TARGETS[value["kind"]], value)


def shapes():
    models = {}
    examples = {}
    checks = Counter()
    for name in SCHEMAS:
        model = models[name] = inspect_type(name)
        demo = examples[name] = example(name)
        need(valid(name, demo), "invalid specimen " + name)
        checks["valid_specimens"] += 1
        need(not valid(name, None), "invalid container admitted " + name)
        checks["wrong_shape_rejected"] += 1
        for key in model["required"]:
            fault = deepcopy(demo)
            del fault[key]
            need(not valid(name, fault), "lost required field " + name + "." + key)
            checks["required_deletions_rejected"] += 1
        for key, field in model["fields"].items():
            if key.count("/") == 2 and "const" in field:
                fault = deepcopy(demo)
                fault[key.split("/")[-1]] = "unknown-kind"
                need(not valid(name, fault), "wrong discriminator " + name)
                checks["wrong_kinds_rejected"] += 1
    need(all(definition(examples[x]) for x in TARGETS.values()), "direct definition")
    broken = deepcopy(examples["AgentManifest"])
    del broken["template"]["model"]
    need(valid("AgentManifest", broken) and not definition(broken["template"]), "review envelope gap")
    need(not definition(examples["AgentManifest"]), "not a direct definition")
    fragment = {"name": "example", "kind": "prompt", "instructions": "Check the reply."}
    need(
        not definition(fragment) and definition(dict(fragment, model="unbound")), "direct prompt boundary"
    )
    counts = dict(
        types=len(models),
        declared_properties=sum(len(data.get("properties", {})) for data in SCHEMAS.values()),
        property_paths=sum(len(row["fields"]) for row in models.values()),
        references=sum(len(row["refs"]) for row in models.values()),
        allOf_links=sum(len(row["parents"]) for row in models.values()),
        **checks,
    )
    return (
        dict(source="ref-microsoft-agentschema", revision=AGENT_PIN, types=models),
        examples,
        dict(
            **counts,
            prompt_fragments={"without_model": False, "with_model": True},
            missing_model={"manifest_shape": True, "prompt_definition": False},
            actual_deployment=False,
        ),
    )

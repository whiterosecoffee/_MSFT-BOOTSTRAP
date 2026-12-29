"""Read only the object projection. No templates, receipts, network or implementation imports."""

import json
import sys
from pathlib import Path


def check(ok, where):
    if not ok:
        raise ValueError(where)


def resolve(g):
    def lookup(key):
        check(key in g, "unresolved " + key)
        return g[key]

    def deps(k):
        return [n for rel, n in lookup(k)["links"] if rel == "depends_on"]

    def pin(name):
        app = lookup(name)
        source = lookup(deps(name)[0])
        return {
            "application": app["application"],
            "source": source["repo"].split("/")[-1],
            "revision": source["commit"],
        }

    def collect(name):
        result = {}
        sources = set()
        for k in deps(name):
            leaf = lookup(k)
            if leaf["kind"] != "field":
                continue
            operation, *parts = leaf["path"].split("/")
            check(operation == name and parts, "misplaced " + k)
            node = result
            for p in parts[:-1]:
                node = node.setdefault(p, {})
            check(parts[-1] not in node, "duplicate " + k)
            node[parts[-1]] = leaf["value"]
            sources.add(leaf["origin"].split("/", 3)[-1])
        check(result and len(sources) == 1, "field origin " + name)
        return dict(source=sources.pop(), **result)

    client, join, order = [lookup("recipe-" + k)["order"] for k in ("client", "join", "conversation")]
    check(
        order == client[:3] + join + client[3:] and len(order) == len(set(order)),
        "missing operation or invalid order",
    )
    check(set(order) == {k for k, x in g.items() if x["kind"] == "operation"}, "unconsumed operation")
    for name in ("client", "join", "conversation"):
        recipe = lookup("recipe-" + name)
        check(deps("recipe-" + name) == recipe["order"], "dependency drift " + name)
    ports = {}
    purposes = {}
    nodes = {}
    for step in order:
        node = lookup(step)
        role = node["links"][0][1]
        for t in ("input", "output"):
            ports[node[t]] = node[t] + " value in one synthetic client exchange."
        purpose = lookup(role)
        purposes[role] = {
            "owner": "Application reviewer",
            "obligation": "objects.json#/" + role,
            "benefit": purpose["purpose"],
            "actual": "Observe the selected operation and the next request.",
            "wrong": "An identical display hides a protocol error.",
            "reopen": "An affected input, version or response changes.",
        }
        nodes[step + "@1"] = {
            "kind": "method",
            "addresses": [role],
            "purpose": node["purpose"],
            "method": "objects.json#/" + step,
            "inputs": {"value": node["input"]},
            "output": node["output"],
            "accept": node["accept"],
            "defeat": node["defeat"],
            "precedents": [lookup(deps(step)[0])["application"]],
        }
    for name, seq in (("join", join), ("conversation", order)):
        last = "$value"
        previous = lookup(seq[0])["input"]
        steps = {}
        for k in seq:
            check(lookup(k)["input"] == previous, "incompatible port " + k)
            steps[k] = {"use": k + "@1", "bind": {"value": last}}
            last = k
            previous = lookup(k)["output"]
        nodes[name + "@1"] = {
            "kind": "assembly",
            "addresses": ["browser", "adapter"] if name == "conversation" else ["adapter"],
            "purpose": lookup("recipe-" + name)["purpose"],
            "method": "objects.json#/recipe-" + name,
            "inputs": {"value": lookup(seq[0])["input"]},
            "output": previous,
            "steps": steps,
            "result": last,
            "accept": "Trace the recorded exchanges and preserve the control.",
            "defeat": "A source, binding or matter of authority changes silently.",
            "precedents": ["A12", "A04"],
        }
    composite = {
        "id": "capsule.catalog",
        "rev": 1,
        "purposes": purposes,
        "ports": ports,
        "nodes": nodes,
        "protocol": {
            "initial": "ready",
            "states": ["ready", "inflight", "received", "held", "reviewable"],
            "events": ["submit", "frame", "reset", "reject", "review"],
            "rules": [lookup(k)["purpose"] for k in ("preserve", "isolate", "feedback", "authority")],
        },
        "class": {
            "inherits": "objects.json#/system",
            "mode": "prototype",
            "status": "provisional",
            "binding": None,
            "effects": [],
            "scope": "A local message exchange with fixed inputs",
            "fidelity": "Observed request and response fields only.",
            "authority": "No service or deployment permission.",
            "owner": "state.json#/owner",
            "admission": "Require both source revisions and a pass for each dependent port.",
            "holds": ["objects.json#/authority"],
        },
    }
    first = dict(
        lookup("browser")["identity"], control=pin("a12"), operations={k: collect(k) for k in client}
    )
    bridge = {k: {p: v for p, v in collect(k).items() if p != "source"} for k in join}
    return {"client": first, "server": pin("a04"), "adapter": bridge, "catalog": composite}


if __name__ == "__main__":
    print(json.dumps(resolve(json.loads(Path(sys.argv[1]).read_bytes())), ensure_ascii=False, indent=2))

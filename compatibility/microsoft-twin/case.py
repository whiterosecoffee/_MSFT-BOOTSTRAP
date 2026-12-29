"""Derive a model, its handoffs and a scoped evidence view. No runtime authority."""

import json
import sys
from pathlib import Path

from assemble import check, resolve

HERE = Path(__file__).resolve().parent


def view(g, exchange):
    catalog = resolve(g)["catalog"]
    sequence = g["recipe-conversation"]["order"]
    parts = []
    methods = []
    edges = []
    transfers = []
    for k in sequence:
        node = g[k]
        contract = "model.json#/catalog/nodes/" + k + "@1"
        parent = node["links"][0][1]
        part = {
            "id": k + "@1",
            "class": "operation",
            "parentRef": "objects.json#/" + parent,
            "counterexample": node["defeat"],
            "delta": [ref for rel, ref in node["links"] if ref.startswith("field-")],
            "event": k,
            "failure": "hold",
            "fidelity": "Bounded local case",
            "guard": node["accept"],
            "inputs": dict(value=node["input"]),
            "methodRef": contract,
            "nextState": node["output"],
            "obligationRefs": [parent],
            "output": node["output"],
            "referent": "objects.json#/" + k,
            "roleRefs": ["reviewer"],
            "state": node["input"],
        }
        parts.append(part)
        methods.append(
            dict(
                authority="local simulation", contractRef=contract, criteria=[node["accept"]], id=k + "@1"
            )
        )
    for a, b in zip(sequence, sequence[1:]):
        edges.append(
            {
                "from": a + "@1",
                "to": b + "@1",
                "port": g[a]["output"],
                "predicate": "precedes",
                "reopenWhen": "Producer or consumer changes",
                "sourceRef": "objects.json#/recipe-conversation",
            }
        )
        transfers.append(
            dict(
                acceptance=g[b]["accept"],
                contractRef="model.json#/catalog/nodes/" + b + "@1",
                producer=a + "@1",
                recipient=b + "@1",
                recovery="Stop and review " + b,
            )
        )
    obligations = []
    scenarios = []
    decisions = exchange["response"]["rows"]
    for item in decisions:
        k = item["key"].split("@")[0]
        evidence = {
            "test-original": "../twin-01/results.json",
            "test-raw": "results.json#/direct",
            "test-fit": "results.json#/adapted",
            "test-recorded": "results.json#/recorded",
        }[k]
        obligations.append(
            dict(
                id=k,
                condition=g[k]["purpose"],
                evidenceRefs=[evidence],
                nextOwner=item["nextOwner"],
                verdict="unknown",
            )
        )
    scenarios = [
        dict(
            affected=["select", "nest", "translate"],
            change="Connect without translation",
            evidenceRef="results.json#/direct",
            expected="A direct protocol mismatch",
            observed="HTTP 200 and a client error",
            preserved=["intake", "history"],
            verdict="reopen",
        ),
        dict(
            affected=["select", "nest", "translate"],
            change="Apply the local mapping",
            evidenceRef="results.json#/adapted",
            expected="Plain answer with retrieval options",
            observed="Matching turns and reset",
            preserved=["intake", "history"],
            verdict="keep",
        ),
        dict(
            affected=["translate", "stream", "format"],
            change="Use the recorded response with a citation",
            evidenceRef="results.json#/recorded",
            expected="Visible answer, citation and question",
            observed="Held at the adapter",
            preserved=["intake", "request"],
            verdict="reopen",
        ),
    ]
    return {
        "definition": dict(
            baselineRef="objects.json#/control",
            beneficiary="Application implementer",
            correctionRefs=["objects.json#/interface"],
            evidenceRefs=["results.json", "exchange.json"],
            intentRef="objects.json#/system",
            protectedConditions=["preserve", "isolate", "feedback", "authority"],
            revision=1,
            scopeRef="objects.json#/compatibility",
        ),
        "solution": dict(
            authority="Local comparison only",
            binding=None,
            components=parts,
            effects=[],
            handoffs=transfers,
            holds=["test-raw", "test-recorded"],
            id="microsoft-chat@1",
            methods=methods,
            mode="prototype",
            obligations=[
                dict(
                    id=k,
                    benefit=v["benefit"],
                    gap=v["reopen"],
                    owner=v["owner"],
                    partRefs=[p["id"] for p in parts if k in p["obligationRefs"]],
                    test=v["actual"],
                )
                for k, v in catalog["purposes"].items()
            ],
            owner="Application reviewer",
            purpose=g["system"]["purpose"],
            relationships=edges,
            resultRef="exchange.json#/response",
            revision=1,
            roles=[
                dict(
                    binding=None,
                    id="reviewer",
                    methodRefs=[x["id"] for x in methods],
                    perspective="Compare behavior",
                    skillRef=None,
                )
            ],
        ),
        "case": dict(
            id="local-chat@1",
            alternatives=["direct", "adapted"],
            asOf="2026-12-28",
            closed=False,
            benefit="Find lost settings and missing answers before deployment",
            cost=None,
            decision=exchange["response"]["decision"],
            hostParity="Partial",
            lesson="Check both handler inputs and browser output.",
            nextOwner="Application reviewer",
            obligations=obligations,
            reopenWhen="Revision, port or evidence changes",
            satisfaction=None,
            scenarios=scenarios,
            sourceToRule=[{"source": p["referent"], "rule": p["methodRef"]} for p in parts],
        ),
    }


def compare_shape(template, instance):
    if isinstance(template, dict):
        check(
            isinstance(instance, dict) and (not template or set(template) == set(instance)),
            "template mismatch",
        )
        for k, v in template.items():
            compare_shape(v, instance[k])
    elif isinstance(template, list):
        check(isinstance(instance, list), "missing list")
        if template:
            check(instance, "empty collection")
            for child in instance:
                compare_shape(template[0], child)
    elif template is not None:
        check(template == instance, "template invariant")


if __name__ == "__main__":
    data = view(
        json.loads((HERE / "objects.json").read_bytes()),
        json.loads((HERE / "exchange.json").read_bytes()),
    )
    if len(sys.argv) > 1:
        compare_shape(json.loads(Path(sys.argv[1]).read_bytes()), data)
    print(json.dumps(data, indent=2))

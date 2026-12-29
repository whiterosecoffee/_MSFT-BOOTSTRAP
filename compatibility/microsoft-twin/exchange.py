"""Evaluate the connected catalog's data-only decision model using a fixed local interpreter."""

import argparse
import asyncio
import json
import sys
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator

from assemble import check, resolve

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills-lab"))
from graph import Request, Result, build, partition, terminal

HERE = Path(__file__).resolve().parent


def evaluate(nodes, key, supplied, trail=()):
    check(key not in trail, "cycle")
    op = nodes[key]
    check(set(supplied) == set(op["inputs"]), "unexpected bindings")
    if op["kind"] == "assembly":
        values = {"$" + k: v for k, v in supplied.items()}
        pending = dict(op["steps"])
        while pending:
            ready = [k for k, v in pending.items() if all(p in values for p in v["bind"].values())]
            check(ready, "unresolved dependency")
            for name in ready:
                step = pending.pop(name)
                bindings = {k: values[v] for k, v in step["bind"].items()}
                values[name] = evaluate(nodes, step["use"], bindings, trail + (key,))
        return values[op["result"]]
    if key == "match@1":
        request = supplied["request"]
        return partition(request["demand"], request["eligible"])
    if key == "verify@1":
        outputs = [e for e in supplied["events"] if e["kind"] == "output"]
        if len(outputs) != 1:
            return "count", None
        evt = outputs[0]
        for field, want, why in [
            ("sender", "finish", "sender"),
            ("type", "Result", "type"),
            ("run", supplied["run"], "run"),
            ("value", supplied["expected"], "content"),
        ]:
            if evt[field] != want:
                return why, None
        return "valid", evt["value"]
    if key == "recover@1":
        status, parts = supplied["parts"]
        rows = []
        for item in supplied["request"]["demand"]:
            route, owner = (
                ("hold", "reviewer")
                if parts is None
                else (("keep", "reader") if item in parts["found"] else ("reopen", "evidence-owner"))
            )
            rows.append(dict(key=item, route=route, nextOwner=owner))
        decision = "held" if not parts else "revise" if parts["missing"] else "reviewable"
        return dict(
            delivery=status, decision=decision, rows=rows, closed=False, satisfaction=None, effects=[]
        )
    raise ValueError("unbound operation " + key)


def consume(catalog, contract, case):
    Draft202012Validator(contract["input"]).validate(case)
    check(case["recipe"] == "resume@1", "wrong consumer")
    args = {k: case[k] for k in ("request", "events", "run")}
    result = evaluate(catalog["nodes"], case["recipe"], args)
    result.update(recipe=case["recipe"], run=case["run"])
    Draft202012Validator(contract["output"]).validate(result)
    return result


def challenge(catalog, contract, library):
    root = library["roots"]["fresh"]
    passed = 0
    for fork in [root] + [v for v in library["changes"].values() if v["parent"] == "fresh"]:
        data = deepcopy(root["input"])
        for delta in fork.get("replace", []):
            *path, leaf = delta["path"].strip("/").split("/")
            item = data
            for key in path:
                item = item[int(key) if isinstance(item, list) else key]
            if isinstance(item, list):
                leaf = int(leaf)
            check(item[leaf] == delta["before"], "changed scenario")
            item[leaf] = delta["after"]
        check(consume(catalog, contract, data) == fork["expected"], "scenario discrepancy")
        passed += 1
    return passed


async def exchange(directory):
    def read(name):
        return json.loads((directory / name).read_bytes())

    binding = read("model.json")
    contract = read("contract.json")
    schema = Draft202012Validator(read("capsule.schema.json"))
    schema.validate(binding)
    g = json.loads((HERE / "objects.json").read_bytes())
    app = resolve(g)
    schema.validate(app["catalog"])
    check(
        binding["class"]["effects"] == [] and binding["class"]["binding"] is None,
        "only simulations allowed",
    )
    count = challenge(binding, contract, read("scenarios.json"))
    observed = json.loads((HERE / "results.json").read_bytes())
    checks = {
        "test-original": observed["model_reconstruction"]["same_requests"],
        "test-raw": observed["direct"]["compatible"],
        "test-fit": observed["adapted"]["compatible"]
        and observed["model_reconstruction"]["same_http_and_rendered_results"],
        "test-recorded": observed["recorded"]["adapter"] == "mapped",
    }
    demand = [key + "@" + str(g[key]["revision"]) for key in checks]
    eligible = [v for v, ok in zip(demand, checks.values()) if ok]
    # Require a real local workflow terminal. Never convert diagnostic progress into a verdict.
    job = Request("chat-compatibility@1", demand, eligible, {})
    events = await build().run(job)
    result = terminal(events, job.run)
    serialized = []
    for e in events:
        if e.type != "output" and e.type != "intermediate_output":
            continue
        if type(e.data) is Result:
            serialized.append(
                dict(
                    kind="output", type="Result", sender=e.executor_id, run=e.data.run, value=e.data.value
                )
            )
        elif e.data == "started":
            serialized.append(
                dict(kind="progress", type="text", sender=e.executor_id, run=job.run, value=e.data)
            )
    check(result == partition(demand, eligible) and serialized, "invalid workflow evidence")
    request = dict(
        recipe="resume@1",
        run=job.run,
        request={"demand": demand, "eligible": eligible},
        events=serialized,
    )
    response = consume(binding, contract, request)
    check(
        [r["route"] for r in response["rows"]] == ["keep", "reopen", "keep", "reopen"],
        "misrouted evidence",
    )
    alternate = deepcopy(request)
    next(e for e in alternate["events"] if e["kind"] == "output")["run"] = "stale@1"
    stale = consume(binding, contract, alternate)
    check(
        stale["delivery"] == "run" and all(x["route"] == "hold" for x in stale["rows"]),
        "stale result admitted",
    )
    return dict(
        mode="local model interpretation",
        effects=[],
        request=request,
        response=response,
        challenges={"stale_run": stale["decision"], "existing_cases_matched": count},
        source="results.json",
        scope="Only the named, locally tested observations can be kept. No service verdict.",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capsule_directory", type=Path)
    print(json.dumps(asyncio.run(exchange(p.parse_args().capsule_directory)), indent=2))

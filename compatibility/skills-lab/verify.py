"""Reproduce selected Microsoft controls and test a local skill. Never invoke a model."""
import argparse
import ast
import asyncio
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns
from types import SimpleNamespace

import yaml
from agent_framework import FileSkillsSource, SkillsSourceContext
from jsonschema import Draft202012Validator, Draft7Validator
from referencing import Registry, Resource
from graph import Request, Result, build, execute, prepare, terminal
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference"))
from sources import assets, BASE, CACHE

ROOT = Path(__file__).resolve().parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def invoke(file, *args):
    # The scripts have fixed paths and digests. Only synthetic data is used.
    with tempfile.TemporaryDirectory() as scratch:
        env = {k: os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR") if k in os.environ}
        env.update(HOME=scratch, USERPROFILE=scratch, TMPDIR=scratch, TEMP=scratch, TMP=scratch)
        return subprocess.run([sys.executable, "-IB", str(file.resolve()), *map(str, args)],
                              cwd=scratch, env=env, capture_output=True, text=True, timeout=40)


def stdout(file, *args):
    r = invoke(file, *args)
    require(r.returncode == 0, f"{file.name} failed, exit {r.returncode}")
    return r.stdout.strip()


def controls(root):
    samples = root / "microsoft--agent-framework/python/samples"
    graph = stdout(samples / "01-get-started/05c_first_graph_workflow.py")
    flow = stdout(samples / "03-workflows/control-flow/intermediate_vs_terminal_outputs.py")
    observer = stdout(samples / "02-agents/context_providers/cross_session_observer.py")
    value = samples / "02-agents/skills/file_based_skill/skills/unit-converter/scripts/convert.py"
    result = json.loads(stdout(value, "--value", "26.2", "--factor", "1.60934"))
    final = "final answer to 'life, the universe, and everything': 42"
    streamed = re.findall(r"\[output\]\s+(\w+): (.*)", flow)
    def get(label):
        line, = [s.strip() for s in flow.splitlines() if s.strip().startswith(label)]
        return ast.literal_eval(line.split(": ", 1)[1])
    wrapper = get("response.text ")
    reasoning = get("reasoning content ")
    return {
        "two_executors": graph == "DLROW OLLEH",
        "direct_outputs": get("outputs:") == [final],
        "attributed_stream": streamed == [("answerer", final), ("parent_sink", final)]
                              and flow.count("[intermediate]") == 4,
        "observer": observer.count("[cross-session detected]") == 1
                    and observer.index("Same-session case") < observer.index("[cross-session detected]")
                    and "['session-A', 'session-C']" in observer and "current_session='session-B'" in observer,
        "converter_script": result == {"value": 26.2, "factor": 1.60934, "result": 42.1647},
        "wrapper_final_only": wrapper == final,
        "wrapper_has_progress": "plan: " in wrapper and "research: " in wrapper,
        "wrapper_separate_reasoning": "plan: " in reasoning and "research: " in reasoning,
    }


def schema_pair(root, specimen):
    folder = root / "microsoft--AgentSchema/schemas/v1.0"
    schemas = {f.name: yaml.safe_load(f.read_text(encoding="utf8")) for f in folder.glob("*.yaml")}
    registry = Registry().with_resources((k, Resource.from_contents(v)) for k,v in schemas.items())
    def valid(name, item):
        return Draft202012Validator(schemas[name+".yaml"], registry=registry).is_valid(item)
    broken = {**specimen, "template": {k:v for k,v in specimen["template"].items() if k != "model"}}
    return {"positive": [valid("AgentManifest", specimen), valid("PromptAgent", specimen["template"])],
            "model_removed": [valid("AgentManifest", broken), valid("PromptAgent", broken["template"])]}


def schemas(root):
    agent = {"name": "format-probe", "displayName": "Format probe", "parameters": {"properties":[]},
             "resources": [], "template":{"kind":"prompt","name":"format-probe","model":"unbound"}}
    result = schema_pair(root, agent)
    f = ROOT / "evals/match-revisions"
    for name, source in [("eval", f/"eval.yaml"), ("task",f/"tasks/stale.yaml")]:
        path = root / f"microsoft--waza/schemas/{name}.schema.json"
        doc = yaml.safe_load(source.read_text(encoding="utf8"))
        validator = Draft7Validator(json.loads(path.read_text(encoding="utf8")))
        validator.validate(doc)
        negative = dict(doc)
        negative.pop("name")
        require(not validator.is_valid(negative), "invalid scenario accepted")
        result["waza_" + name] = "schema only"
        if name == "eval":
            reg = re.compile(doc["graders"][0]["config"]["regex_match"][0])
            require(reg.fullmatch('{"found":["box@3"],"missing":["kit@2"]}') and
                    not reg.fullmatch('{"found":["kit@1","box@3"],"missing":[]}'), "bad predicate")
    return result


async def skills(root):
    creator = root / "microsoft--skills/.github/skills/skill-creator/scripts"
    af = root / "microsoft--agent-framework/python/samples/02-agents/skills/file_based_skill/skills"
    rows = {}
    with tempfile.TemporaryDirectory() as work:
        stdout(creator / "init_skill.py", "stub", "--path", work)
        cases = [(Path(work)/"stub", None), (af/"unit-converter","references/CONVERSION_TABLES.md"),
                 (root/"MicrosoftDocs--mcp/skills/microsoft-skill-creator","references/skill-templates.md"),
                 (ROOT/"skills/match-revisions", "references/examples.md")]
        for path, resource in cases:
            test = invoke(creator / "quick_validate.py", path)
            require(test.returncode in (0,1) and test.stdout.strip() and not test.stderr, "validator failed")
            candidates = await FileSkillsSource(path).get_skills(SkillsSourceContext(agent=None))
            found = [s for s in candidates if s.frontmatter.name == path.name]
            ready = False
            if found:
                skill, = found
                ready = bool((await skill.get_content()).strip())
                if resource:
                    r = await skill.get_resource(resource)
                    ready = ready and r is not None and bool((await r.read()).strip())
            rows[path.name] = {"quick_validate": test.returncode == 0, "observed": test.stdout.strip(),
                               "sdk_load": ready}
    return rows


def rejection_tests():
    item = Result("trial", {"ok": True})
    event = lambda kind, name, data: SimpleNamespace(type=kind, executor_id=name, data=data)
    good = event("output", "finish", item)
    tests = {"progress_only":[event("intermediate","finish",item)], "duplicate":[good,good],
             "wrong_executor":[event("output","match",item)], "flattened":[event("output","finish","done")],
             "other_run":[event("output","finish",Result("prior",{}))]}
    for name, events in tests.items():
        try:
            terminal(events, "trial")
        except ValueError:
            continue
        raise ValueError("accepted " + name)
    return list(tests)


def stats(ns):
    return {"median_ms": round(statistics.median(ns)/1e6, 5),
            "p95_ms": round(sorted(ns)[math.ceil(.95*len(ns))-1]/1e6,5)}


async def compare(repeats):
    graph = build()
    results = []
    for n in (1,64,1000):
        keys = [f"item{i}@2" for i in range(n)]
        offers = [f"item{i}@1" for i in range(n)] + list(reversed(keys[1::2]))
        truth = {"found":keys[1::2], "missing":keys[::2]}
        a, b = [], []
        for i in range(repeats + 1):
            job = Request(f"trial-{n}-{i}", keys, offers, {})
            for route in (("plain","graph") if i % 2 else ("graph","plain")):
                t = perf_counter_ns()
                value = prepare(job).split if route == "plain" else await execute(graph, job)
                ns = perf_counter_ns() - t
                require(value == truth, "incorrect match")
                if i:
                    (a if route == "plain" else b).append(ns)
        results.append({"keys": n, "trials_per_path": repeats, "plain":stats(a), "graph":stats(b)})
    return results


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=CACHE)
    parser.add_argument("--repeats", type=int, default=30)
    parser.add_argument("--strict", action="store_true", help="Fail even on the recorded upstream differences")
    args = parser.parse_args()
    require(args.repeats > 0, "choose a positive repetition count")
    sdk = version("agent-framework-core")
    require(sdk in BASE["python"], "unreviewed SDK")
    root = args.root.resolve()
    count = assets(root)
    base = controls(root)
    checks = schemas(root)
    rows = await skills(root)
    issues = [key for key in ("wrapper_final_only","wrapper_separate_reasoning") if not base[key]]
    issues.extend(k + ":readable_but_rejected" for k,v in rows.items() if v["sdk_load"] and not v["quick_validate"])
    if checks["model_removed"] == [True,False]:
        issues.append("manifest_alone_incomplete")
    if not rows["stub"]["sdk_load"]:
        issues.append("blank_scaffold_needs_edit")
    required = (all(base[k] for k in ("two_executors","direct_outputs","attributed_stream","observer","converter_script"))
        and checks["positive"] == [True,True] and checks["model_removed"][1] is False
        and all(rows[k]["sdk_load"] for k in ("unit-converter","microsoft-skill-creator","match-revisions"))
        and rows["match-revisions"]["quick_validate"])
    report = {"sdk":sdk,"python":platform.python_version(),"release_revision":BASE["python"][sdk],
              "verified_files":count,"controls":base,"skills":rows,"schema":checks,
              "observations":issues,"malformed_results_rejected":rejection_tests(),
              "stress":await compare(args.repeats),"selected_route":"pass" if required else "fail",
              "model_quality":"unmeasured"}
    require(count == assets(root), "frozen input changed during verification")
    print(json.dumps(report, indent=2))
    if not required or (args.strict and issues):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())

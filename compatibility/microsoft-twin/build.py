"""Derive the component graph from public design records, source inventories and typed fields."""

import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = json.loads((HERE / "design.json").read_bytes())
LEARN = json.loads((ROOT / "bootstrap/index.json").read_bytes())
REF = json.loads((ROOT / "reference/sources.lock.json").read_bytes())["repositories"]
LOCAL = "compatibility/microsoft-twin/"
APP = {r["id"]: r for r in LEARN["applications"]}


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def code(value):
    plain = re.sub("[^a-z0-9]+", "-", value.lower()).strip("-")
    return plain if len(plain) < 42 else plain[:33] + "-" + sha256(value.encode()).hexdigest()[:8]


def build():
    graph = {}

    def add(key, kind, goal, owner, source, ports=None, depends=(), **data):
        if key in graph or not re.fullmatch("[a-z][a-z0-9-]{1,49}", key):
            raise ValueError(key)
        edges = ([["parent", owner]] if owner else []) + [["depends_on", d] for d in depends]
        graph[key] = dict(kind=kind, purpose=goal, revision=1, source=source, links=edges, **data)
        if ports:
            graph[key]["input"], graph[key]["output"] = ports

    add("system", "intent", SPEC["use"], None, "state.json#/purpose")
    for k, text in {
        "bootstrap": "Recover a clean Microsoft application",
        "reference": "Consult related methods without activating them",
        "compatibility": "Measure actual fit and return a scoped finding",
    }.items():
        add(k, "scope", text, "system", k + "/state.json")
    for k, goal in SPEC["policies"].items():
        add(k, "constraint", goal, "system", LOCAL + "design.json#/policies/" + k)
    for k, (purpose, i, o) in SPEC["functions"].items():
        add("fn-" + k, "capability", purpose, "bootstrap", LOCAL + "design.json#/functions/" + k, (i, o))
    for k, (purpose, i, o, steps) in SPEC["families"].items():
        add(
            "goal-" + k,
            "intent",
            purpose,
            "bootstrap",
            LOCAL + "design.json#/families/" + k,
            (i, o),
            ["fn-" + step for step in steps.split()],
            status="functional interpretation",
        )
    for k, s in LEARN["sources"].items():
        add(
            "src-" + code(k),
            "source",
            "Recover " + s["repo"],
            "bootstrap",
            "bootstrap/index.json#/sources/" + k,
            depends=["preserve"],
            repo=s["repo"],
            commit=s["sha"],
            tree=s["tree"],
            archived=s["archived"],
            paths=s["paths"],
            inventory="bootstrap/" + s["inventory"],
            submodule=s["gitlink"],
            mirror="bootstrap/originals/" + k + "/",
            included=s["originals"],
        )
    for repo, s in REF.items():
        pointer = repo.replace("/", "~1")
        add(
            "ref-" + code(repo),
            "reference",
            s["purpose"],
            "reference",
            "reference/sources.lock.json#/repositories/" + pointer,
            depends=["preserve"],
            repo=repo,
            commit=s["revision"],
            tree=s["tree"],
            track=s["track"],
            inventory="reference/corpus/" + repo.replace("/", "--") + ".jsonl.gz",
            mirror="reference/originals/" + repo.replace("/", "--") + "/",
            submodule="reference/"
            + ("comparisons" if repo.startswith("github/") else "upstream")
            + "/"
            + repo,
        )
    guides = json.loads((HERE / "learn-observation.json").read_bytes())["tutorials"]
    for n, (id, app) in enumerate(APP.items()):
        family, symbol = SPEC["assignments"][id]
        anchor = "bootstrap/originals/" + app["source"] + "/"
        files = [anchor + p for p in app["entrypoints"]]
        matches = [p for p in files if symbol in (ROOT / p).read_text(encoding="utf8")]
        if not matches:
            raise ValueError("review implementation anchor " + id)
        goal, i, o, actions = SPEC["families"][family]
        add(
            id.lower(),
            "application",
            app["name"] + " (" + app["language"] + ")",
            "goal-" + family,
            "bootstrap/index.json#/applications/" + str(n),
            (i, o),
            ["src-" + code(app["source"])],
            application=id,
            symbol=symbol,
            implementation=matches[0],
            files=files,
            status={"A12": "browser control", "A04": "selected handlers only"}.get(id, "source reviewed"),
        )
        graph[id.lower()]["links"].extend([["maps_to", "fn-" + fn] for fn in actions.split()])
        if id in guides:
            add(
                "guide-" + id.lower(),
                "guide",
                "Start the " + app["language"] + " " + app["name"] + " sample",
                id.lower(),
                LOCAL + "learn-observation.json#/tutorials/" + id,
                url=guides[id],
            )
            graph["guide-" + id.lower()]["links"].append(["supports", id.lower()])
    for n, item in enumerate(LEARN["building_blocks"]):
        role = item["capability"]
        if "block-" + role not in graph:
            add(
                "block-" + role,
                "capability",
                item["name"],
                "bootstrap",
                LOCAL + "design.json#/blockinterfaces/" + role,
                SPEC["blockinterfaces"][role],
            )
        deps = ["src-" + code(item["source"])]
        if item["application"]:
            deps.append(item["application"].lower())
        add(
            item["id"].lower(),
            "building-block",
            item["name"] + " (" + item["language"] + ")",
            "block-" + role,
            "bootstrap/index.json#/building_blocks/" + str(n),
            SPEC["blockinterfaces"][role],
            deps,
            guide=item["guide"],
            status=item["guide_status"],
            files=["bootstrap/originals/" + item["source"] + "/" + f for f in item["entrypoints"]],
        )
        if "application_path" in item:
            host = APP[item["application"]]["source"]
            graph[item["id"].lower()]["files"].append(
                "bootstrap/originals/" + host + "/" + item["application_path"]
            )
    add(
        "control",
        "requirement",
        "Maintain a stable Microsoft control across comparisons",
        "compatibility",
        "bootstrap/catalog.py",
        depends=["bootstrap", "preserve"],
    )
    add(
        "skills",
        "experiment",
        "Compare revision matching directly and through a workflow",
        "compatibility",
        "compatibility/skills-lab/state.json",
        depends=["reference", "ref-microsoft-agent-framework"],
    )
    add(
        "browser",
        "experiment",
        "Reconstruct a chat client independently",
        "compatibility",
        "compatibility/twin-01/state.json",
        depends=["a12", "control", "isolate"],
        identity=SPEC["application"],
    )
    add(
        "interface",
        "problem",
        "A working client and a working server can still disagree on the wire",
        "compatibility",
        LOCAL + "design.json#/bridge",
        depends=["browser", "a04"],
    )
    add(
        "adapter",
        "intervention",
        "Join the two interfaces without changing either original",
        "compatibility",
        LOCAL + "design.json#/bridge",
        depends=["interface", "authority"],
    )
    fields = json.loads((HERE / "fields.json").read_bytes())
    for section, parent, app in [("client", "browser", "a12"), ("bridge", "adapter", "a04")]:
        for k, (purpose, i, o, accept, defeat, *params) in SPEC[section].items():
            source = LOCAL + "design.json#/" + section + "/" + k
            deps = [app]
            if params:
                mapping = {
                    k + "/" + name: dict(
                        value=value,
                        origin=APP["A04"]["entrypoints"][0 if k in ("select", "serve") else 1],
                    )
                    for name, value in params[0].items()
                }
            else:
                mapping = {p: v for p, v in fields.items() if p.startswith(k + "/")}
            for path, v in mapping.items():
                fid = "field-" + code(path)
                origin = "bootstrap/originals/" + APP[app.upper()]["source"] + "/" + v["origin"]
                if not (ROOT / origin).is_file():
                    raise ValueError(origin)
                location = (
                    source + "/5/" + path.split("/")[-1]
                    if params
                    else LOCAL + "fields.json#/" + path.replace("/", "~1") + "/value"
                )
                # The transport consumes options declared by the sample page. Keep both anchors.
                declared = origin
                if k == "request":
                    source_file = (
                        "src/config/global-config.js"
                        if path in ("request/method", "request/context/approach")
                        else "index.html"
                    )
                    declared = "bootstrap/originals/azure-openai-chat-frontend/" + source_file
                elif path == "intake/empty":
                    declared = (
                        "bootstrap/originals/azure-openai-chat-frontend/src/components/chat-controller.ts"
                    )
                add(
                    fid,
                    "field",
                    "Bind " + path,
                    k,
                    location,
                    depends=[app],
                    path=path,
                    value=v["value"],
                    origin=origin,
                    definition=declared,
                )
                deps.append(fid)
            add(k, "operation", purpose, parent, source, (i, o), deps, accept=accept, defeat=defeat)
            graph[k]["links"].append(["implements", "fn-" + SPEC["realizes"][k]])
    for name, components, purpose in [
        ("client", "intake history request stream format failure reset", "Recreate the client model"),
        ("join", "select nest serve translate", "Translate the streaming exchange"),
        (
            "conversation",
            "intake history request select nest serve translate stream format failure reset",
            "Run the combined lifecycle, including recovery and reset",
        ),
    ]:
        keys = components.split()
        add(
            "recipe-" + name,
            "assembly",
            purpose,
            "compatibility",
            LOCAL + "build.py",
            (graph[keys[0]]["input"], graph[keys[-1]]["output"]),
            keys,
            order=keys,
        )
    for name, goal, deps, location in [
        (
            "clean",
            "Verify all pins, source paths and selected bytes",
            ["control", "reference"],
            "bootstrap/catalog.py",
        ),
        (
            "original",
            "Reproduce the 27 first comparison cases",
            ["recipe-client"],
            "compatibility/twin-01/results.json",
        ),
        (
            "raw",
            "Detect the direct protocol mismatch",
            ["interface", "request", "serve"],
            LOCAL + "exercise.py",
        ),
        (
            "fit",
            "Confirm the adapted conversation",
            ["recipe-conversation", "recipe-join"],
            LOCAL + "exercise.py",
        ),
        (
            "recorded",
            "Preserve citations and suggestions in a recorded Python response",
            ["translate", "format", "stream"],
            LOCAL + "fixtures/chat-followup.jsonlines",
        ),
        (
            "exchange",
            "Return evidence to the model through typed ports",
            [
                "skills",
                "feedback",
                "recipe-conversation",
                "test-original",
                "test-fit",
                "test-raw",
                "test-recorded",
            ],
            LOCAL + "exchange.py",
        ),
    ]:
        add("test-" + name, "test", goal, "compatibility", location, depends=deps)
    for n, item in enumerate(
        json.loads((ROOT / "compatibility/twin-01/results.json").read_bytes())["observations"]
    ):
        add(
            "case-" + code(item["step"]),
            "observation",
            item["step"],
            "test-original",
            "compatibility/twin-01/results.json#/observations/" + str(n),
            status="previous observation",
        )
    for n, item in enumerate(
        json.loads((ROOT / "compatibility/twin-01/results.json").read_bytes())["recorded_checks"]
    ):
        add(
            "recorded-" + code(item["case"]),
            "observation",
            item["case"],
            "test-original",
            "compatibility/twin-01/results.json#/recorded_checks/" + str(n),
            status="previous observation",
        )
    add(
        "learn-check",
        "observation",
        "Recheck the listings and current source revisions",
        "test-clean",
        LOCAL + "learn-observation.json",
        depends=[k for k, v in graph.items() if v["kind"] == "source"],
    )
    for k, test, goal, ref, status in [
        ("direct", "raw", "A successful status concealed an unusable reply", "direct", "reopen"),
        ("adapted", "fit", "Three local turns preserved settings and history", "adapted", "keep"),
        ("rebuilt", "fit", "Compare the assembled model to the control", "model_reconstruction", "keep"),
        (
            "rich",
            "recorded",
            "Protect answers with citations and follow-up questions",
            "recorded",
            "held",
        ),
        (
            "digit",
            "recorded",
            "Change one character in the citation and compare the visible answer",
            "recorded/counterfactual",
            "diagnostic",
        ),
    ]:
        add(
            "observed-" + k,
            "observation",
            goal,
            "test-" + test,
            LOCAL + "results.json#/" + ref,
            status=status,
        )
    for n, k in enumerate(json.loads((HERE / "results.json").read_bytes())["refused"]):
        add(
            "guard-" + code(k),
            "observation",
            "Decline " + k,
            "test-fit",
            LOCAL + "results.json#/refused/" + str(n),
            status="refused",
        )
    add(
        "return-case",
        "observation",
        "Return evidence and reopen only the unsupported claims",
        "test-exchange",
        LOCAL + "exchange.json#/response",
        depends=["observed-direct", "observed-adapted", "observed-rebuilt", "observed-rich"],
        status="revise",
    )
    add(
        "return-stale",
        "observation",
        "Hold an answer for a different run",
        "test-exchange",
        LOCAL + "exchange.json#/challenges/stale_run",
        status="held",
    )
    for row in graph.values():
        if row["kind"] == "observation":
            row["links"].append(["supports", row["links"][0][1]])
    return graph


def reverse(graph):
    edges = {k: [] for k in graph}
    files = {}
    for k, row in graph.items():
        for rel, other in row["links"]:
            if other not in edges:
                raise ValueError("missing " + other)
            edges[other].append([rel, k])
        for location in {
            row["source"],
            row.get("origin"),
            row.get("implementation"),
            row.get("inventory"),
            row.get("submodule"),
            row.get("mirror"),
            row.get("definition"),
            *row.get("files", []),
        } - {None}:
            files.setdefault(location.split("#")[0], set()).add(k)
    return dict(incoming=edges, sources={p: sorted(v) for p, v in sorted(files.items())})


if __name__ == "__main__":
    g = build()
    save("objects.json", g)
    save("reverse.json", reverse(g))
    print(len(g), dict(Counter(v["kind"] for v in g.values())))

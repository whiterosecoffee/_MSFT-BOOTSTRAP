"""Audit the mapping, exercise its failure boundaries, or trace an indexed file to its consumers."""

import argparse
import copy
import gzip
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from assemble import check, resolve
from build import HERE, LEARN, ROOT, build, reverse
from case import view
from project import identifier, projection, restore


def read(path):
    return json.loads((HERE / path).read_bytes())


def rows(source):
    path = ROOT / source["inventory"]
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def pointer(source):
    path, _, fragment = source.partition("#")
    file = ROOT / path
    check(file.is_file(), source)
    if fragment:
        item = json.loads(file.read_bytes())
        for k in fragment.split("/")[1:]:
            k = k.replace("~1", "/").replace("~0", "~")
            item = item[int(k)] if isinstance(item, list) else item[k]
        return item


def impacted(rev, key):
    answer = set()
    pending = [key]
    while pending:
        name = pending.pop()
        for relation, candidate in rev["incoming"][name]:
            if relation == "depends_on" and candidate != key and candidate not in answer:
                answer.add(candidate)
                pending.append(candidate)
    return sorted(answer)


def trace(graph, key):
    rev = reverse(graph)
    if key.startswith("intent-msft-"):
        key = key.removesuffix(".json#/id").removeprefix("intent-msft-")
    if key.startswith("compatibility/microsoft-twin/objects.json#/"):
        key = key.split("#/", 1)[1]
    selected = {key} if key in graph else set(rev["sources"].get(key, []))
    leaf = []
    for name, source in graph.items():
        if "inventory" not in source:
            continue
        for prefix in (source["submodule"] + "/", source["mirror"], source["repo"] + "/"):
            if key.startswith(prefix):
                path = key[len(prefix) :]
                matches = [r for r in rows(source) if r[0] == path]
                if matches:
                    leaf.append(
                        dict(source=name, revision=source["commit"], path=path, blob=matches[0][1])
                    )
                    selected.add(name)
                    selected.update(rev["sources"].get(source["mirror"] + path, []))
                break
    check(selected, "unknown key or path")
    results = []
    for name in sorted(selected):
        chain = []
        node = name
        while node:
            check(node not in chain, "parent cycle")
            chain.append(node)
            node = next((k for rel, k in graph[node]["links"] if rel == "parent"), None)
        results.append(
            dict(
                id=name,
                intent=identifier(name),
                purpose=graph[name]["purpose"],
                anchors=sorted(
                    {
                        graph[name][k]
                        for k in ("implementation", "definition", "origin")
                        if k in graph[name]
                    }
                ),
                incoming=rev["incoming"][name],
                source=graph[name]["source"],
                parents=chain[1:],
                links=graph[name]["links"],
                impacted=impacted(rev, name),
            )
        )
    return {"paths": leaf, "matches": results}


def exercise():
    graph = read("objects.json")
    check(build() == graph, "stale projection")
    rev = reverse(graph)
    check(rev == read("reverse.json"), "stale reverse links")
    check(projection(graph) == read("handoff.json"), "stale intent handoff")
    check(resolve(restore(read("handoff.json"), graph)) == read("model.json"), "model return drift")
    for key, row in graph.items():
        if row["kind"] == "field":
            pointer(row["definition"])
            found = trace(graph, identifier(key) + ".json#/id")["matches"]
            check([m["id"] for m in found] == [key], "broken field identity")
    anchors = trace(graph, "Azure-Samples/azure-openai-chat-frontend/index.html")
    check("field-request-context-top" in {r["id"] for r in anchors["matches"]}, "source mapping")
    edge_count = sum(len(row["links"]) for row in graph.values())
    rehearsal = read("rehearsal.json")
    check(
        rehearsal["objects"] == len(graph)
        and rehearsal["resolved_links"] == edge_count
        and rehearsal["model_round_trip"],
        "writer proof drift",
    )
    counts = Counter()
    paths = set()
    for name, row in graph.items():
        actual = pointer(row["source"])
        if row["kind"] == "field":
            check(row["value"] == actual, "field source " + name)
        if row.get("origin"):
            pointer(row["origin"])
        if "inventory" in row:
            entries = list(rows(row))
            check(len(set(p[0] for p in entries)) == len(entries), name)
            if "included" in row:
                check(
                    len(entries) == row["paths"] and set(row["included"]) <= {p[0] for p in entries}, name
                )
            paths.update(row["mirror"] + p[0] for p in entries)
            counts[row["kind"]] += len(entries)
        chain = trace_parent(graph, name)
        check(chain[-1] == "system", "not reachable " + name)
    check(counts == {"source": 2990, "reference": 90325}, "coverage drift")
    for row in graph.values():
        check(set(row.get("files", [])) <= paths, "unindexed implementation")
        for field in ("origin", "definition", "implementation"):
            if field in row:
                check(row[field] in paths, "unknown source anchor")
    observed = read("learn-observation.json")
    check(set(observed["tutorials"]) == {"A01", "A04", "A09", "A11", "A13"}, "tutorial change")
    check(len({b["capability"] for b in LEARN["building_blocks"]}) == 5, "block capability gap")
    observed_run = read("results.json")
    check(
        observed_run["pins"] == [read("model.json")["client"]["control"], read("model.json")["server"]],
        "wrong controls",
    )
    direct = observed_run["direct"]
    check(
        not direct["compatible"]
        and direct["http"][0]["status"] == 200
        and direct["ui"][0]["error"]
        and not direct["http"][0]["settings"],
        "review raw result",
    )
    fixed = observed_run["adapted"]
    check(
        fixed["compatible"]
        and [t["messages"] for t in fixed["http"]] == [1, 3, 1]
        and all(t["answer"] and not t["error"] for t in fixed["ui"]),
        "review adapted result",
    )
    variant = observed_run["model_reconstruction"]["variant"]
    check(
        variant["field"] == "field-request-context-top"
        and variant["before"] == 3
        and variant["after"] == 2
        and variant["client"] == variant["handler"] == [2, 2, 2]
        and variant["remaining_request_and_result_equal"],
        "recombination failed",
    )
    recorded = observed_run["recorded"]
    check(
        recorded["adapter"] == "held"
        and not recorded["envelope_only"]["visible_answer"]
        and "Paris" in recorded["counterfactual"]["visible_answer"],
        "review recorded evidence",
    )
    reply = read("exchange.json")["response"]
    check(
        [r["route"] for r in reply["rows"]] == ["keep", "reopen", "keep", "reopen"]
        and not reply["closed"]
        and reply["decision"] == "revise",
        "review feedback",
    )
    check(observed["apps"] == [x["learn_repo"] for x in LEARN["applications"]], "Learn listing change")
    check(len(observed["blocks"]) == len(LEARN["building_blocks"]) == 6, "listing gap")
    pins = {s["repo"]: s for s in LEARN["sources"].values()}
    check(len(observed["repositories"]) == len(pins) == 16, "pin count")
    for rec in observed["repositories"]:
        s = pins.pop(rec["source"])
        check(
            rec["match"]
            and [s["ref"], s["sha"], s["tree"], s["archived"]]
            == [rec["branch"], rec["observed"], rec["tree"], rec["archived"]],
            "observation drift",
        )
    with tempfile.TemporaryDirectory() as tmp:
        # A fresh interpreter gets just the assembler and the object projection.
        for name in ("assemble.py", "objects.json"):
            (Path(tmp) / name).write_bytes((HERE / name).read_bytes())
        result = json.loads(
            subprocess.check_output([sys.executable, "-IB", "assemble.py", "objects.json"], cwd=tmp)
        )
    check(
        result == read("model.json") and result["client"] == read("../twin-01/model.json"),
        "reconstruction failed",
    )
    check(view(graph, read("exchange.json")) == read("case.json"), "case drift")
    # Force a revision-local change and require the expected impact without changing a sibling.
    mutated = copy.deepcopy(graph)
    mutated["field-request-context-top"]["value"] = 2
    change = resolve(mutated)
    baseline = copy.deepcopy(result)
    baseline["client"]["operations"]["request"]["context"]["top"] = 2
    check(change == baseline and result != change, "unrelated model changed")
    affected = impacted(rev, "field-request-context-top")
    check("test-fit" in affected and "test-clean" not in affected, "wrong impact")
    for remove in ("nest", "field-request-context-top", "src-azure-search-openai-demo"):
        trial = copy.deepcopy(graph)
        del trial[remove]
        try:
            resolve(trial)
        except ValueError:
            pass
        else:
            raise ValueError("missing prerequisite accepted " + remove)
    trial = copy.deepcopy(graph)
    trial["nest"]["input"] = "Unsupported"
    try:
        resolve(trial)
    except ValueError:
        pass
    else:
        raise ValueError("wrong port accepted")
    # Check baseline bytes and tree identity independently from the semantic projection.
    for args in [
        ["bootstrap/catalog.py"],
        ["reference/inventory.py", "--verify"],
        ["reference/sources.py", "verify"],
    ]:
        subprocess.run([sys.executable, "-B", *args], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    return {
        "objects": len(graph),
        "relationships": edge_count,
        "root_reachable": len(graph),
        "kinds": dict(Counter(r["kind"] for r in graph.values())),
        "indexed_paths": dict(counts),
        "handoff_round_trip": True,
        "traceable_fields": sum(r["kind"] == "field" for r in graph.values()),
        "fresh_process_reconstruction": result["client"] == read("../twin-01/model.json"),
        "isolated_change": {
            "object": "field-request-context-top",
            "recheck": affected,
            "stable": ["server", "adapter", "test-clean"],
        },
        "invalid_assemblies_rejected": 4,
        "verified_pins": 16,
        "private_index_updated": False,
    }


def trace_parent(graph, k):
    path = []
    while k:
        check(k not in path, "cycle " + k)
        path.append(k)
        k = next((key for rel, key in graph[k]["links"] if rel == "parent"), None)
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trace", help="Object ID or exact source path")
    args = p.parse_args()
    print(json.dumps(trace(read("objects.json"), args.trace) if args.trace else exercise(), indent=2))

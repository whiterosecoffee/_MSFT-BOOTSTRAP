"""Prepare the handoff to a flat intent graph. The rehearsal never modifies the supplied owner."""

import argparse
import hashlib
import json
import runpy
import tempfile
from argparse import Namespace
from pathlib import Path

from assemble import check, resolve

ROOT = Path(__file__).resolve().parent
NATIVE = {
    "intent-root-hook.py": "254401e36646de0d493651de91fb9aa8881c7630",
    "schemas/intent-instance.schema.json": "8f47279368f2589f8ba325c96b6a263e5ba0fd38",
    "schemas/intent-index.schema.json": "d5f3c9a498208d7308b30278b3db58ec48c23295",
}


def identifier(key):
    return "intent-msft-" + key


def projection(g):
    items = {}
    for key, row in sorted(g.items()):
        name = identifier(key)
        subtype = {
            "problem": "problem",
            "intervention": "intervention",
            "operation": "intervention",
            "application": "expression",
            "building-block": "expression",
            "assembly": "expression",
        }.get(row["kind"], "instance")
        items[name] = {
            "class": "intent." + subtype + ".v1",
            "title": row["purpose"],
            "expression": row["purpose"],
            "source": "compatibility/microsoft-twin/objects.json#/" + key,
            "links": [
                dict(relation=rel, ref=identifier(dest) + ".json#/id") for rel, dest in row["links"]
            ],
        }
    return items


def restore(items, source):
    """Follow only local typed references. Record files carry links, source pointers carry domain detail."""
    graph = {}
    for name, item in items.items():
        key = name.removeprefix("intent-msft-")
        check(
            name == identifier(key)
            and key in source
            and item["source"] == "compatibility/microsoft-twin/objects.json#/" + key,
            "unresolved source " + name,
        )
        row = source[key]
        check(item["expression"] == row["purpose"], "source purpose drift " + name)
        edges = []
        for link in item["links"]:
            target = link["ref"].removesuffix(".json#/id")
            check(target in items and target + ".json#/id" == link["ref"], "unresolved target " + name)
            edges.append([link["relation"], target.removeprefix("intent-msft-")])
        graph[key] = dict(row, links=edges, purpose=item["expression"])
    check(graph == source and projection(graph) == items, "return mapping changed")
    return graph


def rehearse(owner, items):
    # Use only the reviewed writer and the two schemas. No access to owner cases, index or receipt state.
    with tempfile.TemporaryDirectory(prefix="model-rehearsal-") as tmp:
        work = Path(tmp)
        for path, oid in NATIVE.items():
            data = (owner / path).read_bytes()
            check(
                hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == oid,
                "review changed input " + path,
            )
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_bytes(data)
        (work / "_INDEX.json").write_text("[]\n")
        api = runpy.run_path(str(work / "intent-root-hook.py"))
        # Each field is owned by an operation that consumes it. Start with its
        # parent and refine that operation once all its input records exist.
        remaining = set(items)
        order = []
        deferred = []
        with api["locked"]():
            check(api["recover"]() is None, "unexpected pending record")
            while remaining:
                ready = []
                for name in sorted(remaining):
                    links = items[name]["links"]
                    waiting = [link for link in links if link["ref"].split(".")[0] in remaining]
                    if not waiting or all(
                        link["relation"] == "depends_on" and link["ref"].startswith("intent-msft-field-")
                        for link in waiting
                    ):
                        ready.append(name)
                check(ready, "unresolved reference cycle")
                for name in ready:
                    item = items[name]
                    available = [
                        link for link in item["links"] if link["ref"].split(".")[0] not in remaining
                    ]
                    if available != item["links"]:
                        deferred.append(name)
                    args = Namespace(
                        name=name,
                        expression=item["expression"],
                        object_class=item["class"],
                        mode="new",
                        expected_revision=None,
                        replace_links=False,
                        title=item["title"],
                        source_surface="synthetic application model",
                        source_locator=item["source"],
                        session_id=None,
                        link=available,
                    )
                    result = api["capture"](args)
                    check(result["revision"] == 1 and result["decision"] == "captured_and_indexed", name)
                    remaining.remove(name)
                    order.append(name)
            for name in deferred:
                item = items[name]
                current = api["current_record"](name, api["read_index"]())[0]
                args = Namespace(
                    name=name,
                    expression=item["expression"],
                    object_class=item["class"],
                    mode="refine",
                    expected_revision=current["revision"],
                    replace_links=True,
                    title=item["title"],
                    source_surface="synthetic application model",
                    source_locator=item["source"],
                    session_id=None,
                    link=item["links"],
                )
                check(api["capture"](args)["revision"] == 2, "stale refinement")
        index = api["read_index"]()
        check(len(index) == len(items), "unexpected count")
        paths = {}
        refs = 0
        returned = {}
        for name, item in items.items():
            record, path, _position, entry = api["current_record"](name, index)
            check(record["links"] == item["links"] == entry["links"], name)
            check(
                record["source"]["locator"] == item["source"]
                and record["expression"] == item["expression"],
                name,
            )
            for link in record["links"]:
                check(api["resolve_ref"](link["ref"]) in items, link)
                refs += 1
            paths[name] = path.name
            returned[name] = dict(
                item,
                expression=record["expression"],
                source=record["source"]["locator"],
                links=record["links"],
            )
        check(len(set(paths.values())) == len(items), "duplicate path")
        graph = restore(returned, json.loads((ROOT / "objects.json").read_bytes()))
        check(
            resolve(graph) == json.loads((ROOT / "model.json").read_bytes()),
            "writer round trip changed model",
        )
        return dict(
            objects=len(paths),
            resolved_links=refs,
            mode="isolated empty index",
            model_round_trip=True,
            writer_blob=NATIVE["intent-root-hook.py"],
            initial_revisions=len(order),
            linked_after_fields=len(deferred),
            real_registration=False,
            owner_writes=0,
            receipt_export=False,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--owner", type=Path, help="Review the exact writer and schemas in a temporary empty index"
    )
    args = p.parse_args()
    objects = json.loads((ROOT / "objects.json").read_bytes())
    items = projection(objects)
    if args.owner:
        check(json.loads((ROOT / "handoff.json").read_bytes()) == items, "stale handoff")
        result = rehearse(args.owner, items)
    else:
        result = items
    print(json.dumps(result, ensure_ascii=False, indent=2))

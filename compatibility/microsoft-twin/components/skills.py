"""Trace skill files as data. Do not import, execute, install or activate a package."""

import gzip
import json
import re
from collections import Counter
from pathlib import Path

import yaml

from schema import ROOT, blob, need

FIELDS = {
    "name": "required",
    "description": "required",
    "license": "optional",
    "compatibility": "optional",
    "metadata": "optional",
    "allowed-tools": "experimental",
}


def inspect_skills(graph):
    indexes = {}
    packages = {}
    counts = Counter()
    files = set()
    occurrences = 0
    for key, node in graph.items():
        if node["kind"] != "reference" or node["repo"].startswith("github/"):
            continue
        idx = ROOT / node["inventory"]
        with gzip.open(idx, "rt") as f:
            listings = {p[0]: p[1] for line in f if Path((p := json.loads(line))[0]).name == "SKILL.md"}
        if not listings:
            continue
        folder = ROOT / node["mirror"]
        occurrences += len(listings)
        files.update(listings.values())
        indexes[key] = dict(
            file=node["inventory"], pin=node["commit"], track=node["track"], count=len(listings)
        )
        for file in sorted(folder.rglob("SKILL.md")):
            raw = file.read_bytes()
            path = file.relative_to(folder).as_posix()
            need(listings[path] == blob(raw), "source mismatch " + path)
            prefix, header, body = raw.decode("utf-8-sig").split("---", 2)
            need(not prefix.strip(), "frontmatter " + path)
            node_tree = yaml.compose(header, Loader=yaml.SafeLoader)
            names = [k.value for k, _ in node_tree.value]
            item = yaml.safe_load(header)
            name = item.get("name", "")
            faults = []
            if len(set(names)) != len(names):
                faults.append("duplicate field")
            if (
                name != file.parent.name
                or not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name)
                or len(name) > 64
            ):
                faults.append("name")
            if not (
                isinstance(item.get("description"), str)
                and item["description"].strip()
                and len(item["description"]) <= 1024
            ):
                faults.append("description")
            if "compatibility" in item and (
                not isinstance(item["compatibility"], str) or len(item["compatibility"]) > 500
            ):
                faults.append("compatibility")
            if "metadata" in item and not isinstance(item["metadata"], dict):
                faults.append("metadata")
            if "allowed-tools" in item and not isinstance(item["allowed-tools"], str):
                faults.append("allowed-tools")
            if not body.strip():
                faults.append("body")
            counts.update(names)
            address = key + "/" + path
            packages[address] = dict(
                name=name,
                source=node["mirror"] + path,
                blob=listings[path],
                fields=names,
                extensions=sorted(set(names) - FIELDS.keys()),
                issues=faults,
            )
    return dict(
        source="profiles.json#/sources/skills",
        parent="pattern/skill-file",
        schema=FIELDS,
        inventories=indexes,
        packages=packages,
    ), dict(
        indexed_paths=occurrences,
        distinct_blobs=len(files),
        headers_reviewed=len(packages),
        fields=dict(counts),
        issues=sum(bool(v["issues"]) for v in packages.values()),
        extensions=sum(bool(v["extensions"]) for v in packages.values()),
        activated=0,
    )

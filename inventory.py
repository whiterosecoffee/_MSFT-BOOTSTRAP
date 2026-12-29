"""Verify tracked Git paths and search the compact catalog without downloading external code."""
import argparse
import configparser
import subprocess
import gzip
import hashlib
import json
from collections import Counter
from sources import ROOT, CAT, repo_path


def tree_id(tree):
    rows = []
    for name, item in tree.items():
        mode, oid = ("40000", tree_id(item)) if isinstance(item, dict) else item
        key = (name + ("/" if mode == "40000" else "")).encode()
        rows.append((key, (mode + " " + name).encode() + b"\0" + bytes.fromhex(oid)))
    body = b"".join(row[1] for row in sorted(rows))
    return hashlib.sha1(f"tree {len(body)}\0".encode() + body).hexdigest()


def rows(repo):
    with gzip.open(ROOT / "corpus" / (repo_path(repo)+".jsonl.gz"), "rt", encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def check(repo):
    data, entries, blobs, phases = {}, set(CAT[repo]["entrypoints"]), [], Counter()
    for name, sha, mode in rows(repo):
        phases[mode] += 1
        entries.discard(name)
        current = data
        *parts, leaf = name.split("/")
        for part in parts:
            current = current.setdefault(part, {})
        if leaf in current:
            raise ValueError("duplicate path")
        current[leaf] = (mode, sha)
        if leaf == "SKILL.md":
            blobs.append(sha)
    if entries:
        raise ValueError(f"missing {entries}")
    for root, wanted in CAT[repo].get("subtrees", {"":CAT[repo]["tree"]}).items():
        sub = data
        for part in root.split("/") if root else ():
            sub = sub[part]
        if tree_id(sub) != wanted:
            raise ValueError(f"{repo}/{root} tree mismatch")
    return phases, blobs


def imports():
    """Check the recorded URLs and pins without contacting or executing a submodule."""
    config = configparser.ConfigParser(interpolation=None)
    with (ROOT / ".gitmodules").open(encoding="utf8") as source:
        config.read_file(source)
    expected = {}
    for repo, info in CAT.items():
        path = ("comparisons/" if repo.startswith("github/") else "upstream/") + repo
        section = config[f'submodule "{path}"']
        if (section["path"] != path or section["url"] != f"https://github.com/{repo}.git"
                or not section.getboolean("shallow")):
            raise ValueError(f"incorrect import for {repo}")
        expected[path] = info["revision"]
    if len(config.sections()) != len(expected):
        raise ValueError("unexpected submodule section")
    if not (ROOT / ".git").exists():
        return {"urls": len(expected), "gitlinks": "unavailable in an archive"}
    raw = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
    observed = {}
    for item in raw.decode().split("\0"):
        if item.startswith("160000 "):
            fields, path = item.split("\t", 1)
            mode, oid, stage = fields.split()
            if stage != "0" or path in observed:
                raise ValueError(f"unresolved submodule {path}")
            observed[path] = oid
    if observed != expected:
        raise ValueError("submodule commits differ from sources.lock.json")
    return {"urls": len(expected), "gitlinks": len(observed)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*")
    parser.add_argument("--repo", choices=CAT)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    total, skills = Counter(), []
    for name in ([args.repo] if args.repo else CAT):
        if args.verify:
            counts, oids = check(name)
            total.update(counts)
            skills.extend(oids)
        else:
            for path, sha, mode in rows(name):
                if all(t.lower() in (name+"/"+path).lower() for t in args.terms):
                    print(name, CAT[name]["revision"], path, sha, sep="\t")
    if args.verify:
        print(json.dumps({"imports": imports(), "entries": sum(total.values()), "by_mode":total, "skills":len(skills),
                          "distinct_skill_blobs":len(set(skills))}, indent=2))

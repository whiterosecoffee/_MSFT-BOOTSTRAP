"""Verify the Learn snapshot offline, show one item, or check remote drift on request."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from source_tree import tree_id

INDEX = json.loads((HERE / "index.json").read_text(encoding="utf8"))
SOURCES = INDEX["sources"]
APPS = INDEX["applications"]
BLOCKS = INDEX["building_blocks"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, timeout=90).strip()


def verify_paths(name, source):
    nested, files = {}, {}
    for line in (HERE / source["inventory"]).read_text(encoding="utf8").splitlines():
        path, sha, mode, size = json.loads(line)
        p = PurePosixPath(path)
        require(not p.is_absolute() and ".." not in p.parts and str(p) == path, path)
        require(mode in ("100644", "100755"), "Review new file type " + path)
        *dirs, leaf = p.parts
        node = nested
        for part in dirs:
            node = node.setdefault(part, {})
        require(leaf not in node, "duplicate path " + path)
        node[leaf] = mode, sha
        files[path] = (sha, mode, size)
    require(tree_id(nested) == source["tree"], name + " inventory tree mismatch")
    require(len(files) == source["paths"] and sum(r[2] for r in files.values()) == source["bytes"],
            name + " inventory totals mismatch")
    for path in source["originals"]:
        file = HERE / "originals" / name / path
        require(file.is_file() and not file.is_symlink(), str(file))
        data = file.read_bytes()
        oid = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        sha, mode, size = files[path]
        require(oid == sha and size == len(data), name + "/" + path + " content changed")
        if sys.platform != "win32":
            require(bool(file.stat().st_mode & 0o111) == (mode == "100755"), "file mode " + path)
    return files


def verify():
    for group, prefix, count in ((APPS, "A", 13), (BLOCKS, "B", 6)):
        require([x["id"] for x in group] == [f"{prefix}{i:02d}" for i in range(1, count+1)],
                prefix + " catalog incomplete")
    apps = {a["id"]: a["source"] for a in APPS}
    require(len(set(apps.values())) == 13, "duplicate application")
    require({x["source"] for x in APPS + BLOCKS} == set(SOURCES), "source coverage")
    require(len({x["capability"] for x in BLOCKS}) == 5, "building block grouping")
    config = configparser.ConfigParser(interpolation=None)
    config.read(ROOT / ".gitmodules", encoding="utf8")
    files, pins, originals, checked_out = {}, {}, set(), []
    for name, source in SOURCES.items():
        files[name] = verify_paths(name, source)
        originals.update(name + "/" + path for path in source["originals"])
        where = source["gitlink"]
        category = "templates" if name in apps.values() else "blocks"
        require(where == f"bootstrap/{category}/{name}", name + " import path")
        section = config[f'submodule "{where}"']
        require(source["repo"] == "Azure-Samples/" + name and section["path"] == where
                and section["url"] == f'https://github.com/{source["repo"]}.git'
                and section.getboolean("shallow"), where)
        pins[where] = source["sha"]
        checkout = ROOT / where
        if (checkout / ".git").exists():
            require(git("rev-parse", "HEAD", cwd=checkout) == source["sha"]
                    and git("rev-parse", "HEAD^{tree}", cwd=checkout) == source["tree"]
                    and not git("status", "--porcelain", cwd=checkout), where + " modified checkout")
            checked_out.append(name)
        elif checkout.exists():
            require(checkout.is_dir() and not any(checkout.iterdir()), where + " unexpected files")
    require({s for s in config.sections() if s.startswith('submodule "bootstrap/')} ==
            {f'submodule "{p}"' for p in pins}, "unexpected module")
    require({f.relative_to(HERE / "originals").as_posix() for f in (HERE / "originals").rglob("*")
             if f.is_file() or f.is_symlink()} == originals, "original file set changed")
    require({p.name for p in (HERE / "paths").iterdir()} ==
            {Path(s["inventory"]).name for s in SOURCES.values()}, "inventory set changed")
    for item in APPS + BLOCKS:
        name = item["source"]
        for path in item["entrypoints"]:
            require(path in files[name], item["id"] + " missing " + path)
            if SOURCES[name]["originals"]:
                require(path in SOURCES[name]["originals"], item["id"] + " missing local entry")
        if item.get("application"):
            app = apps[item["application"]]
            if "application_path" in item:
                require(item["application_path"] in SOURCES[app]["originals"], item["id"])
    a12 = SOURCES[apps["A12"]]
    require(len(a12["originals"]) == a12["paths"] and
            a12["bytes"] == min(SOURCES[n]["bytes"] for n in apps.values()), "review twin selection")
    in_git = (ROOT / ".git").exists()
    if in_git:
        links = {}
        for line in git("ls-files", "--stage", "--", "bootstrap").splitlines():
            fields, path = line.split("\t", 1)
            mode, oid, stage = fields.split()
            require(stage == "0", "unresolved " + path)
            if mode == "160000":
                links[path] = oid
        require(links == pins, "Git source pins changed")
    return dict(templates=len(APPS), building_block_entries=len(BLOCKS), capabilities=5,
                sources=len(SOURCES), archived_templates=sum(SOURCES[n]["archived"] for n in apps.values()),
                application_paths=sum(len(files[n]) for n in apps.values()),
                total_paths=sum(map(len, files.values())), original_files=len(originals),
                gitlinks=len(pins) if in_git else "archive, unavailable", checkouts=checked_out)


def drift(names):
    issues = 0
    for name in sorted(names):
        source = SOURCES[name]
        try:
            live = git("ls-remote", "--symref", f'https://github.com/{source["repo"]}.git', "HEAD")
            expected = f'ref: refs/heads/{source["ref"]}\tHEAD\n{source["sha"]}\tHEAD'
            if live != expected:
                issues = max(issues, 1)
                print(name, "review", source["sha"], "->", live)
            else:
                print(name, "unchanged")
        except (OSError, subprocess.SubprocessError):
            issues = 2
            print(name, "lookup unavailable")
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    items = {x["id"]: x for x in APPS + BLOCKS}
    parser.add_argument("item", nargs="?", choices=items)
    parser.add_argument("--drift", action="store_true", help="check GitHub HEAD without changing files")
    parser.add_argument("--find", help="filter indexed file paths by substring")
    args = parser.parse_args()
    summary = verify()
    names = set(SOURCES)
    if args.item:
        item = items[args.item]
        names = {item["source"]}
        if item.get("application"):
            names.add(items[item["application"]]["source"])
        if not args.drift and not args.find:
            print(json.dumps(item, indent=2))
            for name in sorted(names):
                src = SOURCES[name]
                print(f'https://github.com/{src["repo"]}/tree/{src["sha"]}')
                print("git submodule update --init --depth 1 --", src["gitlink"])
    elif not args.drift and not args.find:
        print(json.dumps(summary, indent=2))
    if args.find:
        for name in sorted(names):
            src = SOURCES[name]
            for line in (HERE / src["inventory"]).read_text(encoding="utf8").splitlines():
                path = json.loads(line)[0]
                if args.find.casefold() in path.casefold():
                    print(f'{name}/{path}')
    if args.drift:
        raise SystemExit(drift(names))

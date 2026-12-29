"""Read pinned public source metadata, fetch selected assets or stage a clean checkout."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
CAT = json.loads((ROOT / "sources.lock.json").read_text())["repositories"]
BASE = json.loads((ROOT / "baseline.lock.json").read_text())
CACHE = ROOT / "originals"


def repo_path(repo):
    if repo not in CAT or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("unknown repository")
    return repo.replace("/", "--")


def check_blob(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("changed file, refusing to use or replace it")


def assets(root, fetch=False):
    total = 0
    for repo, group in BASE["assets"].items():
        prefix = root / repo_path(repo)
        rev = group["revision"]
        if rev != CAT[repo]["revision"]:
            raise ValueError(f"{repo} baseline and source pins disagree")
        if not re.fullmatch("[0-9a-f]{40}", rev):
            raise ValueError("invalid revision")
        for name, digest in group["files"].items():
            if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts or "\\" in name:
                raise ValueError("invalid relative path")
            dest = prefix / name
            if not dest.resolve().is_relative_to(root.resolve()):
                raise ValueError("unexpected link")
            if fetch and not dest.exists():
                url = f"https://raw.githubusercontent.com/{repo}/{rev}/{quote(name)}"
                with urlopen(url, timeout=30) as stream:
                    raw = stream.read(3_000_000)
                check_blob(raw, digest)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as out:
                    out.write(raw)
            if not dest.is_file():
                raise FileNotFoundError(f"missing {dest}, run sources.py fetch")
            check_blob(dest.read_bytes(), digest)
            total += 1
    actual = {f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()}
    expected = {repo_path(r) + "/" + p for r, g in BASE["assets"].items() for p in g["files"]}
    if actual != expected:
        raise ValueError("extra files in frozen source directory")
    return total


def git(*args, cwd=None):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, timeout=300).strip()


def drift(repo):
    m = CAT[repo]
    url = f"https://github.com/{repo}.git"
    response = git("ls-remote", "--symref", url, "HEAD")
    default = re.search(r"ref: refs/heads/(.+)\s+HEAD", response)
    head = re.search(r"^([0-9a-f]{40})\s+HEAD", response, re.M)
    if not (default and head):
        raise ValueError("unable to resolve remote")
    ref, sha = default[1].strip(), head[1]
    if (m["ref"], m["revision"]) != (ref, sha):
        return {"repo": repo, "observed_branch": ref, "before": m["revision"], "after": sha,
                "review": f'https://github.com/{repo}/compare/{m["revision"]}...{sha}'}
    return None


def checkout(repo, dest):
    """Stage one immutable revision outside the project. Never pull into an existing folder."""
    if dest.resolve().is_relative_to(ROOT.parent):
        raise ValueError("pick a sibling cache outside this project")
    rev = CAT[repo]["revision"]
    if not re.fullmatch("[0-9a-f]{40}", rev):
        raise ValueError("invalid revision")
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / (repo_path(repo) + "-" + rev)
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        path = Path(tmp) / "source"
        git("init", "-q", str(path))
        git("fetch", "--no-tags", "--depth=1", "--no-recurse-submodules",
            f"https://github.com/{repo}.git", rev, cwd=path)
        git("-c", "advice.detachedHead=false", "checkout", "-q", "--detach", rev, cwd=path)
        if (git("rev-parse", "HEAD", cwd=path) != rev or
                git("rev-parse", "HEAD^{tree}", cwd=path) != CAT[repo]["tree"]
                or git("status", "--porcelain", cwd=path)):
            raise ValueError("checkout did not match the recorded tree")
        path.rename(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["list", "fetch", "verify", "drift", "checkout"])
    parser.add_argument("repo", nargs="?", choices=CAT)
    parser.add_argument("--to", type=Path)
    args = parser.parse_args()
    if args.action == "checkout":
        if not (args.repo and args.to):
            parser.error("supply a repository and --to /external/cache")
        print(checkout(args.repo, args.to))
    elif args.action in ("fetch", "verify"):
        print(assets(args.to or CACHE, args.action == "fetch"), "verified files")
    elif args.action == "list":
        for repo, m in CAT.items():
            if not args.repo or repo == args.repo:
                print(repo, m["track"], m["revision"][:10], m["purpose"])
    else:
        changed, errors = [], []
        requested = [args.repo] if args.repo else list(CAT)
        for repo in requested:
            try:
                row = drift(repo)
                if row:
                    changed.append(row)
            except (ValueError, OSError, subprocess.SubprocessError) as err:
                errors.append({"repo": repo, "error": type(err).__name__})
        print(json.dumps({"checked": len(requested)-len(errors), "changed": changed, "errors": errors}, indent=2))
        raise SystemExit(2 if errors else 1 if changed else 0)


if __name__ == "__main__":
    main()

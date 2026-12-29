"""Compare one local Git revision to a pinned source. Emit a candidate, never promote it."""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import re
import subprocess
from inventory import rows, tree_id
from sources import CAT, BASE, repo_path, git, ROOT


def contents(path, rev, roots):
    data = subprocess.check_output(["git","ls-tree","-r","-z",rev,"--",*roots],cwd=path)
    for record in data.split(b"\0"):
        if record:
            parts, raw = record.split(b"\t", 1)
            mode, kind, oid = parts.decode().split()
            yield raw.decode(), (oid, mode)


def stage(repo, checkout, revision, out):
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("use the full observed commit")
    if git("rev-parse",revision+"^{commit}",cwd=checkout) != revision:
        raise ValueError("commit mismatch")
    if out.resolve().is_relative_to(ROOT.parent) or out.resolve().is_relative_to(checkout.resolve()):
        raise ValueError("use a new folder outside both repositories")
    m = CAT[repo]
    roots = list(m.get("subtrees", {}))
    before = {n:(oid,mode) for n,oid,mode in rows(repo)}
    after = dict(contents(checkout, revision, roots))
    added = sorted(after.keys()-before.keys())
    lost = sorted(before.keys()-after.keys())
    modified = sorted(p for p in before.keys() & after.keys() if before[p] != after[p])
    needed = set(BASE["assets"].get(repo,{}).get("files",{}))
    if repo == "MicrosoftDocs/Agent-Skills":
        needed.update(p for p in after if p.startswith("skills/"))
    delta = {"repository":repo,"base":m["revision"],"candidate":revision,
             "added":added,"removed":lost,"modified":modified,
             "missing_entrypoints":sorted(set(m["entrypoints"])-after.keys()),
             "baseline_review":sorted(needed & set(added+lost+modified)),
             "unavailable":sorted(p for p in needed if p not in after or after[p][1] not in ("100644","100755")),
             "status":"review required","provenance":"Local Git objects only. Confirm repository and commit independently."}
    candidate = {**m, "revision":revision, "tree":git("rev-parse",revision+"^{tree}",cwd=checkout)}
    if roots:
        candidate["subtrees"] = {p:git("rev-parse",revision+":"+p,cwd=checkout) for p in roots}
    for prefix, oid in candidate.get("subtrees",{"":candidate["tree"]}).items():
        nested = {}
        for p,(blob,mode) in after.items():
            if prefix and not p.startswith(prefix+"/"):
                continue
            *segments,name = (p[len(prefix)+1:] if prefix else p).split("/")
            obj = nested
            for s in segments:
                obj = obj.setdefault(s,{})
            obj[name] = (mode,blob)
        if tree_id(nested) != oid:
            raise ValueError("incomplete candidate")
    out.mkdir(parents=True,exist_ok=False)
    def emit(name, value):
        (out/name).write_text(json.dumps(value,indent=2)+"\n",encoding="utf8")
    emit("delta.json",delta)
    emit("source.candidate.json",{repo:candidate})
    data = "".join(json.dumps([k,*v],separators=(",",":"))+"\n" for k,v in sorted(after.items()))
    (out/(repo_path(repo)+".jsonl.gz")).write_bytes(gzip.compress(data.encode(),mtime=0))
    if needed and not delta["unavailable"]:
        hashes = {}
        for p in sorted(needed):
            blob = subprocess.check_output(["git","cat-file","blob",after[p][0]],cwd=checkout)
            hashes[p] = hashlib.sha256(blob).hexdigest()
        emit("assets.candidate.json",{repo:{"revision":revision,"files":hashes}})
    return delta


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo",choices=CAT)
    ap.add_argument("checkout",type=Path)
    ap.add_argument("revision")
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    diff=stage(opt.repo,opt.checkout,opt.revision,opt.out)
    print(json.dumps({k:len(v) if type(v)==list else v for k,v in diff.items()},indent=2))

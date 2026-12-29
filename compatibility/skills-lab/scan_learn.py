"""Scan each pinned Learn package separately. No reference links or skill scripts run."""
import argparse
import asyncio
from collections import Counter
from pathlib import Path
import json
import tempfile
import re
from importlib.metadata import version
from agent_framework import FileSkillsSource, SkillsSourceContext
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference"))
from sources import CACHE, assets
from verify import invoke, require


async def run(root):
    assets(root)
    folder = root / "MicrosoftDocs--Agent-Skills/skills"
    check = root / "microsoft--skills/.github/skills/skill-creator/scripts/quick_validate.py"
    rows = {}
    reasons = Counter()
    for file in sorted(folder.glob("*/SKILL.md")):
        path = file.parent
        test = invoke(check, path)
        require(test.returncode in (0,1) and test.stdout.strip() and not test.stderr, "validator error")
        accepted = test.returncode == 0
        label = test.stdout.strip().split(". Allowed properties")[0]
        sources = await FileSkillsSource(path).get_skills(SkillsSourceContext(agent=None))
        loaded = len(sources) == 1 and sources[0].frontmatter.name == path.name and bool((await sources[0].get_content()).strip())
        # Counterfactual validator probe only. The copy is discarded and never loaded.
        original = file.read_bytes()
        altered, edits = re.subn(rb"(?m)^compatibility: [^\n]*\n", b"", original, count=1)
        trial = None
        if edits and b"compatibility:" in original.split(b"---",2)[1]:
            with tempfile.TemporaryDirectory() as folder_name:
                clone = Path(folder_name) / path.name
                clone.mkdir()
                (clone / "SKILL.md").write_bytes(altered)
                control = invoke(check, clone)
                require(control.returncode in (0,1) and control.stdout.strip() and not control.stderr, "probe error")
                trial = control.returncode == 0
        rows[path.name] = {"probe_without_compatibility":trial, "quick_validate": accepted, "sdk_load": loaded, "observed":label}
        reasons[label] += 1
    require(rows, "empty source")
    assets(root)
    print(json.dumps({"sdk": version("agent-framework-core"), "files": len(rows),
                      "sdk_load": sum(v["sdk_load"] for v in rows.values()),
                      "quick_validate": sum(v["quick_validate"] for v in rows.values()),
                      "probe_pass": sum(v["probe_without_compatibility"] is True for v in rows.values()),
                      "observations":dict(reasons), "skills":rows}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=CACHE)
    asyncio.run(run(parser.parse_args().root.resolve()))

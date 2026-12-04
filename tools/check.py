"""Validate the portable package, local links, schema examples and public files."""
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills" / "ascent"
SKIP = {".git", ".ascent", ".agents", ".claude", ".pilot", ".venv", "__pycache__"}


def check():
    core = (PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    header = re.match(r"^---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\nlicense: MIT\n---\n", core)
    assert header and header[1] == PACKAGE.name and len(header[2]) <= 1024
    assert len(core.splitlines()) < 500
    patterns = [
        r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}",
        r"sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,}",
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        r"(?i)[A-Z]:[\\/]Users[\\/][^\\/\s]+[\\/]",
    ]
    for path in ROOT.rglob("*"):
        if SKIP.intersection(path.relative_to(ROOT).parts) or not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".py", ".json", ".yaml", ".yml", ".html", ".jsonl", ".txt", ".svg"}:
            continue
        body = path.read_text(encoding="utf-8")
        assert not any(re.search(pattern, body) for pattern in patterns), f"sensitive material in {path.name}"
        if path.suffix == ".json":
            json.loads(body)
        if path.suffix == ".md":
            for ref in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", body):
                target = unquote(ref.split("#")[0])
                if target and "://" not in target and not target.startswith("mailto:"):
                    assert (path.parent / target).is_file(), f"{path.name} broken link {ref}"
    cli = PACKAGE / "scripts" / "ascent.py"
    for flag, name in [("--contract", "example-contract.json"), ("--result", "example-result.json"),
                       ("--result", "example-candidate-result.json")]:
        subprocess.run([sys.executable, cli, "validate", flag, PACKAGE / "assets" / name],
                       check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    check()
    print("Package, local references, JSON examples and publication patterns verified.")

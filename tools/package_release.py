"""Build a portable skill zip from a reviewed Git revision."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import zipfile


def git(*args):
    return subprocess.check_output(["git", *args])


def package(revision, destination):
    commit = git("rev-parse", "--verify", revision + "^{commit}").decode().strip()
    names = git("ls-tree", "-r", "--name-only", commit, "--", "skills/ascent").decode().splitlines()
    if "skills/ascent/SKILL.md" not in names:
        raise ValueError("revision lacks the skill entry point")
    entries = {name.removeprefix("skills/"): name for name in names}
    entries["ascent/LICENSE"] = "LICENSE"
    with zipfile.ZipFile(destination, "x") as archive:
        for name, source in sorted(entries.items()):
            member = zipfile.ZipInfo(name)
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, git("show", commit + ":" + source), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        for name, source in entries.items():
            assert archive.read(name) == git("show", commit + ":" + source)
    print(hashlib.sha256(destination.read_bytes()).hexdigest() + "  " + destination.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    package(args.revision, args.destination)

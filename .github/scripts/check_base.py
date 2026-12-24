"""Verify the fixed development baseline without replacing the checked-out core."""
import argparse
import json
from pathlib import Path
import re
import subprocess

PROJECT_PATHS = ("worlds/graveyard_keeper", ".github", ".run", ".gitmodules", "AGENTS.md", "ci-requirements.txt")
CORE_PATHS = (".", *(f":(exclude){path}" for path in PROJECT_PATHS))


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def check_base(root):
    root = root.resolve()
    base = json.loads((root / ".github/archipelago-base.json").read_text(encoding="utf-8-sig"))
    if not re.fullmatch(r"[0-9a-f]{40}", base["ref"]):
        raise ValueError("The baseline must be pinned to a full commit SHA.")
    ancestor = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", base["ref"], "HEAD"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if ancestor.returncode:
        raise ValueError("The configured release must be an ancestor of this checkout. Fetch the full history.")
    version = re.search(r'^__version__\s*=\s*[\'\"]([^\'\"]+)[\'\"]',
                        (root / "Utils.py").read_text(encoding="utf-8-sig"), re.MULTILINE)
    if not version or version[1] != base["version"]:
        raise ValueError("The checked-out core version differs from the development baseline.")
    if git(root, "diff", "--name-only", base["ref"], "--", *CORE_PATHS):
        raise ValueError("Core files differ from the official release.")
    if git(root, "log", "--format=%H", "--no-merges", f"{base['ref']}..HEAD", "--", *CORE_PATHS):
        raise ValueError("Core history beyond the configured release was imported.")
    metadata = json.loads((root / "worlds/graveyard_keeper/archipelago.json").read_text(encoding="utf-8-sig"))
    if metadata["minimum_ap_version"] != base["version"]:
        raise ValueError("minimum_ap_version must match the development baseline.")
    shared = root / "worlds/graveyard_keeper/data/shared"
    if Path(git(shared, "rev-parse", "--show-toplevel")).resolve() != shared:
        raise ValueError("Initialize the shared data submodule.")
    shared_commit = git(shared, "rev-parse", "HEAD")
    if (shared_commit != git(root, "rev-parse", "HEAD:worlds/graveyard_keeper/data/shared")
            or git(shared, "status", "--porcelain", "--untracked-files=no")):
        raise ValueError("Shared data must match the committed submodule pointer.")
    return {"source_commit": git(root, "rev-parse", "HEAD"), "shared_data_commit": shared_commit,
            "archipelago_commit": base["ref"], "archipelago_version": base["version"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    outputs = check_base(args.root)
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as file:
            file.writelines(f"{key}={value}\n" for key, value in outputs.items())
    print(json.dumps(outputs, indent=2))
